from django.contrib import admin
from django.urls import path, include
from accounts.views import AdminLoginView, MemberLoginView
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("admin/", admin.site.urls),

    # Accounts (register + verify)
    path("accounts/", include(("accounts.urls", "accounts"), namespace="accounts")),

    # Dashboards
    path("dashboard/", include(("dashboard.urls", "dashboard"), namespace="dashboard")),
    path("members/", include(("members.urls", "members"), namespace="members")),

    # Chat
    path("chat/", include(("chat.urls", "chat"), namespace="chat")),

    # Authentication
    path("login/", AdminLoginView.as_view(), name="admin_login"),
    path("members/login/", MemberLoginView.as_view(), name="member_login"),
    path("logout/", auth_views.LogoutView.as_view(template_name="registration/logged_out.html"), name="logout"),

    path("members/login/", MemberLoginView.as_view(), name="login"),

    # Reports    path("reports/", include(("reports.urls", "reports"), namespace="reports")),
    path("reports/", include(("reports.urls", "reports"), namespace="reports")),

]

