from django.urls import path
from . import views

urlpatterns = [
    path("event/<int:event_id>/roles/", views.event_roles_overview, name="event_roles_overview"),
    path("my-roles/", views.my_event_roles, name="my_event_roles"),


]
