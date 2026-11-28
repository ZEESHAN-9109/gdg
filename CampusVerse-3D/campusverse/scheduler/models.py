from datetime import datetime, time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from campus.models import Classroom

DAY_START = time(8, 0)
DAY_END = time(18, 0)


class ClassSession(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        RESCHEDULED = "rescheduled", "Rescheduled"
        CANCELLED = "cancelled", "Cancelled"

    subject = models.CharField(max_length=120)
    course_code = models.CharField(max_length=20, blank=True)
    faculty = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teaching_sessions",
        limit_choices_to={"profile__role": "faculty"},
    )
    faculty_name = models.CharField(
        max_length=100, blank=True, help_text="Used when the instructor has no CampusVerse account."
    )
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT, related_name="sessions")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="Enrollment", related_name="enrolled_sessions", blank=True
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_sessions")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    change_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date", "start_time"]
        indexes = [
            models.Index(fields=["date", "start_time"], name="session_date_start"),
            models.Index(fields=["classroom", "date"], name="session_room_date"),
        ]
        constraints = [
            # Duplicate booking guard at the database level (the Python algorithm also blocks overlaps)
            models.UniqueConstraint(
                fields=["classroom", "date", "start_time"],
                condition=~Q(status="cancelled"),
                name="unique_classroom_slot",
            ),
            models.CheckConstraint(condition=Q(end_time__gt=F("start_time")), name="session_end_after_start"),
        ]
        permissions = [
            ("manage_assigned_classes", "Can manage classes they teach"),
            ("manage_all_classes", "Can manage every class on campus"),
            ("publish_schedule_change", "Can publish schedule changes to students"),
        ]

    def __str__(self):
        return f"{self.subject} · {self.date:%a %d %b} {self.start_time:%H:%M}"

    def clean(self):
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValidationError({"end_time": "End time must be after the start time."})
            if self.start_time < time(7, 0) or self.end_time > time(21, 0):
                raise ValidationError("Classes must run between 07:00 and 21:00.")

    def get_absolute_url(self):
        return reverse("scheduler:class_edit", args=[self.pk])

    @property
    def faculty_display(self):
        if self.faculty:
            return self.faculty.get_full_name() or self.faculty.get_username()
        return self.faculty_name or "—"

    @property
    def duration_minutes(self):
        s = datetime.combine(self.date, self.start_time)
        e = datetime.combine(self.date, self.end_time)
        return int((e - s).total_seconds() // 60)

    @property
    def start_dt(self):
        return timezone.make_aware(datetime.combine(self.date, self.start_time))

    @property
    def end_dt(self):
        return timezone.make_aware(datetime.combine(self.date, self.end_time))

    @property
    def is_live(self):
        now = timezone.now()
        return self.status != self.Status.CANCELLED and self.start_dt <= now < self.end_dt


class Enrollment(models.Model):
    session = models.ForeignKey(ClassSession, on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["session", "student"], name="unique_enrollment")]

    def __str__(self):
        return f"{self.student} → {self.session}"
