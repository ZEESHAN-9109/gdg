from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "department", "year_of_study")
    list_filter = ("role", "department")
    search_fields = ("user__username", "user__first_name", "user__last_name", "student_id")
