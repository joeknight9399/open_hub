from urllib import request

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages

from accounts.models import CustomUser
from accounts.forms import UserForm, CustomUserChangeForm
from events.models import Event
from events.forms import EventForm
from contributions.models import Contribution
from contributions.forms import ContributionForm

from roles.models import EventRole, MemberRoleAssignment
from roles.forms import EventRoleForm, MemberRoleAssignmentForm
from attendance.models import RSVP
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render

def is_admin(user):
    return user.is_staff or user.is_superuser

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    return render(request, "dashboard/admin_dashboard.html")

# -------------------------
# General Dashboard Views
# -------------------------

@login_required
def home(request):
    user = request.user
    if user.role == "admin":
        return render(request, "dashboard/index.html", {"user": user})
    else:
        return render(request, "dashboard/home.html", {"user": user})


@login_required
def profile(request):
    return render(request, "dashboard/profile.html", {"user": request.user})


@login_required
def admin_tools(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    users = CustomUser.objects.all()
    return render(request, "dashboard/admin_tools.html", {"users": users})


@login_required
def events_list(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    events = Event.objects.all()
    today = timezone.now().date()
    return render(request, "dashboard/events_list.html", {"events": events, "today": today})


@login_required
def contributions_list(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    contributions = Contribution.objects.select_related("member", "event").all()
    return render(request, "dashboard/contributions_list.html", {"contributions": contributions})


@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")

    users = CustomUser.objects.all()
    events = Event.objects.all()
    contributions = Contribution.objects.select_related("member", "event").all()
    RSVPs= RSVP.objects.all()
    
    # Count RSVP statuses
    count_yes = RSVPs.filter(status="yes").count()
    count_no = RSVPs.filter(status="no").count()
    count_maybe = RSVPs.filter(status="maybe").count()
    
    context = {
        "users": users,
        "events": events,
        "contributions": contributions,
        "count_yes": count_yes,
        "count_no": count_no,
        "count_maybe": count_maybe,
    }
    return render(request, "dashboard/admin_dashboard.html", context)
    
    reports = []
    all_users = CustomUser.objects.all()

    for event in events:
        members_data = []
        total_contributed = 0
        total_balance = 0

        for user in all_users:
            user_contributions = user.contributions.filter(event=event)
            contributed = sum(c.amount for c in user_contributions)
            expected = event.expected_amount or 0
            balance = expected - contributed if expected else None
            overpaid = abs(balance) if balance is not None and balance < 0 else None

            members_data.append({
                "user": user,
                "contributed": contributed,
                "balance": balance,
                "overpaid": overpaid,
            })

            total_contributed += contributed
            if balance is not None:
                total_balance += balance

        reports.append({
            "event": event,
            "expected": event.expected_amount,
            "total": event.total_contributions,
            "members": members_data,
            "summary": {
                "count": all_users.count(),
                "total_contributed": total_contributed,
                "total_balance": total_balance,
            }
        })

    context = {
        "users": users,
        "events": events,
        "contributions": contributions,
        "reports": reports,
    }
    return render(request, "dashboard/admin_dashboard.html", context)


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
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")

    if request.method == "POST":
        form = UserForm(request.POST)
        if form.is_valid():
            form.save()  # password hashing handled in form.save()
            messages.success(request, "User added successfully.")
            return redirect("dashboard:user_list")
    else:
        form = UserForm()
    return render(request, "dashboard/add_user.html", {"form": form})


@login_required
def edit_user(request, user_id):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    user = get_object_or_404(CustomUser, id=user_id)
    if request.method == "POST":
        form = CustomUserChangeForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "User updated successfully.")
            return redirect("dashboard:user_list")
    else:
        form = CustomUserChangeForm(instance=user)
    return render(request, "dashboard/edit_user.html", {"form": form, "user": user})


@login_required
def delete_user(request, user_id):
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    contribution = get_object_or_404(Contribution, id=contribution_id)
    contribution.delete()
    messages.success(request, "Contribution deleted successfully.")
    return redirect("dashboard:contribution_list")


@login_required
def contribution_list(request):
    contributions = Contribution.objects.all()
    return render(request, "dashboard/contribution_list.html", {"contributions": contributions})



@login_required
def role_list(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    roles = EventRole.objects.all()
    return render(request, "dashboard/role_list.html", {"roles": roles})

@login_required
def add_role(request):
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    role = get_object_or_404(EventRole, id=role_id)
    role.delete()
    messages.success(request, "Role deleted successfully.")
    return redirect("dashboard:role_list")


@login_required
@login_required
def assignment_list(request):
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    assignments = MemberRoleAssignment.objects.select_related(
        "member", "event_role", "event_role__event"
    ).all()
    return render(request, "dashboard/assignment_list.html", {"assignments": assignments})

@login_required
def add_assignment(request):
    if request.user.role != "admin":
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
    if request.user.role != "admin":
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
    if request.user.role != "admin":
        return render(request, "dashboard/access_denied.html")
    assignment = get_object_or_404(MemberRoleAssignment, id=assignment_id)
    assignment.delete()
    messages.success(request, "Assignment deleted successfully.")
    return redirect("dashboard:assignment_list")

@login_required
def rsvp_list(request):
     rsvps = RSVP.objects.select_related("event", "user").order_by("-timestamp")
     return render(request, "admin/rsvps_list.html", {"rsvps": rsvps})

from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render

def is_admin(user):
    return user.is_staff or user.is_superuser

