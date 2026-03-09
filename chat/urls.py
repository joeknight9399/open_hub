from django.urls import path
from . import views

app_name = "chat"

urlpatterns = [
    path("", views.chat_room, name="room"),
    path("delete/<int:msg_id>/", views.delete_message, name="delete_message"),
    path("edit/<int:msg_id>/", views.edit_message, name="edit_message"),
    path("room/", views.chat_room, name="room"),
    

]
