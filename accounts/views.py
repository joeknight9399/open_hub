from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings

from .forms import MemberRegistrationForm
from .models import CustomUser
from django.contrib.auth.decorators import login_required
from django.contrib import messages


def register(request):
    if request.method == "POST":
        form = MemberRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # inactive until verified
            user.save()

            # Generate verification token + link
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            verify_link = request.build_absolute_uri(
                f"/accounts/verify/{uid}/{token}/"
            )

            # Send verification email
            send_mail(
                "OpenHub Account Verification",
                f"Click the link to verify your account: {verify_link}",
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )

            return render(request, "accounts/verify_sent.html")
    else:
        form = MemberRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def verify(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user and default_token_generator.check_token(user, token):
        user.is_active = True
        user.is_verified = True
        user.save()
        login(request, user)

        # Redirect based on role
        if user.is_staff or user.is_superuser:
            return redirect("dashboard:admin_dashboard")
        else:
            return redirect("members:dashboard")
    else:
        return render(request, "accounts/verify_failed.html")


from django.contrib.auth.views import LoginView

class AdminLoginView(LoginView):
    template_name = "registration/admin_login.html"
    def get_success_url(self):
        return "/dashboard/admin-dashboard/"


from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView

class MemberLoginView(LoginView):
    template_name = "members/login.html"
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Force the AuthenticationForm into the context
        context["form"] = AuthenticationForm(self.request)
        return context

    def get_success_url(self):
        return "/members/dashboard/"
    
    
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import get_user_model
from .forms import UserForm

User = get_user_model()

def edit_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        form = UserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            return redirect("dashboard:user_list")  # adjust to your actual user list view name
    else:
        form = UserForm(instance=user)

    return render(request, "accounts/edit_user.html", {"form": form, "user": user})
   
   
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
