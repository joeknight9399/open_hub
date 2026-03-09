from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.http import HttpResponse
import csv

from events.models import Event
from attendance.models import RSVP
from contributions.models import Contribution
from roles.models import EventRole, MemberRoleAssignment
from accounts.models import CustomUser


# -------------------------
# Event Report
# -------------------------
@login_required
def event_report(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    # Attendance summary
    rsvps = RSVP.objects.filter(event=event)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()

    # Contributions summary
    contributions = Contribution.objects.filter(event=event)
    total_contributed = sum(c.amount for c in contributions)
    expected_contributions = sum(c.expected_amount for c in contributions)

    # Roles summary
    roles = EventRole.objects.filter(event=event).prefetch_related("assignments__member")

    context = {
        "event": event,
        "count_yes": count_yes,
        "count_no": count_no,
        "count_maybe": count_maybe,
        "total_contributed": total_contributed,
        "expected_contributions": expected_contributions,
        "roles": roles,
    }
    return render(request, "reports/event_report.html", context)


# -------------------------
# Member Report
# -------------------------
@login_required
def member_report(request, username):
    User = get_user_model()
    member = get_object_or_404(User, username=username)

    # Attendance
    rsvps = RSVP.objects.filter(user=member).select_related("event").order_by("-event__date")
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()
    total_events = rsvps.count()
    participation_percentage = round((count_yes / total_events) * 100, 1) if total_events > 0 else 0

    # Contributions
    contributions = Contribution.objects.filter(member=member).select_related("event")
    total_contributed = sum(c.amount for c in contributions)
    expected_contributions = sum(c.expected_amount for c in contributions)
    balance = expected_contributions - total_contributed

    # Roles
    roles = MemberRoleAssignment.objects.filter(member=member).select_related("event_role__event")

    context = {
        "member": member,
        "rsvps": rsvps,
        "count_yes": count_yes,
        "count_no": count_no,
        "count_maybe": count_maybe,
        "participation_percentage": participation_percentage,
        "total_events": total_events,
        "total_contributed": total_contributed,
        "expected_contributions": expected_contributions,
        "balance": balance,
        "roles": roles,
    }
    return render(request, "reports/member_report.html", context)


# -------------------------
# Organization Report
# -------------------------
@login_required
def organization_report(request):
    # Attendance summary across all events
    all_rsvps = RSVP.objects.all()
    total_yes = all_rsvps.filter(status="yes").count()
    total_no = all_rsvps.filter(status="no").count()
    total_maybe = all_rsvps.filter(status="maybe").count()
    total_rsvps = all_rsvps.count()
    attendance_percentage = round((total_yes / total_rsvps) * 100, 1) if total_rsvps > 0 else 0

    # Contributions summary
    all_contributions = Contribution.objects.all()
    total_contributed = sum(c.amount for c in all_contributions)

    # Roles summary
    all_roles = MemberRoleAssignment.objects.select_related("event_role__event", "member")
    total_roles_assigned = all_roles.count()

    # Members and events summary
    members = CustomUser.objects.count()
    events = Event.objects.count()

    context = {
        "total_yes": total_yes,
        "total_no": total_no,
        "total_maybe": total_maybe,
        "attendance_percentage": attendance_percentage,
        "total_contributed": total_contributed,
        "total_roles_assigned": total_roles_assigned,
        "members": members,
        "events": events,
    }
    return render(request, "reports/organization_report.html", context)


# -------------------------
# Export Organization Report (CSV)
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

    # Recalculate values
    all_rsvps = RSVP.objects.all()
    total_yes = all_rsvps.filter(status="yes").count()
    total_no = all_rsvps.filter(status="no").count()
    total_maybe = all_rsvps.filter(status="maybe").count()
    total_rsvps = all_rsvps.count()
    attendance_percentage = round((total_yes / total_rsvps) * 100, 1) if total_rsvps > 0 else 0

    all_contributions = Contribution.objects.all()
    total_contributed = sum(c.amount for c in all_contributions)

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

# Event Report CSV Export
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
    total_contributed = sum(c.amount for c in contributions)
    expected_contributions = sum(c.expected_amount for c in contributions)

    writer.writerow([event.name, count_yes, count_no, count_maybe, total_contributed, expected_contributions])
    return response


# Member Report CSV Export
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
    total_contributed = sum(c.amount for c in contributions)
    expected_contributions = sum(c.expected_amount for c in contributions)
    balance = expected_contributions - total_contributed

    writer.writerow([member.username, count_yes, count_no, count_maybe, participation_percentage, total_contributed, expected_contributions, balance])
    return response


from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

# Event Report PDF Export
@login_required
def export_event_report_pdf(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="event_{event_id}_report.pdf"'

    p = canvas.Canvas(response, pagesize=A4)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, 800, f"Event Report: {event.name}")

    # Attendance
    rsvps = RSVP.objects.filter(event=event)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Yes: {count_yes}, No: {count_no}, Maybe: {count_maybe}")

    # Contributions
    contributions = Contribution.objects.filter(event=event)
    total_contributed = sum(c.amount for c in contributions)
    expected_contributions = sum(c.expected_amount for c in contributions)
    p.drawString(100, 750, f"Total Contributed: {total_contributed}, Expected: {expected_contributions}")

    p.showPage()
    p.save()
    return response


# Member Report PDF Export
@login_required
def export_member_report_pdf(request, username):
    User = get_user_model()
    member = get_object_or_404(User, username=username)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="member_{username}_report.pdf"'

    p = canvas.Canvas(response, pagesize=A4)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, 800, f"Member Report: {member.username}")

    # Attendance
    rsvps = RSVP.objects.filter(user=member)
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()
    total_events = rsvps.count()
    participation_percentage = round((count_yes / total_events) * 100, 1) if total_events > 0 else 0

    p.setFont("Helvetica", 12)
    p.drawString(100, 770, f"Yes: {count_yes}, No: {count_no}, Maybe: {count_maybe}")
    p.drawString(100, 750, f"Participation: {participation_percentage}%")

    # Contributions
    contributions = Contribution.objects.filter(member=member)
    total_contributed = sum(c.amount for c in contributions)
    expected_contributions = sum(c.expected_amount for c in contributions)
    balance = expected_contributions - total_contributed
    p.drawString(100, 730, f"Contributed: {total_contributed}, Expected: {expected_contributions}, Balance: {balance}")

    p.showPage()
    p.save()
    return response

