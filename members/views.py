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


# --- Authentication ---
def member_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.role == "member":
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


# --- Dashboard ---
@login_required
def member_dashboard(request):
    member = request.user

    # Roles
    roles = MemberRoleAssignment.objects.filter(member=member).select_related("event_role", "event_role__event")

    # Upcoming Events (compare date field with today's date)
    today = timezone.now().date()
    events = Event.objects.filter(date__gte=today).order_by("date")[:5]
    for e in events:
        rsvp = RSVP.objects.filter(user=member, event=e).first()
        e.my_rsvp = rsvp.status if rsvp else None

    # Contributions
    contributions = Contribution.objects.filter(member=member).select_related("event")

    # Attendance (using RSVP as attendance records)
    attendance = RSVP.objects.filter(user=member).select_related("event").order_by("-timestamp")

    context = {
        "member": member,
        "roles": roles,
        "events": events,
        "contributions": contributions,
        "attendance": attendance,
    }
    return render(request, "members/dashboard.html", context)



# --- Profile ---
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


# --- Events ---
@login_required
def event_list(request):
    events = Event.objects.all()
    return render(request, "members/event_list.html", {"events": events})


@login_required
def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    return render(request, "members/event_detail.html", {"event": event})


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from events.models import Event
from attendance.models import RSVP

@login_required
def event_rsvp(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        status = request.POST.get("status")
        RSVP.objects.update_or_create(
            user=request.user,
            event=event,
            defaults={"status": status}
        )
        return redirect("members:dashboard")


# --- Roles ---
@login_required
def role_assignments(request):
    assignments = MemberRoleAssignment.objects.filter(member=request.user).select_related("event_role__event")
    return render(request, "members/role_assignments.html", {"assignments": assignments})


# --- Contributions ---
@login_required
def contribution_list(request):
    contributions = Contribution.objects.filter(member=request.user)
    return render(request, "members/contribution_list.html", {"contributions": contributions})


@login_required
def add_contribution(request):
    if request.method == "POST":
        # implement contribution form logic
        messages.success(request, "Contribution added successfully.")
        return redirect("members:contribution_list")
    return render(request, "members/add_contribution.html")


# --- RSVPs ---
@login_required
def rsvp_list(request):
    rsvps = RSVP.objects.filter(user=request.user).select_related("event").order_by("-timestamp")
    return render(request, "members/rsvp_list.html", {"rsvps": rsvps})
