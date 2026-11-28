from django.contrib import admin

from .models import ClassSession, Enrollment


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0


@admin.register(ClassSession)
class ClassSessionAdmin(admin.ModelAdmin):
    list_display = ("subject", "date", "start_time", "end_time", "classroom", "faculty", "status")
    list_filter = ("status", "date", "classroom__building")
    search_fields = ("subject", "course_code")
    inlines = [EnrollmentInline]
