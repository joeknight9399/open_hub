from django import forms
from .models import Contribution

class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ["member", "event", "amount", "date"]

        widgets = {
            "member": forms.Select(attrs={"class": "form-select"}),
            "event": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Enter amount"}),
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }

        labels = {
            "member": "Contributor",
            "event": "Event",
            "amount": "Contribution Amount",
            "date": "Date",
        }

from django import forms
from .models import Event

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["name", "date", "expected_amount", "location"]

        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter event name"}),
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "expected_amount": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Expected contribution amount"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "Enter event location"}),
        }

        labels = {
            "name": "Event Name",
            "date": "Event Date",
            "expected_amount": "Expected Contribution",
            "location": "Location",
        }

        
        
from django import forms
from .models import CustomUser

class UserForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter password"}),
        required=True
    )

    class Meta:
        model = CustomUser
        fields = [
            "username", "first_name", "last_name", "email",
            "password", "phone", "link", "role",
            "is_verified", "is_active", "is_staff"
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
        }
