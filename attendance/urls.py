from django.urls import path
from . import views

urlpatterns = [
    path("upcoming/", views.upcoming_events, name="upcoming_events"),
    path("rsvp/<int:event_id>/", views.rsvp_event, name="rsvp_event"),
    path("overview/", views.attendance_overview, name="attendance_overview"),
    path("history/<str:username>/", views.member_attendance_history, name="member_attendance_history"),

]
