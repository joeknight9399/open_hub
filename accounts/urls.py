from django.urls import path
from . import views
from accounts.views import AdminLoginView

urlpatterns = [
    path("register/", views.register, name="register"),
    path("verify/<uidb64>/<token>/", views.verify, name="verify"),
    path("login/", views.AdminLoginView.as_view(), name="login"),

]
