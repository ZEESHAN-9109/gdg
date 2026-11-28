from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from campus.models import Building
from notifications.models import Notification
from notifications.reminders import run_due_reminders

from .models import Event, EventRegistration

User = get_user_model()


class EventRegistrationTests(TestCase):
    def setUp(self):
        self.venue = Building.objects.create(name="Hall", slug="hall", code="HL", kind="auditorium")
        self.org = User.objects.create_user("org", password="Pass@12345")
        self.org.profile.role = "faculty"
        self.org.profile.save()
        self.stu = User.objects.create_user("stu", password="Pass@12345")
        start = timezone.now() + timedelta(hours=6)
        self.event = Event.objects.create(
            title="Hack Night", description="x", category="hackathon", venue=self.venue, organizer=self.org,
            start=start, end=start + timedelta(hours=3), registration_deadline=start - timedelta(hours=1), capacity=1,
        )

    def test_register_and_cancel(self):
        self.client.login(username="stu", password="Pass@12345")
        self.client.post(reverse("events:register", args=[self.event.pk]))
        self.assertEqual(self.event.registrations.count(), 1)
        self.client.post(reverse("events:unregister", args=[self.event.pk]))
        self.assertEqual(self.event.registrations.count(), 0)

    def test_duplicate_registration_blocked(self):
        EventRegistration.objects.create(event=self.event, student=self.stu)
        with self.assertRaises(IntegrityError):
            EventRegistration.objects.create(event=self.event, student=self.stu)

    def test_double_post_creates_single_registration(self):
        self.client.login(username="stu", password="Pass@12345")
        self.client.post(reverse("events:register", args=[self.event.pk]))
        self.client.post(reverse("events:register", args=[self.event.pk]))
        self.assertEqual(self.event.registrations.count(), 1)

    def test_capacity_and_deadline_enforced(self):
        other = User.objects.create_user("other", password="Pass@12345")
        EventRegistration.objects.create(event=self.event, student=other)
        self.client.login(username="stu", password="Pass@12345")
        self.client.post(reverse("events:register", args=[self.event.pk]))
        self.assertFalse(self.event.registrations.filter(student=self.stu).exists())
        self.event.capacity = 10
        self.event.registration_deadline = timezone.now() - timedelta(minutes=1)
        self.event.save()
        self.client.post(reverse("events:register", args=[self.event.pk]))
        self.assertFalse(self.event.registrations.filter(student=self.stu).exists())

    def test_faculty_cannot_register_and_student_cannot_publish(self):
        self.client.login(username="stu", password="Pass@12345")
        self.assertEqual(self.client.get(reverse("events:create")).status_code, 403)
        self.client.login(username="org", password="Pass@12345")
        self.client.post(reverse("events:register", args=[self.event.pk]))
        self.assertEqual(self.event.registrations.count(), 0)

    def test_cancel_and_reminder_notifications(self):
        EventRegistration.objects.create(event=self.event, student=self.stu)
        run_due_reminders()
        run_due_reminders()  # idempotent
        self.assertEqual(Notification.objects.filter(recipient=self.stu, title__startswith="Starting soon").count(), 1)
        self.client.login(username="org", password="Pass@12345")
        self.client.post(reverse("events:cancel", args=[self.event.pk]))
        self.event.refresh_from_db()
        self.assertEqual(self.event.status, Event.Status.CANCELLED)
        self.assertTrue(Notification.objects.filter(recipient=self.stu, title__startswith="Event cancelled").exists())
