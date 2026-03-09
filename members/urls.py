from django.urls import path
from . import views

app_name = "members"

urlpatterns = [
    # Authentication
    path("login/", views.member_login, name="login"),
    path("logout/", views.member_logout, name="logout"),
    path("register/", views.member_register, name="register"),

    # Dashboard
    path("dashboard/", views.member_dashboard, name="dashboard"),

    # Profile
    path("profile/", views.profile_view, name="profile"),
    path("profile/edit/", views.profile_edit, name="edit_profile"),
    path("profile/change-password/", views.change_password, name="change_password"),

    # Events
    path("events/", views.event_list, name="event_list"),
    path("events/<int:event_id>/", views.event_detail, name="event_detail"),
    path("events/<int:event_id>/rsvp/", views.event_rsvp, name="event_rsvp"),

    # Roles
    path("roles/", views.role_assignments, name="role_assignments"),

    # Contributions
    path("contributions/", views.contribution_list, name="contribution_list"),
    path("contributions/add/", views.add_contribution, name="add_contribution"),

    # RSVPs
    path("rsvps/", views.rsvp_list, name="rsvp_list"),
]
