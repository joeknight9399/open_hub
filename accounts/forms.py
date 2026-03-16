from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class MemberRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(required=False)

    class Meta:
        model = CustomUser
        fields = ("username", "email", "phone", "password1", "password2")
        
        
class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(required=False)

    class Meta:
        model = CustomUser
        fields = ("username", "email", "phone", "password1", "password2")


class CustomUserChangeForm(forms.ModelForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(required=False)

    class Meta:
        model = CustomUser
        fields = ("username", "email", "phone")

from django import forms
from django.contrib.auth.hashers import make_password
from django.contrib.admin.widgets import FilteredSelectMultiple
from .models import CustomUser

class UserForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter password"}),
        required=False,  # optional when editing
        label="Password"
    )

    class Meta:
        model = CustomUser
        fields = [
            "username", "first_name", "last_name", "email",
            "password", "phone", "link", "role",
            "is_verified", "is_active", "is_staff", "is_superuser",
            "groups", "user_permissions",   # ✅ include these
            "last_login", "date_joined",
        ]

        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "link": forms.URLInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_verified": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_staff": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_superuser": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "groups": FilteredSelectMultiple("Groups", is_stacked=False),
            "user_permissions": FilteredSelectMultiple("Permissions", is_stacked=False),
            "last_login": forms.DateTimeInput(attrs={"class": "form-control", "readonly": "readonly"}),
            "date_joined": forms.DateTimeInput(attrs={"class": "form-control", "readonly": "readonly"}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password"):
            user.password = make_password(self.cleaned_data["password"])
        if commit:
            user.save()
            self.save_m2m()  # ✅ ensures groups & permissions are saved
        return user

