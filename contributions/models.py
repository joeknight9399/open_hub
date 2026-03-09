from django.db import models
from accounts.models import CustomUser
from events.models import Event

class Contribution(models.Model):
    member = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="contributions"
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="contributions"
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Actual contribution amount received"
    )
    expected_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Expected or pledged contribution amount"
    )
    type = models.CharField(
        max_length=50,
        help_text="Type of contribution (e.g., cash, pledge, donation)"
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Optional description of the contribution"
    )
    date = models.DateField(
        auto_now_add=True,
        help_text="Date contribution was recorded"
    )
    verified = models.BooleanField(
        default=False,
        help_text="Mark if the contribution has been verified"
    )

    def __str__(self):
        return f"{self.member.username} - {self.event.name} ({self.amount})"
