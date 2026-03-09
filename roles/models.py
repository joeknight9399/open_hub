from django.db import models
from accounts.models import CustomUser
from events.models import Event

class EventRole(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="roles")
    name = models.CharField(max_length=100)  # e.g., Photographer, Treasurer, Usher
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.event.name})"


class MemberRoleAssignment(models.Model):
    event_role = models.ForeignKey(EventRole, on_delete=models.CASCADE, related_name="assignments")
    member = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="event_roles")

    def __str__(self):
        return f"{self.member.username} - {self.event_role.name} ({self.event_role.event.name})"

    class Meta:
        unique_together = ("event_role", "member")  # prevent duplicate assignments
