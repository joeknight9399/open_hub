from django.urls import path
from . import views
from accounts.views import AdminLoginView

namespace = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("verify/<uidb64>/<token>/", views.verify, name="verify"),
    path("login/", views.AdminLoginView.as_view(), name="login"),
    path("edit/<int:pk>/", views.edit_user, name="edit_user"),

]
