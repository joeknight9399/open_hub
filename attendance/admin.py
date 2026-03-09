from django.contrib import admin
from .models import RSVP

@admin.register(RSVP)
class RSVPAdmin(admin.ModelAdmin):
    list_display = ("user", "event", "status", "timestamp")
    list_filter = ("status", "event")
    search_fields = ("user__username", "event__name")
