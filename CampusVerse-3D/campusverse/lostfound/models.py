from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

from campus.models import Building

ITEM_CATEGORY_ICONS = {
    "electronics": "bi-phone",
    "id_card": "bi-person-vcard",
    "books": "bi-journal-bookmark",
    "clothing": "bi-handbag",
    "bags": "bi-backpack",
    "accessories": "bi-watch",
    "keys": "bi-key",
    "other": "bi-box-seam",
}


class ItemReport(models.Model):
    class Kind(models.TextChoices):
        LOST = "lost", "Lost"
        FOUND = "found", "Found"

    class Category(models.TextChoices):
        ELECTRONICS = "electronics", "Electronics"
        ID_CARD = "id_card", "ID Card"
        BOOKS = "books", "Books & Notes"
        CLOTHING = "clothing", "Clothing"
        BAGS = "bags", "Bags"
        ACCESSORIES = "accessories", "Accessories"
        KEYS = "keys", "Keys"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLAIMED = "claimed", "Claim approved"
        RETURNED = "returned", "Returned"

    kind = models.CharField(max_length=5, choices=Kind.choices, db_index=True)
    item_name = models.CharField(max_length=100)
    description = models.TextField(max_length=1000)
    category = models.CharField(max_length=12, choices=Category.choices, db_index=True)
    date = models.DateField(help_text="When the item was lost or found.")
    building = models.ForeignKey(
        Building, on_delete=models.PROTECT, related_name="item_reports", verbose_name="Approximate location"
    )
    location_detail = models.CharField("Spot detail", max_length=120, blank=True)
    collection_point = models.ForeignKey(
        Building,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collection_items",
        help_text="Where a found item can be collected.",
    )
    contact_info = models.CharField(
        max_length=120, help_text="Private — only shown to you, admins and an approved claimant."
    )
    photo = models.ImageField(upload_to="lostfound/%Y/%m/", blank=True)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="item_reports")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN, db_index=True)
    is_hidden = models.BooleanField(default=False, help_text="Hidden by a moderator.")
    moderation_note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["kind", "status"], name="item_kind_status"),
            models.Index(fields=["building", "date"], name="item_building_date"),
        ]
        permissions = [("moderate_report", "Can moderate lost-and-found reports")]

    def __str__(self):
        return f"[{self.get_kind_display()}] {self.item_name}"

    def clean(self):
        if self.date and self.date > timezone.localdate():
            raise ValidationError({"date": "The date cannot be in the future."})

    def get_absolute_url(self):
        return reverse("lostfound:detail", args=[self.pk])

    @property
    def icon(self):
        return ITEM_CATEGORY_ICONS.get(self.category, "bi-box-seam")

    @property
    def is_open(self):
        return self.status == self.Status.OPEN

    def can_view_contact(self, user):
        from accounts.roles import is_admin

        if not user.is_authenticated:
            return False
        if user == self.reporter or is_admin(user):
            return True
        return self.claims.filter(claimant=user, status=Claim.Status.APPROVED).exists()


class Claim(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    item = models.ForeignKey(ItemReport, on_delete=models.CASCADE, related_name="claims")
    claimant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="item_claims")
    message = models.TextField(
        "Proof of ownership", max_length=1000, help_text="Describe unique marks, contents, serial number…"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    response_note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["item", "claimant"], name="unique_claim_per_item")]

    def __str__(self):
        return f"Claim by {self.claimant} on {self.item}"
