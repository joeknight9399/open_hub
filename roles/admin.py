from django.contrib import admin
from .models import EventRole, MemberRoleAssignment

@admin.register(EventRole)
class EventRoleAdmin(admin.ModelAdmin):
    list_display = ("name", "event", "description")
    search_fields = ("name", "event__name")

@admin.register(MemberRoleAssignment)
class MemberRoleAssignmentAdmin(admin.ModelAdmin):
    list_display = ("member", "event_role", "event_name")
    search_fields = ("member__username", "event_role__name", "event_role__event__name")

    def event_name(self, obj):
        return obj.event_role.event.name
