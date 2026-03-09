from django.db import models
from accounts.models import CustomUser

class Event(models.Model):
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=255, default="TBD")
    date = models.DateField()
    time = models.TimeField(default="00:00")
    expected_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.name} - {self.location} ({self.date} {self.time})"

    # Total contributions for this event
    def total_contributions(self):
        return sum(c.amount for c in self.contributions.all())

    # Balance for a specific member
    def balance_for_member(self, member):
        contributed = sum(c.amount for c in self.contributions.filter(member=member))
        if self.expected_amount:
            return self.expected_amount - contributed
        return 0

    # Members who have not contributed
    def non_contributors(self):
        all_members = CustomUser.objects.filter(role="member")
        contributors = CustomUser.objects.filter(contributions__event=self).distinct()
        return all_members.exclude(id__in=contributors.values_list("id", flat=True))
