from django.contrib import admin
from .models import Contribution

@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = (
        "member",
        "event",
        "amount",
        "expected_amount",  # NEW FIELD
        "type",
        "verified",
        "date",
    )
    search_fields = ("member__username", "event__name")
    list_filter = ("event", "type", "verified", "date")
