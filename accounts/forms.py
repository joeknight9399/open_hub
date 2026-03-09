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
from .models import CustomUser

class UserForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter password"}),
        required=True,
        label="Password"
    )

    class Meta:
        model = CustomUser
        fields = [
            "username", "first_name", "last_name", "email",
            "password", "phone", "link", "role",
            "is_verified", "is_active", "is_staff"
        ]

        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter username"}),
            "first_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter first name"}),
            "last_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter last name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "Enter email"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter phone number"}),
            "link": forms.URLInput(attrs={"class": "form-control", "placeholder": "Enter profile link"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_verified": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_staff": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

        labels = {
            "username": "Username",
            "first_name": "First Name",
            "last_name": "Last Name",
            "email": "Email Address",
            "phone": "Phone",
            "link": "Profile Link",
            "role": "Role",
            "is_verified": "Is Verified",
            "is_active": "Active",
            "is_staff": "Staff Status",
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        # ✅ Hash the password before saving
        user.password = make_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user
    
   