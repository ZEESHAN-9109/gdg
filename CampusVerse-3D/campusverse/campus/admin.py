from django.contrib import admin

from .models import Building, Classroom


class ClassroomInline(admin.TabularInline):
    model = Classroom
    extra = 0


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "kind", "is_lost_found_desk")
    list_filter = ("kind",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ClassroomInline]


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "building", "floor", "capacity", "room_type")
    list_filter = ("building", "room_type")
