from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from events.models import Event
from .models import EventRole, MemberRoleAssignment

@login_required
def event_roles_overview(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    roles = event.roles.all().prefetch_related("assignments__member")

    context = {
        "event": event,
        "roles": roles,
    }
    return render(request, "roles/event_roles_overview.html", context)


from django.utils import timezone

@login_required
def my_event_roles(request):
    today = timezone.now().date()
    assignments = request.user.event_roles.select_related("event_role__event").filter(
        event_role__event__date__gte=today
    ).order_by("event_role__event__date")

    context = {
        "assignments": assignments,
    }
    return render(request, "roles/my_event_roles.html", context)
