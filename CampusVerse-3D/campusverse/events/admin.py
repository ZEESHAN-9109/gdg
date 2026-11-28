from django.contrib import admin

from .models import Event, EventRegistration


class RegistrationInline(admin.TabularInline):
    model = EventRegistration
    extra = 0


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "venue", "start", "status")
    list_filter = ("category", "status", "venue")
    search_fields = ("title", "description")
    inlines = [RegistrationInline]
