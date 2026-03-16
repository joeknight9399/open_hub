from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.http import HttpResponse
import csv
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

from django.db.models import OuterRef, Subquery

from events.models import Event
from attendance.models import RSVP
from contributions.models import Contribution
from roles.models import EventRole, MemberRoleAssignment
from accounts.models import CustomUser


def _to_decimal(value):
    """Safely convert numeric-like values to Decimal."""
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


def _round_decimal(value, places=2):
    """Round a Decimal to given places and return Decimal."""
    q = Decimal("1." + "0" * places)
    return (value.quantize(q, rounding=ROUND_HALF_UP))


def calculate_event_expected(event, attendee_count):
    """
    Determine expected contribution for the event.
    Returns a tuple (total_expected Decimal, per_member_expected Decimal).
    """
    event_expected_total = getattr(event, "expected_amount", None)
    event_expected_is_total = getattr(event, "expected_is_total", False)

    if event_expected_total:
        total_expected = _to_decimal(event_expected_total)
        if event_expected_is_total:
            per_member_expected = total_expected / Decimal(max(1, attendee_count))
        else:
            per_member_expected = total_expected
            total_expected = per_member_expected * Decimal(max(1, attendee_count))
        return _round_decimal(total_expected), _round_decimal(per_member_expected)

    contributions = Contribution.objects.filter(event=event)
    contrib_expected_total = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in contributions), Decimal("0"))
    if contrib_expected_total:
        per_member_expected = contrib_expected_total / Decimal(max(1, attendee_count))
        return _round_decimal(contrib_expected_total), _round_decimal(per_member_expected)

    return Decimal("0"), Decimal("0")


# -------------------------
# Event Report
# -------------------------
@login_required
def event_report(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    # ---------- Attendance (use latest RSVP per user) ----------
    User = get_user_model()

    latest_rsvp_qs = RSVP.objects.filter(event=event, user=OuterRef('pk')).order_by('-id')
    rsvp_users = User.objects.filter(pk__in=RSVP.objects.filter(event=event).values('user')).annotate(
        latest_status=Subquery(latest_rsvp_qs.values('status')[:1])
    )

    count_yes = rsvp_users.filter(latest_status__iexact='yes').count()
    count_no = rsvp_users.filter(latest_status__iexact='no').count()
    count_maybe = rsvp_users.filter(latest_status__iexact='maybe').count()
    total_responders = rsvp_users.count()

    # ---------- Contributions summary (per event) ----------
    contributions = Contribution.objects.filter(event=event).select_related("member")
    total_contributed = sum((_to_decimal(c.amount) for c in contributions), Decimal("0"))
    expected_contributions_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in contributions), Decimal("0"))

    # ---------- Roles and member-level breakdown ----------
    assignment_qs = MemberRoleAssignment.objects.filter(
        event_role__event=event
    ).select_related("member", "event_role")

    assigned_members = {a.member for a in assignment_qs}
    contributed_members = {c.member for c in contributions}
    rsvp_members = {r.user for r in RSVP.objects.filter(event=event) if getattr(r, "user", None) is not None}

    all_members = set()
    all_members.update(assigned_members)
    all_members.update(contributed_members)
    all_members.update(rsvp_members)

    contribs_by_member = {}
    for c in contributions:
        contribs_by_member.setdefault(c.member.id, []).append(c)

    assignments_by_member = {}
    for a in assignment_qs:
        assignments_by_member.setdefault(a.member.id, []).append(a)

    rsvp_count = total_responders
    assigned_count = len(assigned_members)
    fallback_count = rsvp_count or assigned_count or max(1, len(all_members))

    computed_total_expected, computed_per_member_expected = calculate_event_expected(event, fallback_count)

    members_data = []
    for member in sorted(all_members, key=lambda u: getattr(u, "username", str(u))):
        member_contribs = contribs_by_member.get(member.id, [])
        contributed = sum((_to_decimal(c.amount) for c in member_contribs), Decimal("0"))

        expected_from_contribs = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in member_contribs), Decimal("0"))

        if expected_from_contribs > Decimal("0"):
            expected = expected_from_contribs
        else:
            expected = computed_per_member_expected

        if contributed >= expected:
            balance = Decimal("0")
            overpaid = contributed - expected
        else:
            balance = expected - contributed
            overpaid = Decimal("0")

        member_assigns = assignments_by_member.get(member.id, [])
        roles = []
        for a in member_assigns:
            role_obj = getattr(a, "event_role", None)
            if not role_obj:
                continue
            role_label = (
                getattr(role_obj, "name", None)
                or getattr(role_obj, "title", None)
                or getattr(role_obj, "role_name", None)
                or getattr(role_obj, "label", None)
                or str(role_obj)
            )
            if role_label:
                roles.append(role_label)

        member_rsvp = RSVP.objects.filter(event=event, user=member).order_by('-id').first()
        rsvp_status = member_rsvp.status if member_rsvp else None

        members_data.append({
            "member": member,
            "roles": roles,
            "contributed": _round_decimal(contributed),
            "expected": _round_decimal(expected),
            "balance": _round_decimal(balance),
            "overpaid": _round_decimal(overpaid),
            "rsvp_status": rsvp_status,
        })

    context = {
        "event": event,
        "count_yes": count_yes,
        "count_no": count_no,
        "count_maybe": count_maybe,
        "total_responders": total_responders,
        "total_contributed": _round_decimal(total_contributed),
        "expected_contributions_from_contribs": _round_decimal(expected_contributions_from_contribs),
        "computed_total_expected": _round_decimal(computed_total_expected),
        "computed_per_member_expected": _round_decimal(computed_per_member_expected),
        "members_data": members_data,
    }
    return render(request, "reports/event_report.html", context)


# -------------------------
# Member Report
# -------------------------
# Replace the existing member_report function in reports/views.py with this version.

@login_required
def member_report(request, username):
    User = get_user_model()
    member = get_object_or_404(User, username=username)

    # Attendance (per member)
    rsvps = RSVP.objects.filter(user=member).select_related("event").order_by("-event__date")
    count_yes = rsvps.filter(status__iexact="yes").count()
    count_no = rsvps.filter(status__iexact="no").count()
    count_maybe = rsvps.filter(status__iexact="maybe").count()
    total_events = rsvps.count()
    participation_percentage = round((count_yes / total_events) * 100, 1) if total_events > 0 else 0

    # Contributions (per member)
    contributions = Contribution.objects.filter(member=member).select_related("event")
    total_contributed = sum((_to_decimal(c.amount) for c in contributions), Decimal("0"))
    expected_contributions = sum((_to_decimal(getattr(c, "expected_amount", 0)) for c in contributions), Decimal("0"))
    balance = expected_contributions - total_contributed

    # Roles (grouped by event)
    assignments = MemberRoleAssignment.objects.filter(member=member).select_related("event_role__event", "event_role")
    roles_by_event = {}
    for a in assignments:
        ev = a.event_role.event
        roles_by_event.setdefault(ev.id, {"event": ev, "roles": []})
        role_obj = a.event_role
        role_label = (
            getattr(role_obj, "name", None)
            or getattr(role_obj, "title", None)
            or getattr(role_obj, "role_name", None)
            or getattr(role_obj, "label", None)
            or str(role_obj)
        )
        roles_by_event[ev.id]["roles"].append(role_label)

    # Per-event contribution summary for this member
    contribs_by_event = {}
    for c in contributions:
        eid = c.event.id
        contribs_by_event.setdefault(eid, {"event": c.event, "contributed": Decimal("0"), "expected_from_contribs": Decimal("0")})
        contribs_by_event[eid]["contributed"] += _to_decimal(c.amount)
        contribs_by_event[eid]["expected_from_contribs"] += _to_decimal(getattr(c, "expected_amount", 0))

    # Build list of event ids the member is associated with
    event_ids = set()
    event_ids.update([r.event.id for r in rsvps if getattr(r, "event", None) is not None])
    event_ids.update([c.event.id for c in contributions])
    event_ids.update([a.event_role.event.id for a in assignments])

    events_data = []
    # Totals aggregated across events for this member
    member_total_expected = Decimal("0")
    member_total_contributed = Decimal("0")

    for eid in sorted(event_ids):
        # get event object
        ev = None
        if eid in contribs_by_event:
            ev = contribs_by_event[eid]["event"]
        elif eid in roles_by_event:
            ev = roles_by_event[eid]["event"]
        else:
            ev = Event.objects.filter(id=eid).first()

        # contributed by this member for this event
        ev_contrib = contribs_by_event.get(eid, {}).get("contributed", Decimal("0"))
        ev_expected_from_contribs = contribs_by_event.get(eid, {}).get("expected_from_contribs", Decimal("0"))

        # Determine attendee count for this event (distinct responders)
        attendee_count = RSVP.objects.filter(event=ev).values('user').distinct().count()
        if attendee_count == 0:
            assigned_qs = MemberRoleAssignment.objects.filter(event_role__event=ev).select_related("member")
            attendee_count = assigned_qs.count() or 1

        # Compute event-level expected totals and per-member expected
        computed_total_expected, computed_per_member_expected = calculate_event_expected(ev, attendee_count)

        # For this member, expected is contribution-level expected if present, otherwise computed per-member expected
        if ev_expected_from_contribs > Decimal("0"):
            expected_for_member = ev_expected_from_contribs
        else:
            expected_for_member = computed_per_member_expected

        # Aggregate totals
        member_total_expected += expected_for_member
        member_total_contributed += ev_contrib

        # Compute balance/overpaid for this member for this event
        if ev_contrib >= expected_for_member:
            balance_for_member = Decimal("0")
            overpaid_for_member = ev_contrib - expected_for_member
        else:
            balance_for_member = expected_for_member - ev_contrib
            overpaid_for_member = Decimal("0")

        events_data.append({
            "event": ev,
            "expected": _round_decimal(expected_for_member),
            "contributed": _round_decimal(ev_contrib),
            "balance": _round_decimal(balance_for_member),
            "overpaid": _round_decimal(overpaid_for_member),
            "roles": roles_by_event.get(eid, {}).get("roles", []),
            "rsvp_status": RSVP.objects.filter(event=ev, user=member).order_by('-id').first().status if RSVP.objects.filter(event=ev, user=member).exists() else None,
        })

    # Member-level totals
    member_total_balance = member_total_expected - member_total_contributed

    context = {
        "member": member,
        "rsvps": rsvps,
        "count_yes": count_yes,
        "count_no": count_no,
        "count_maybe": count_maybe,
        "participation_percentage": participation_percentage,
        "total_events": total_events,
        "total_contributed": _round_decimal(total_contributed),
        "expected_contributions": _round_decimal(expected_contributions),
        "balance": _round_decimal(balance),
        "assignments": assignments,
        "events_data": events_data,
        # New totals for admin visibility
        "member_total_expected": _round_decimal(member_total_expected),
        "member_total_contributed": _round_decimal(member_total_contributed),
        "member_total_balance": _round_decimal(member_total_balance),
    }
    return render(request, "reports/member_report.html", context)

# -------------------------
# Organization Report and exports (unchanged)
# -------------------------
@login_required
def organization_report(request):
    all_rsvps = RSVP.objects.all()
    total_yes = all_rsvps.filter(status__iexact="yes").count()
    total_no = all_rsvps.filter(status__iexact="no").count()
    total_maybe = all_rsvps.filter(status__iexact="maybe").count()
    total_rsvps = all_rsvps.count()
    attendance_percentage = round((total_yes / total_rsvps) * 100, 1) if total_rsvps > 0 else 0

    all_contributions = Contribution.objects.all()
    total_contributed = sum((_to_decimal(c.amount) for c in all_contributions), Decimal("0"))

    all_roles = MemberRoleAssignment.objects.select_related("event_role__event", "member")
    total_roles_assigned = all_roles.count()

    members = CustomUser.objects.count()
    events = Event.objects.count()

    context = {
        "total_yes": total_yes,
        "total_no": total_no,
        "total_maybe": total_maybe,
        "attendance_percentage": attendance_percentage,
        "total_contributed": _round_decimal(total_contributed),
        "total_roles_assigned": total_roles_assigned,
        "members": members,
        "events": events,
    }
    return render(request, "reports/organization_report.html", context)


# CSV / PDF export functions remain the same as before (keep your existing implementations)



# -------------------------
# CSV / PDF Export helpers (unchanged logic)
# -------------------------
@login_required
def export_organization_report_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="organization_report.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Total Yes", "Total No", "Total Maybe",
        "Attendance %", "Total Contributed",
        "Total Roles Assigned", "Members", "Events"
    ])

    all_rsvps = RSVP.objects.all()
    total_yes = all_rsvps.filter(status="yes").count()
    total_no = all_rsvps.filter(status="no").count()
    total_maybe = all_rsvps.filter(status="maybe").count()
    total_rsvps = all_rsvps.count()
    attendance_percentage = round((total_yes / total_rsvps) * 100, 1) if total_rsvps > 0 else 0

    all_contributions = Contribution.objects.all()
    total_contributed = sum((c.amount or 0) for c in all_contributions)

    all_roles = MemberRoleAssignment.objects.all()
    total_roles_assigned = all_roles.count()

    members = CustomUser.objects.count()
    events = Event.objects.count()

    writer.writerow([
        total_yes, total_no, total_maybe,
        attendance_percentage, total_contributed,
        total_roles_assigned, members, events
    ])
    return response


@login_required
def export_event_report_csv(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="event_{event_id}_report.csv"'
    writer = csv.writer(response)
    writer.writerow(["Event", "Yes", "No", "Maybe", "Total Contributed", "Expected Contributions"])

    rsvps = RSVP.objects.filter(event=event)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()

    contributions = Contribution.objects.filter(event=event)
    total_contributed = sum((c.amount or 0) for c in contributions)
    expected_contributions = sum((getattr(c, "expected_amount", 0) or 0) for c in contributions)

    writer.writerow([event.name, count_yes, count_no, count_maybe, total_contributed, expected_contributions])
    return response


@login_required
def export_member_report_csv(request, username):
    User = get_user_model()
    member = get_object_or_404(User, username=username)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="member_{username}_report.csv"'
    writer = csv.writer(response)
    writer.writerow(["Member", "Yes", "No", "Maybe", "Participation %", "Total Contributed", "Expected Contributions", "Balance"])

    rsvps = RSVP.objects.filter(user=member)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()
    total_events = rsvps.count()
    participation_percentage = round((count_yes / total_events) * 100, 1) if total_events > 0 else 0

    contributions = Contribution.objects.filter(member=member)
    total_contributed = sum((c.amount or 0) for c in contributions)
    expected_contributions = sum((getattr(c, "expected_amount", 0) or 0) for c in contributions)
    balance = expected_contributions - total_contributed

    writer.writerow([member.username, count_yes, count_no, count_maybe, participation_percentage, total_contributed, expected_contributions, balance])
    return response


from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4


@login_required
def export_event_report_pdf(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="event_{event_id}_report.pdf"'
    p = canvas.Canvas(response, pagesize=A4)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, 800, f"Event Report: {event.name}")

    rsvps = RSVP.objects.filter(event=event)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Yes: {count_yes}, No: {count_no}, Maybe: {count_maybe}")

    contributions = Contribution.objects.filter(event=event)
    total_contributed = sum((c.amount or 0) for c in contributions)
    expected_contributions = sum((getattr(c, "expected_amount", 0) or 0) for c in contributions)
    p.drawString(100, 750, f"Total Contributed: {total_contributed}, Expected: {expected_contributions}")

    p.showPage()
    p.save()
    return response


@login_required
def export_member_report_pdf(request, username):
    User = get_user_model()
    member = get_object_or_404(User, username=username)
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="member_{username}_report.pdf"'
    p = canvas.Canvas(response, pagesize=A4)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, 800, f"Member Report: {member.username}")

    rsvps = RSVP.objects.filter(user=member)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()
    total_events = rsvps.count()
    participation_percentage = round((count_yes / total_events) * 100, 1) if total_events > 0 else 0

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Yes: {count_yes}, No: {count_no}, Maybe: {count_maybe}")
    p.drawString(100, 750, f"Participation: {participation_percentage}%")

    contributions = Contribution.objects.filter(member=member)
    total_contributed = sum((c.amount or 0) for c in contributions)
    expected_contributions = sum((getattr(c, "expected_amount", 0) or 0) for c in contributions)
    balance = expected_contributions - total_contributed
    p.drawString(100, 730, f"Contributed: {total_contributed}, Expected: {expected_contributions}, Balance: {balance}")

    p.showPage()
    p.save()
    return response


# in dashboard/views.py (or appropriate app)
from django.shortcuts import render
from accounts.models import CustomUser

def member_list(request):
    members = CustomUser.objects.all().order_by('username')
    return render(request, 'dashboard/member_list.html', {'members': members})

