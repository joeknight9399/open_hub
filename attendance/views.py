from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import RSVP
from events.models import Event

@login_required
def upcoming_events(request):
    today = timezone.now().date()
    events = Event.objects.filter(date__gte=today).order_by("date")
    return render(request, "attendance/upcoming_events.html", {"events": events})

@login_required
def rsvp_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        status = request.POST.get("status")
        RSVP.objects.update_or_create(
            user=request.user, event=event, defaults={"status": status}
        )
        return redirect("upcoming_events")
    return render(request, "attendance/rsvp_event.html", {"event": event})

@login_required
def attendance_overview(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")

    events = Event.objects.all().order_by("date")
    attendance_data = []

    for event in events:
        rsvps = event.rsvps.select_related("user")
        attendance_data.append({
            "event": event,
            "rsvps": rsvps,
            "count_yes": rsvps.filter(status="yes").count(),
            "count_no": rsvps.filter(status="no").count(),
            "count_maybe": rsvps.filter(status="maybe").count(),
        })

    return render(request, "attendance/attendance_overview.html", {"attendance_data": attendance_data})

from django.contrib.auth import get_user_model

@login_required
def member_attendance_history(request, username):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")

    User = get_user_model()
    member = get_object_or_404(User, username=username)
    rsvps = member.rsvps.select_related("event").order_by("-event__date")

    # Summary counts
    count_yes = rsvps.filter(status="yes").count()
    count_no = rsvps.filter(status="no").count()
    count_maybe = rsvps.filter(status="maybe").count()
    total_events = rsvps.count()

    participation_percentage = 0
    if total_events > 0:
        participation_percentage = round((count_yes / total_events) * 100, 1)

    context = {
        "member": member,
        "rsvps": rsvps,
        "count_yes": count_yes,
        "count_no": count_no,
        "count_maybe": count_maybe,
        "participation_percentage": participation_percentage,
        "total_events": total_events,
    }
    return render(request, "attendance/member_history.html", context)
