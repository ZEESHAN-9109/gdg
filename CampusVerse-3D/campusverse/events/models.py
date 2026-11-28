from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from campus.models import Building

CATEGORY_ICONS = {
    "hackathon": "bi-code-slash",
    "workshop": "bi-tools",
    "seminar": "bi-easel",
    "cultural": "bi-music-note-beamed",
    "sports": "bi-dribbble",
    "club": "bi-stars",
}


class Event(models.Model):
    class Category(models.TextChoices):
        HACKATHON = "hackathon", "Hackathon"
        WORKSHOP = "workshop", "Workshop"
        SEMINAR = "seminar", "Seminar"
        CULTURAL = "cultural", "Cultural Event"
        SPORTS = "sports", "Sports"
        CLUB = "club", "Club Activity"

    class Status(models.TextChoices):
        PUBLISHED = "published", "Published"
        CANCELLED = "cancelled", "Cancelled"

    title = models.CharField(max_length=150)
    description = models.TextField(max_length=3000)
    category = models.CharField(max_length=12, choices=Category.choices, db_index=True)
    venue = models.ForeignKey(Building, on_delete=models.PROTECT, related_name="events")
    venue_detail = models.CharField("Room / spot", max_length=100, blank=True)
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organized_events")
    organizer_name = models.CharField("Organising club / department", max_length=100, blank=True)
    start = models.DateTimeField(db_index=True)
    end = models.DateTimeField()
    registration_deadline = models.DateTimeField()
    capacity = models.PositiveIntegerField(default=100, validators=[MinValueValidator(1), MaxValueValidator(10000)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PUBLISHED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start"]
        indexes = [
            models.Index(fields=["status", "start"], name="event_status_start"),
            models.Index(fields=["category", "start"], name="event_category_start"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(end__gt=F("start")), name="event_end_after_start"),
            models.CheckConstraint(condition=Q(registration_deadline__lte=F("start")), name="event_deadline_before_start"),
        ]
        permissions = [
            ("publish_event", "Can publish campus events"),
            ("view_event_registrations", "Can view registrations for own events"),
            ("manage_all_events", "Can manage every campus event"),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        errors = {}
        if self.start and self.end and self.end <= self.start:
            errors["end"] = "The event must end after it starts."
        if self.start and self.registration_deadline and self.registration_deadline > self.start:
            errors["registration_deadline"] = "Registration must close before the event starts."
        if errors:
            raise ValidationError(errors)

    def get_absolute_url(self):
        return reverse("events:detail", args=[self.pk])

    @property
    def icon(self):
        return CATEGORY_ICONS.get(self.category, "bi-calendar-event")

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED

    @property
    def is_today(self):
        return timezone.localtime(self.start).date() == timezone.localdate()

    @property
    def is_past(self):
        return self.end <= timezone.now()

    @property
    def is_live(self):
        now = timezone.now()
        return self.start <= now < self.end

    @property
    def participant_count(self):
        value = getattr(self, "num_registered", None)
        return value if value is not None else self.registrations.count()

    @property
    def seats_left(self):
        return max(self.capacity - self.participant_count, 0)

    @property
    def fill_percent(self):
        return min(100, round(self.participant_count * 100 / self.capacity)) if self.capacity else 0

    @property
    def registration_open(self):
        return (
            not self.is_cancelled
            and timezone.now() <= self.registration_deadline
            and self.seats_left > 0
        )


class EventRegistration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="event_registrations")
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["registered_at"]
        constraints = [models.UniqueConstraint(fields=["event", "student"], name="unique_event_registration")]

    def __str__(self):
        return f"{self.student} @ {self.event}"
