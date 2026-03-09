from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
     link = models.URLField(blank=True, null=True)
     phone = models.CharField(max_length=15, blank=True, null=True)
     is_verified = models.BooleanField(default=False)  # email/phone verification
     role = models.CharField(
        max_length=20,
        choices=[
            ("member", "Member"),
            ("admin", "Admin"),
            ("moderator", "Moderator"),
        ],
        default="member"
    )

     def __str__(self):
        return self.username
    
@property
def total_contributions(self):
    return sum(c.amount for c in self.contributions.all())

def contributions_for_event(self, event):
    return sum(c.amount for c in self.contributions.filter(event=event))

def balance_for_event(self, event):
    expected = event.expected_amount or 0
    contributed = self.contributions_for_event(event)
    return expected - contributed

