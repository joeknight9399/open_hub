from django import forms
from .models import EventRole, MemberRoleAssignment

class EventRoleForm(forms.ModelForm):
    class Meta:
        model = EventRole
        fields = ["event", "name", "description"]
        widgets = {
            "event": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class MemberRoleAssignmentForm(forms.ModelForm):
    class Meta:
        model = MemberRoleAssignment
        fields = ["member", "event_role"]
        widgets = {
            "member": forms.Select(attrs={"class": "form-select"}),
            "event_role": forms.Select(attrs={"class": "form-select"}),
        }
