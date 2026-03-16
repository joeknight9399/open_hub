from django.urls import path
from . import views


app_name = "dashboard"

urlpatterns = [
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-tools/", views.admin_tools, name="admin_tools"),
    path("admin-tools/add/", views.add_user, name="add_user"),
    path("admin-tools/edit/<int:user_id>/", views.edit_user, name="edit_user"),
    path("admin-tools/delete/<int:user_id>/", views.delete_user, name="delete_user"),

    path("events/add/", views.add_event, name="add_event"),
    path("events/edit/<int:event_id>/", views.edit_event, name="edit_event"),
    path("events/delete/<int:event_id>/", views.delete_event, name="delete_event"),
    
    # Contribution Management
    path("contributions/add/", views.add_contribution, name="add_contribution"),
    path("contributions/edit/<int:contribution_id>/", views.edit_contribution, name="edit_contribution"),
    path("contributions/delete/<int:contribution_id>/", views.delete_contribution, name="delete_contribution"),

    # Dedicated list pages
    path("users/", views.user_list, name="user_list"),
    path("events/", views.event_list, name="event_list"),
    path("contributions/", views.contribution_list, name="contribution_list"),

    path("roles/", views.role_list, name="role_list"),
    path("assignments/", views.assignment_list, name="assignment_list"),
    path("assignments/add/", views.add_assignment, name="add_assignment"),
    path("assignments/<int:assignment_id>/edit/", views.edit_assignment, name="edit_assignment"),
    path("assignments/<int:assignment_id>/delete/", views.delete_assignment, name="delete_assignment"),
    path("roles/add/", views.add_role, name="add_role"),
    path("roles/<int:role_id>/edit/", views.edit_role, name="edit_role"),
    path("roles/<int:role_id>/delete/", views.delete_role, name="delete_role"),

    path("rsvps/", views.rsvp_list, name="rsvp_list"),
    path("admin-dashboard/export-all-members.csv", views.export_all_members_csv, name="export_all_members_csv"),
    path("admin-dashboard/export-all-members/print/", views.export_all_members_print, name="export_all_members_pdf"),
    path("partials/members/", views.members_partial, name="members_partial"),
    path("partials/recent-activity/", views.recent_activity_partial, name="recent_activity_partial")

]
