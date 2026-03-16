# dashboard/views.py
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from accounts.forms import UserForm, CustomUserChangeForm
from accounts.models import CustomUser
from attendance.models import RSVP
from chat.models import ChatMessage
from contributions.forms import ContributionForm
from contributions.models import Contribution
from events.forms import EventForm
from events.models import Event
from roles.forms import EventRoleForm, MemberRoleAssignmentForm
from roles.models import EventRole, MemberRoleAssignment

import requests
import csv
from django.http import HttpResponse
from django.template.loader import render_to_string

# -------------------------
# Helpers
# -------------------------
def is_admin(user):
    return user.is_staff or user.is_superuser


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
    try:
        return value.quantize(q, rounding=ROUND_HALF_UP)
    except Exception:
        return _to_decimal(value)

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """
    Admin dashboard with search and filter support.
    - Query params:
      - search: text search on username, email, first_name, last_name
      - filter: one of '', 'owes', 'overpaid', 'settled'
    """
    search = request.GET.get("search", "").strip()
    filter_choice = request.GET.get("filter", "").strip().lower()

    # Only search on actual fields that exist on CustomUser
    users_qs = CustomUser.objects.filter(role="member").order_by("username")
    if search:
        users_qs = users_qs.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    members = []
    org_total_expected = Decimal("0")
    org_total_contributed = Decimal("0")

    # Preload RSVPs and Contributions
    all_rsvps = RSVP.objects.select_related("event", "user").all()
    contribs = Contribution.objects.select_related("member", "event").all()

    contribs_by_member = {}
    for c in contribs:
        contribs_by_member.setdefault(c.member_id, []).append(c)

    rsvps_by_user = {}
    for r in all_rsvps:
        rsvps_by_user.setdefault(r.user_id, []).append(r)

    for user in users_qs:
        user_contribs = contribs_by_member.get(user.id, [])
        total_contributed = sum((_to_decimal(c.amount) for c in user_contribs), Decimal("0"))
        expected_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in user_contribs), Decimal("0"))

        # derive expected from events if needed
        if expected_from_contribs == Decimal("0"):
            event_ids = set()
            for r in rsvps_by_user.get(user.id, []):
                if getattr(r, "event_id", None):
                    event_ids.add(r.event_id)
            for a in MemberRoleAssignment.objects.filter(member=user).select_related("event_role__event"):
                ev = getattr(a.event_role, "event", None)
                if ev:
                    event_ids.add(ev.id)
            for eid in event_ids:
                ev = Event.objects.filter(id=eid).first()
                if ev and getattr(ev, "expected_amount", None):
                    expected_from_contribs += _to_decimal(ev.expected_amount)

        balance = expected_from_contribs - total_contributed

        # Participation percentage
        user_rsvps = rsvps_by_user.get(user.id, [])
        total_events = len({r.event_id for r in user_rsvps if getattr(r, "event_id", None)})
        yes_count = sum(1 for r in user_rsvps if getattr(r, "status", "").lower() == "yes")
        participation = round((yes_count / total_events) * 100, 1) if total_events > 0 else 0

        # Apply filter
        if filter_choice == "owes" and not (balance > 0):
            continue
        if filter_choice == "overpaid" and not (balance < 0):
            continue
        if filter_choice == "settled" and not (balance == 0):
            continue

        # Use username for display (you said you use username only)
        display_name = user.username

        members.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": display_name,  # keep template compatibility
            "total_expected": _round_decimal(expected_from_contribs),
            "total_contributed": _round_decimal(total_contributed),
            "total_balance": _round_decimal(balance),
            "participation_percentage": participation,
        })

        org_total_expected += expected_from_contribs
        org_total_contributed += total_contributed

    org_total_balance = org_total_expected - org_total_contributed

    # Recent activity
    recent_rsvps = RSVP.objects.select_related("user", "event").order_by("-timestamp")[:10]
    recent_contribs = Contribution.objects.select_related("member", "event").order_by("-id")[:10]

    recent_activity = []
    for r in recent_rsvps:
        uname = getattr(r.user, "username", "Unknown")
        recent_activity.append(f"{uname} RSVP {r.status} — {getattr(r.event, 'name', 'Event')} ({getattr(r.event, 'date', '')})")
    for c in recent_contribs:
        mname = getattr(c.member, "username", "Unknown")
        recent_activity.append(f"{mname} contributed KSh {_to_decimal(c.amount)} — {getattr(c.event, 'name', 'Event')}")

    recent_activity = recent_activity[:20]

    # include events for the dashboard events table / selector
    events = Event.objects.all().order_by("date")

    context = {
        "members": members,
        "org_total_expected": _round_decimal(org_total_expected),
        "org_total_contributed": _round_decimal(org_total_contributed),
        "org_total_balance": _round_decimal(org_total_balance),
        "recent_activity": recent_activity,
        "events": events,
    }
    return render(request, "dashboard/admin_dashboard.html", context)


# -------------------------
# General Dashboard Views
# -------------------------
@login_required
def home(request):
    user = request.user
    if getattr(user, "role", "") in ("admin", "staff"):
        return render(request, "dashboard/index.html", {"user": user})
    return render(request, "dashboard/home.html", {"user": user})


@login_required
def profile(request):
    return render(request, "dashboard/profile.html", {"user": request.user})


@login_required
def admin_tools(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    users = CustomUser.objects.all()
    return render(request, "dashboard/admin_tools.html", {"users": users})


@login_required
def events_list(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    events = Event.objects.all()
    today = timezone.now().date()
    return render(request, "dashboard/events_list.html", {"events": events, "today": today})


@login_required
def contributions_list(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    contributions = Contribution.objects.select_related("member", "event").all()
    return render(request, "dashboard/contributions_list.html", {"contributions": contributions})


# -------------------------
# Member Views
# -------------------------
@login_required
def member_events(request):
    events = Event.objects.all().order_by("date")
    today = timezone.now().date()
    return render(request, "dashboard/member_events.html", {"events": events, "today": today})


@login_required
def member_contributions(request):
    contributions = Contribution.objects.filter(member=request.user).select_related("event")
    return render(request, "dashboard/member_contributions.html", {"contributions": contributions})


# -------------------------
# User Management
# -------------------------
@login_required
def add_user(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    if request.method == "POST":
        form = UserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "User added successfully.")
            return redirect("dashboard:user_list")
    else:
        form = UserForm()
    return render(request, "dashboard/add_user.html", {"form": form})


@login_required
def edit_user(request, user_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    user = get_object_or_404(CustomUser, id=user_id)
    if request.method == "POST":
        form = UserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "User updated successfully.")
            return redirect("dashboard:user_list")
    else:
        form = UserForm(instance=user)
    return render(request, "accounts/edit_user.html", {"form": form, "user": user})


@login_required
def delete_user(request, user_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    user = get_object_or_404(CustomUser, id=user_id)
    user.delete()
    messages.success(request, "User deleted successfully.")
    return redirect("dashboard:user_list")


@login_required
def user_list(request):
    users = CustomUser.objects.all()
    return render(request, "dashboard/user_list.html", {"users": users})


# -------------------------
# Event Management
# -------------------------
@login_required
def add_event(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    if request.method == "POST":
        form = EventForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Event added successfully.")
            return redirect("dashboard:event_list")
    else:
        form = EventForm()
    return render(request, "dashboard/add_event.html", {"form": form})


@login_required
def edit_event(request, event_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, "Event updated successfully.")
            return redirect("dashboard:event_list")
    else:
        form = EventForm(instance=event)
    return render(request, "dashboard/edit_event.html", {"form": form, "event": event})


@login_required
def delete_event(request, event_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    event = get_object_or_404(Event, id=event_id)
    event.delete()
    messages.success(request, "Event deleted successfully.")
    return redirect("dashboard:event_list")


@login_required
def event_list(request):
    events = Event.objects.all()
    return render(request, "dashboard/event_list.html", {"events": events})


# -------------------------
# Contribution Management
# -------------------------
@login_required
def add_contribution(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    if request.method == "POST":
        form = ContributionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Contribution added successfully.")
            return redirect("dashboard:contribution_list")
    else:
        form = ContributionForm()
    return render(request, "dashboard/add_contribution.html", {"form": form})


@login_required
def edit_contribution(request, contribution_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    contribution = get_object_or_404(Contribution, id=contribution_id)
    if request.method == "POST":
        form = ContributionForm(request.POST, instance=contribution)
        if form.is_valid():
            form.save()
            messages.success(request, "Contribution updated successfully.")
            return redirect("dashboard:contribution_list")
    else:
        form = ContributionForm(instance=contribution)
    return render(request, "dashboard/edit_contribution.html", {"form": form, "contribution": contribution})


@login_required
def delete_contribution(request, contribution_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    contribution = get_object_or_404(Contribution, id=contribution_id)
    contribution.delete()
    messages.success(request, "Contribution deleted successfully.")
    return redirect("dashboard:contribution_list")


@login_required
def contribution_list(request):
    contributions = Contribution.objects.all()
    return render(request, "dashboard/contribution_list.html", {"contributions": contributions})


# -------------------------
# Roles and Assignments
# -------------------------
@login_required
def role_list(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    roles = EventRole.objects.all()
    return render(request, "dashboard/role_list.html", {"roles": roles})


@login_required
def add_role(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    if request.method == "POST":
        form = EventRoleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Role added successfully.")
            return redirect("dashboard:role_list")
    else:
        form = EventRoleForm()
    return render(request, "dashboard/add_role.html", {"form": form})


@login_required
def edit_role(request, role_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    role = get_object_or_404(EventRole, id=role_id)
    if request.method == "POST":
        form = EventRoleForm(request.POST, instance=role)
        if form.is_valid():
            form.save()
            messages.success(request, "Role updated successfully.")
            return redirect("dashboard:role_list")
    else:
        form = EventRoleForm(instance=role)
    return render(request, "dashboard/edit_role.html", {"form": form, "role": role})


@login_required
def delete_role(request, role_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    role = get_object_or_404(EventRole, id=role_id)
    role.delete()
    messages.success(request, "Role deleted successfully.")
    return redirect("dashboard:role_list")


@login_required
def assignment_list(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    assignments = MemberRoleAssignment.objects.select_related(
        "member", "event_role", "event_role__event"
    ).all()
    return render(request, "dashboard/assignment_list.html", {"assignments": assignments})


@login_required
def add_assignment(request):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    if request.method == "POST":
        form = MemberRoleAssignmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Assignment added successfully.")
            return redirect("dashboard:assignment_list")
    else:
        form = MemberRoleAssignmentForm()
    return render(request, "dashboard/add_assignment.html", {"form": form})


@login_required
def edit_assignment(request, assignment_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    assignment = get_object_or_404(MemberRoleAssignment, id=assignment_id)
    if request.method == "POST":
        form = MemberRoleAssignmentForm(request.POST, instance=assignment)
        if form.is_valid():
            form.save()
            messages.success(request, "Assignment updated successfully.")
            return redirect("dashboard:assignment_list")
    else:
        form = MemberRoleAssignmentForm(instance=assignment)
    return render(request, "dashboard/edit_assignment.html", {"form": form, "assignment": assignment})


@login_required
def delete_assignment(request, assignment_id):
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    assignment = get_object_or_404(MemberRoleAssignment, id=assignment_id)
    assignment.delete()
    messages.success(request, "Assignment deleted successfully.")
    return redirect("dashboard:assignment_list")


# -------------------------
# RSVP Views
# -------------------------
@login_required
def rsvp_list(request):
    # Admin view of RSVPs
    if not is_admin(request.user):
        return render(request, "dashboard/access_denied.html")
    rsvps = RSVP.objects.select_related("event", "user").order_by("-timestamp")
    return render(request, "dashboard/rsvps_list.html", {"rsvps": rsvps})


@login_required
def event_rsvp(request, event_id):
    """
    Accepts POST from dashboard or event detail to set RSVP status.
    Expects form field 'status' with values like 'yes', 'no', 'maybe'.
    Redirects back to 'next' or dashboard by default.
    """
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        status = request.POST.get("status")
        if status not in ("yes", "no", "maybe"):
            messages.error(request, "Invalid RSVP choice.")
            return redirect("dashboard:member_events")
        RSVP.objects.update_or_create(
            user=request.user,
            event=event,
            defaults={"status": status}
        )
        messages.success(request, f"RSVP set to '{status}'.")
        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or None
        if next_url:
            return redirect(next_url)
    return redirect("dashboard:member_events")




# --- Export CSV of all members ---
@login_required
@user_passes_test(is_admin)
def export_all_members_csv(request):
    """
    Export members summary as CSV.
    Columns: username, full_name, email, total_expected, total_contributed, balance, participation_percentage
    """
    # Build same enriched members data as admin_dashboard (lightweight)
    users_qs = CustomUser.objects.filter(role="member").order_by("username")

    # Preload contributions and rsvps
    contribs = Contribution.objects.select_related("member", "event").all()
    rsvps = RSVP.objects.select_related("user", "event").all()

    contribs_by_member = {}
    for c in contribs:
        contribs_by_member.setdefault(c.member_id, []).append(c)

    rsvps_by_user = {}
    for r in rsvps:
        rsvps_by_user.setdefault(r.user_id, []).append(r)

    # Prepare response
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="members_summary.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "username", "full_name", "email",
        "total_expected", "total_contributed", "balance", "participation_percentage"
    ])

    for user in users_qs:
        user_contribs = contribs_by_member.get(user.id, [])
        total_contributed = sum((_to_decimal(c.amount) for c in user_contribs), Decimal("0"))
        expected_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in user_contribs), Decimal("0"))

        # fallback derive expected from events if none on contributions
        if expected_from_contribs == Decimal("0"):
            event_ids = {r.event_id for r in rsvps_by_user.get(user.id, []) if getattr(r, "event_id", None)}
            for a in MemberRoleAssignment.objects.filter(member=user).select_related("event_role__event"):
                ev = getattr(a.event_role, "event", None)
                if ev:
                    event_ids.add(ev.id)
            for eid in event_ids:
                ev = Event.objects.filter(id=eid).first()
                if ev and getattr(ev, "expected_amount", None):
                    expected_from_contribs += _to_decimal(ev.expected_amount)

        balance = expected_from_contribs - total_contributed

        user_rsvps = rsvps_by_user.get(user.id, [])
        total_events = len({r.event_id for r in user_rsvps if getattr(r, "event_id", None)})
        yes_count = sum(1 for r in user_rsvps if getattr(r, "status", "").lower() == "yes")
        participation = round((yes_count / total_events) * 100, 1) if total_events > 0 else 0

        writer.writerow([
            user.username,
            user.get_full_name() or "",
            user.email or "",
            f"{_round_decimal(expected_from_contribs)}",
            f"{_round_decimal(total_contributed)}",
            f"{_round_decimal(balance)}",
            f"{participation}",
        ])

    return response


# --- Printable admin view (use browser Print -> Save as PDF) ---
@login_required
@user_passes_test(is_admin)
def export_all_members_print(request):
    """
    Render a printable HTML page of the same members summary.
    Admins can use browser Print -> Save as PDF to get a PDF.
    """
    # Reuse the same logic as admin_dashboard to build members list
    users_qs = CustomUser.objects.filter(role="member").order_by("username")
    contribs = Contribution.objects.select_related("member", "event").all()
    rsvps = RSVP.objects.select_related("user", "event").all()

    contribs_by_member = {}
    for c in contribs:
        contribs_by_member.setdefault(c.member_id, []).append(c)

    rsvps_by_user = {}
    for r in rsvps:
        rsvps_by_user.setdefault(r.user_id, []).append(r)

    members = []
    org_total_expected = Decimal("0")
    org_total_contributed = Decimal("0")

    for user in users_qs:
        user_contribs = contribs_by_member.get(user.id, [])
        total_contributed = sum((_to_decimal(c.amount) for c in user_contribs), Decimal("0"))
        expected_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in user_contribs), Decimal("0"))

        if expected_from_contribs == Decimal("0"):
            event_ids = {r.event_id for r in rsvps_by_user.get(user.id, []) if getattr(r, "event_id", None)}
            for a in MemberRoleAssignment.objects.filter(member=user).select_related("event_role__event"):
                ev = getattr(a.event_role, "event", None)
                if ev:
                    event_ids.add(ev.id)
            for eid in event_ids:
                ev = Event.objects.filter(id=eid).first()
                if ev and getattr(ev, "expected_amount", None):
                    expected_from_contribs += _to_decimal(ev.expected_amount)

        balance = expected_from_contribs - total_contributed

        user_rsvps = rsvps_by_user.get(user.id, [])
        total_events = len({r.event_id for r in user_rsvps if getattr(r, "event_id", None)})
        yes_count = sum(1 for r in user_rsvps if getattr(r, "status", "").lower() == "yes")
        participation = round((yes_count / total_events) * 100, 1) if total_events > 0 else 0

        members.append({
            "username": user.username,
            "full_name": user.get_full_name() or "",
            "email": user.email or "",
            "total_expected": _round_decimal(expected_from_contribs),
            "total_contributed": _round_decimal(total_contributed),
            "total_balance": _round_decimal(balance),
            "participation_percentage": participation,
        })

        org_total_expected += expected_from_contribs
        org_total_contributed += total_contributed

    org_total_balance = org_total_expected - org_total_contributed

    context = {
        "members": members,
        "org_total_expected": _round_decimal(org_total_expected),
        "org_total_contributed": _round_decimal(org_total_contributed),
        "org_total_balance": _round_decimal(org_total_balance),
    }
    # Use a simple printable template; you can reuse admin_dashboard.html or create a dedicated print template.
    return render(request, "dashboard/admin_export_print.html", context)

@login_required
@user_passes_test(is_admin)
def event_report(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    contributions = Contribution.objects.filter(event=event).select_related("member")
    rsvps = RSVP.objects.filter(event=event).select_related("user")
    roles = MemberRoleAssignment.objects.filter(event_role__event=event).select_related("member", "event_role")

    context = {
        "event": event,
        "contributions": contributions,
        "rsvps": rsvps,
        "roles": roles,
    }
    return render(request, "reports/event_report.html", context)


@login_required
@user_passes_test(is_admin)
def member_report(request, member_id):
    member = get_object_or_404(CustomUser, id=member_id)
    contributions = Contribution.objects.filter(member=member).select_related("event")
    rsvps = RSVP.objects.filter(user=member).select_related("event")
    assignments = MemberRoleAssignment.objects.filter(member=member).select_related("event_role__event")

    context = {
        "member": member,
        "contributions": contributions,
        "rsvps": rsvps,
        "assignments": assignments,
    }
    return render(request, "reports/member_report.html", context)


@login_required
@user_passes_test(is_admin)
def organization_report(request):
    # reuse logic from admin_dashboard
    members = []  # build same enriched list as admin_dashboard
    org_total_expected = Decimal("0")
    org_total_contributed = Decimal("0")

    # (reuse your admin_dashboard loop here to populate members and totals)

    context = {
        "members": members,
        "org_total_expected": _round_decimal(org_total_expected),
        "org_total_contributed": _round_decimal(org_total_contributed),
        "org_total_balance": _round_decimal(org_total_expected - org_total_contributed),
    }
    return render(request, "reports/organization_report.html", context)

# dashboard/views.py (add near other views)
from django.template.loader import render_to_string
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test

@login_required
@user_passes_test(is_admin)
def members_partial(request):
    """
    Return rendered members table partial as JSON (html).
    Reuse the same members-building logic as admin_dashboard.
    """
    # Build members list exactly as in admin_dashboard (copy the same logic)
    users_qs = CustomUser.objects.filter(role="member").order_by("username")
    # apply search/filter if you want partial to respect query params
    search = request.GET.get("search", "").strip()
    filter_choice = request.GET.get("filter", "").strip().lower()
    if search:
        users_qs = users_qs.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )

    # Preload and compute (copy your existing logic)
    contribs = Contribution.objects.select_related("member", "event").all()
    rsvps = RSVP.objects.select_related("user", "event").all()

    contribs_by_member = {}
    for c in contribs:
        contribs_by_member.setdefault(c.member_id, []).append(c)

    rsvps_by_user = {}
    for r in rsvps:
        rsvps_by_user.setdefault(r.user_id, []).append(r)

    members = []
    for user in users_qs:
        user_contribs = contribs_by_member.get(user.id, [])
        total_contributed = sum((_to_decimal(c.amount) for c in user_contribs), Decimal("0"))
        expected_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in user_contribs), Decimal("0"))

        if expected_from_contribs == Decimal("0"):
            event_ids = {r.event_id for r in rsvps_by_user.get(user.id, []) if getattr(r, "event_id", None)}
            for a in MemberRoleAssignment.objects.filter(member=user).select_related("event_role__event"):
                ev = getattr(a.event_role, "event", None)
                if ev:
                    event_ids.add(ev.id)
            for eid in event_ids:
                ev = Event.objects.filter(id=eid).first()
                if ev and getattr(ev, "expected_amount", None):
                    expected_from_contribs += _to_decimal(ev.expected_amount)

        balance = expected_from_contribs - total_contributed
        user_rsvps = rsvps_by_user.get(user.id, [])
        total_events = len({r.event_id for r in user_rsvps if getattr(r, "event_id", None)})
        yes_count = sum(1 for r in user_rsvps if getattr(r, "status", "").lower() == "yes")
        participation = round((yes_count / total_events) * 100, 1) if total_events > 0 else 0

        if filter_choice == "owes" and not (balance > 0):
            continue
        if filter_choice == "overpaid" and not (balance < 0):
            continue
        if filter_choice == "settled" and not (balance == 0):
            continue

        members.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.username,
            "total_expected": _round_decimal(expected_from_contribs),
            "total_contributed": _round_decimal(total_contributed),
            "total_balance": _round_decimal(balance),
            "participation_percentage": participation,
        })

    html = render_to_string("dashboard/partials/_members_table.html", {"members": members}, request=request)
    return JsonResponse({"html": html})


@login_required
@user_passes_test(is_admin)
def recent_activity_partial(request):
    """
    Return rendered recent activity partial as JSON (html).
    """
    recent_rsvps = RSVP.objects.select_related("user", "event").order_by("-timestamp")[:10]
    recent_contribs = Contribution.objects.select_related("member", "event").order_by("-id")[:10]

    recent_activity = []
    for r in recent_rsvps:
        uname = getattr(r.user, "username", "Unknown")
        recent_activity.append(f"{uname} RSVP {r.status} — {getattr(r.event, 'name', 'Event')} ({getattr(r.event, 'date', '')})")
    for c in recent_contribs:
        mname = getattr(c.member, "username", "Unknown")
        recent_activity.append(f"{mname} contributed KSh {_to_decimal(c.amount)} — {getattr(c.event, 'name', 'Event')}")

    recent_activity = recent_activity[:20]
    html = render_to_string("dashboard/partials/_recent_activity.html", {"recent_activity": recent_activity}, request=request)
    return JsonResponse({"html": html})


