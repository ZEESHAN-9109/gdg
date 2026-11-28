from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from campus.models import Building, Classroom

from . import services
from .forms import ClassSessionForm
from .models import ClassSession

User = get_user_model()


class SchedulingConflictTests(TestCase):
    def setUp(self):
        self.b = Building.objects.create(name="Block A", slug="block-a", code="BA", kind="academic")
        self.room = Classroom.objects.create(building=self.b, name="101")
        self.room2 = Classroom.objects.create(building=self.b, name="102")
        self.fac = User.objects.create_user("prof", password="Pass@12345")
        self.fac.profile.role = "faculty"
        self.fac.profile.save()
        self.stu = User.objects.create_user("stu", password="Pass@12345")
        self.day = timezone.localdate() + timedelta(days=1)
        if self.day.weekday() == 6:
            self.day += timedelta(days=1)
        self.base = ClassSession.objects.create(
            subject="Maths", classroom=self.room, date=self.day, start_time=time(9), end_time=time(10),
            faculty=self.fac, created_by=self.fac,
        )
        self.base.students.add(self.stu)

    def test_overlap_helper_is_half_open(self):
        self.assertTrue(services.overlaps(540, 600, 570, 630))
        self.assertFalse(services.overlaps(540, 600, 600, 660))  # back-to-back is fine

    def test_classroom_conflict_detected(self):
        c = services.find_conflicts(self.day, time(9, 30), time(10, 30), classroom=self.room)
        self.assertEqual([x["type"] for x in c], ["classroom"])

    def test_student_conflict_detected_in_other_room(self):
        c = services.find_conflicts(self.day, time(9, 15), time(9, 45), classroom=self.room2, students=[self.stu])
        self.assertEqual([x["type"] for x in c], ["student"])

    def test_back_to_back_has_no_conflict(self):
        self.assertEqual(services.find_conflicts(self.day, time(10), time(11), self.room, [self.stu], self.fac), [])

    def test_cancelled_sessions_free_the_slot(self):
        self.base.status = ClassSession.Status.CANCELLED
        self.base.save()
        self.assertEqual(services.find_conflicts(self.day, time(9), time(10), self.room), [])

    def test_suggestions_avoid_busy_time(self):
        slots = services.suggest_slots(self.day, 60, self.room, [self.stu], preferred_start=time(9))
        self.assertTrue(slots)
        for s in slots:
            if s["date"] == self.day:
                self.assertFalse(services.overlaps(services.to_min(s["start"]), services.to_min(s["end"]), 540, 600))

    def test_student_form_rejects_overlap_and_offers_alternatives(self):
        form = ClassSessionForm(
            data={"subject": "Physics", "classroom": self.room2.pk, "date": self.day.isoformat(),
                  "start_time": "09:30", "end_time": "10:30"},
            user=self.stu,
        )
        self.assertFalse(form.is_valid())
        self.assertTrue(form.suggestions)
        self.assertTrue(any("already attend" in e for e in form.non_field_errors()))

    def test_student_form_saves_free_slot_and_enrolls_creator(self):
        form = ClassSessionForm(
            data={"subject": "Physics", "classroom": self.room2.pk, "date": self.day.isoformat(),
                  "start_time": "11:00", "end_time": "12:00"},
            user=self.stu,
        )
        self.assertTrue(form.is_valid(), form.errors)
        s = form.save()
        self.assertIn(self.stu, s.students.all())

    def test_timetable_and_free_periods(self):
        self.client.login(username="stu", password="Pass@12345")
        r = self.client.get(reverse("scheduler:timetable"), {"view": "day", "date": self.day.isoformat()})
        self.assertContains(r, "Maths")
        self.assertContains(r, "Free period")
