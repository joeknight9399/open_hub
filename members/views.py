from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import PasswordChangeForm

from accounts.models import CustomUser
from events.models import Event
from contributions.models import Contribution
from roles.models import MemberRoleAssignment
from attendance.models import RSVP

from datetime import datetime
from django.utils import timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# -------------------------
# Helpers
# -------------------------
def _to_decimal(value):
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


def _round_decimal(value, places=2):
    q = Decimal("1." + "0" * places)
    return value.quantize(q, rounding=ROUND_HALF_UP)


def calculate_event_expected_for_member(event, attendee_count, member_contrib_expected=Decimal("0")):
    """
    Return (per_member_expected Decimal, total_expected Decimal).
    Prefer member_contrib_expected if provided (>0).
    Otherwise use event.expected_amount (per-member or total) or contributions' expected totals.
    """
    if member_contrib_expected and member_contrib_expected > Decimal("0"):
        per_member = _round_decimal(member_contrib_expected)
        total_expected = _round_decimal(member_contrib_expected * Decimal(max(1, attendee_count)))
        return per_member, total_expected

    event_expected_total = getattr(event, "expected_amount", None)
    event_expected_is_total = getattr(event, "expected_is_total", False)

    if event_expected_total:
        total_expected = _to_decimal(event_expected_total)
        if event_expected_is_total:
            per_member_expected = total_expected / Decimal(max(1, attendee_count))
        else:
            per_member_expected = total_expected
            total_expected = per_member_expected * Decimal(max(1, attendee_count))
        return _round_decimal(per_member_expected), _round_decimal(total_expected)

    # Fallback: sum expected_amount from contributions for the event
    contrib_expected_total = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in Contribution.objects.filter(event=event)), Decimal("0"))
    if contrib_expected_total > Decimal("0"):
        per_member_expected = contrib_expected_total / Decimal(max(1, attendee_count))
        return _round_decimal(per_member_expected), _round_decimal(contrib_expected_total)

    return Decimal("0"), Decimal("0")


# -------------------------
# Authentication
# -------------------------
def member_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None and getattr(user, "role", None) == "member":
            login(request, user)
            return redirect("members:dashboard")
        else:
            messages.error(request, "Invalid credentials or not a member account.")
    return render(request, "members/login.html")


def member_logout(request):
    logout(request)
    return redirect("members:login")


def member_register(request):
    # optional: implement registration with email verification
    return render(request, "members/register.html")


# -------------------------
# Dashboard (updated)
# -------------------------
@login_required
def member_dashboard(request):
    member = request.user

    # Roles (prefetch event)
    roles = MemberRoleAssignment.objects.filter(member=member).select_related("event_role", "event_role__event")

    # Upcoming Events (compare date field with today's date)
    today = timezone.now().date()
    upcoming_events = Event.objects.filter(date__gte=today).order_by("date")[:8]

    # Attach latest RSVP status for each upcoming event
    for e in upcoming_events:
        r = RSVP.objects.filter(user=member, event=e).order_by('-id').first()
        e.my_rsvp = r.status if r else None

    # Contributions (per member)
    contributions_qs = Contribution.objects.filter(member=member).select_related("event")
    total_contributed = sum((_to_decimal(c.amount) for c in contributions_qs), Decimal("0"))
    expected_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in contributions_qs), Decimal("0"))

    # Build per-event contribution map for this member
    contribs_by_event = {}
    for c in contributions_qs:
        eid = c.event.id
        contribs_by_event.setdefault(eid, {"event": c.event, "contributed": Decimal("0"), "expected_from_contribs": Decimal("0")})
        contribs_by_event[eid]["contributed"] += _to_decimal(c.amount)
        contribs_by_event[eid]["expected_from_contribs"] += _to_decimal(getattr(c, "expected_amount", 0))

    # Build event ids the member is associated with (attendance, contributions, roles)
    event_ids_set = set()
    event_ids_set.update([r.event.id for r in RSVP.objects.filter(user=member) if getattr(r, "event", None) is not None])
    event_ids_set.update([c.event.id for c in contributions_qs])
    event_ids_set.update([a.event_role.event.id for a in roles])

    events_data = []
    member_total_expected = Decimal("0")
    member_total_contributed = Decimal("0")

    for eid in sorted(event_ids_set):
        ev = contribs_by_event.get(eid, {}).get("event") or next((a.event_role.event for a in roles if a.event_role.event.id == eid), None) or Event.objects.filter(id=eid).first()
        ev_contrib = contribs_by_event.get(eid, {}).get("contributed", Decimal("0"))
        ev_expected_from_contribs = contribs_by_event.get(eid, {}).get("expected_from_contribs", Decimal("0"))

        # Determine attendee count for this event (distinct responders)
        attendee_count = RSVP.objects.filter(event=ev).values('user').distinct().count()
        if attendee_count == 0:
            assigned_qs = MemberRoleAssignment.objects.filter(event_role__event=ev)
            attendee_count = assigned_qs.count() or 1

        per_member_expected, total_expected_for_event = calculate_event_expected_for_member(ev, attendee_count, ev_expected_from_contribs)

        # Aggregate totals
        member_total_expected += per_member_expected
        member_total_contributed += ev_contrib

        # Compute balance/overpaid for this member for this event
        if ev_contrib >= per_member_expected:
            balance_for_member = Decimal("0")
            overpaid_for_member = ev_contrib - per_member_expected
        else:
            balance_for_member = per_member_expected - ev_contrib
            overpaid_for_member = Decimal("0")

        # latest RSVP for this member & event
        ev_rsvp = RSVP.objects.filter(event=ev, user=member).order_by('-id').first()
        ev_rsvp_status = ev_rsvp.status if ev_rsvp else None

        events_data.append({
            "event": ev,
            "expected": _round_decimal(per_member_expected),
            "contributed": _round_decimal(ev_contrib),
            "balance": _round_decimal(balance_for_member),
            "overpaid": _round_decimal(overpaid_for_member),
            "roles": [a.event_role for a in roles if a.event_role.event.id == eid],
            "rsvp_status": ev_rsvp_status,
        })

    member_total_balance = member_total_expected - member_total_contributed

    # Attendance history (recent)
    attendance = RSVP.objects.filter(user=member).select_related("event").order_by("-id")[:20]

    context = {
        "member": member,
        "roles": roles,
        "upcoming_events": upcoming_events,
        "contributions": contributions_qs,
        "attendance": attendance,
        "events_data": events_data,
        # totals for display
        "member_total_expected": _round_decimal(member_total_expected),
        "member_total_contributed": _round_decimal(member_total_contributed),
        "member_total_balance": _round_decimal(member_total_balance),
        "total_contributed": _round_decimal(total_contributed),
        "expected_from_contribs": _round_decimal(expected_from_contribs),
    }
    return render(request, "members/dashboard.html", context)


# -------------------------
# Profile
# -------------------------
@login_required
def profile_view(request):
    return render(request, "members/profile.html", {"member": request.user})


@login_required
def profile_edit(request):
    if request.method == "POST":
        request.user.full_name = request.POST.get("full_name")
        request.user.email = request.POST.get("email")
        request.user.phone = request.POST.get("phone")
        request.user.save()
        messages.success(request, "Profile updated successfully.")
        return redirect("members:profile")
    return render(request, "members/edit_profile.html", {"member": request.user})


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password changed successfully.")
            return redirect("members:profile")
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "members/change_password.html", {"form": form})


# -------------------------
# Events
# -------------------------
@login_required
def event_list(request):
    events = Event.objects.all()
    return render(request, "members/event_list.html", {"events": events})


@login_required
def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    return render(request, "members/event_detail.html", {"event": event})


@login_required
def event_rsvp(request, event_id):
    """
    Accepts POST from dashboard or event detail to set RSVP status.
    Expects form field 'status' with values like 'yes', 'no', 'maybe'.
    Redirects back to dashboard by default.
    """
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        status = request.POST.get("status")
        if status not in ("yes", "no", "maybe"):
            messages.error(request, "Invalid RSVP choice.")
            return redirect("members:dashboard")
        RSVP.objects.update_or_create(
            user=request.user,
            event=event,
            defaults={"status": status}
        )
        messages.success(request, f"RSVP set to '{status}'.")
        # If the form included a next parameter, respect it
        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or None
        if next_url:
            return redirect(next_url)
        return redirect("members:dashboard")
    return redirect("members:dashboard")


# -------------------------
# Roles
# -------------------------
@login_required
def role_assignments(request):
    assignments = MemberRoleAssignment.objects.filter(member=request.user).select_related("event_role__event")
    return render(request, "members/role_assignments.html", {"assignments": assignments})


# -------------------------
# Contributions
# -------------------------
@login_required
def contribution_list(request):
    contributions = Contribution.objects.filter(member=request.user).select_related("event")
    return render(request, "members/contribution_list.html", {"contributions": contributions})


@login_required
def add_contribution(request):
    if request.method == "POST":
        # implement contribution form logic
        messages.success(request, "Contribution added successfully.")
        return redirect("members:contribution_list")
    return render(request, "members/add_contribution.html")


# -------------------------
# RSVPs
# -------------------------
@login_required
def rsvp_list(request):
    rsvps = RSVP.objects.filter(user=request.user).select_related("event").order_by("-id")
    return render(request, "members/rsvp_list.html", {"rsvps": rsvps})
