from django.conf import settings
from django.db import models

KIND_ICONS = {
    "class": "bi-calendar-week",
    "event": "bi-broadcast",
    "lostfound": "bi-search-heart",
    "system": "bi-cpu",
}


class Notification(models.Model):
    class Kind(models.TextChoices):
        CLASS = "class", "Classes"
        EVENT = "event", "Events"
        LOSTFOUND = "lostfound", "Lost & Found"
        SYSTEM = "system", "System"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=150)
    message = models.CharField(max_length=400)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.SYSTEM, db_index=True)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    # Unique key for reminder-style notifications so they are generated only once per user
    dedupe_key = models.CharField(max_length=120, null=True, blank=True, unique=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read", "-created_at"], name="notif_recipient_read")]

    def __str__(self):
        return f"{self.recipient}: {self.title}"

    @property
    def icon(self):
        return KIND_ICONS.get(self.kind, "bi-bell")
