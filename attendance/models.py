from django.db import models
from accounts.models import CustomUser
from events.models import Event

class RSVP(models.Model):
    STATUS_CHOICES = [
        ("yes", "Attending"),
        ("no", "Not Attending"),
        ("maybe", "Maybe"),
    ]

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="rsvps")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="rsvps")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "event")  # one RSVP per user per event

    def __str__(self):
        return f"{self.user.username} - {self.event.name} ({self.status})"
