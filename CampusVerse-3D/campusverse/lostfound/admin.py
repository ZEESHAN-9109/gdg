from django.contrib import admin

from .models import Claim, ItemReport


class ClaimInline(admin.TabularInline):
    model = Claim
    extra = 0


@admin.register(ItemReport)
class ItemReportAdmin(admin.ModelAdmin):
    list_display = ("item_name", "kind", "category", "building", "date", "status", "is_hidden")
    list_filter = ("kind", "category", "status", "is_hidden", "building")
    search_fields = ("item_name", "description")
    inlines = [ClaimInline]
