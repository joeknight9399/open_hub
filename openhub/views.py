from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from accounts.models import CustomUser
from events.models import Event
from contributions.models import Contribution
from roles.models import MemberRoleAssignment

@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        return render(request, "user_dashboard.html")

    context = {
        "members_count": CustomUser.objects.count(),
        "events_count": Event.objects.count(),
        "total_contributions": sum(c.amount for c in Contribution.objects.all()),
        "total_roles": MemberRoleAssignment.objects.count(),
    }
    return render(request, "index.html", context)
