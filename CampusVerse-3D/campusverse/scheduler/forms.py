from datetime import time

from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from accounts.roles import ADMIN, FACULTY, STUDENT, role_of
from campus.models import Classroom
from campus.utils import BootstrapFormMixin

from . import services
from .models import ClassSession

User = get_user_model()

DURATION_CHOICES = [(30, "30 min"), (45, "45 min"), (60, "1 hour"), (90, "1.5 hours"), (120, "2 hours"), (180, "3 hours")]


class ClassSessionForm(BootstrapFormMixin, forms.ModelForm):
    publish_change = forms.BooleanField(
        required=False, initial=True, label="Publish this change to enrolled students (sends notifications)"
    )

    class Meta:
        model = ClassSession
        fields = [
            "subject", "course_code", "faculty", "faculty_name", "classroom", "date",
            "start_time", "end_time", "students", "status", "change_note",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time", "step": 300}, format="%H:%M"),
            "end_time": forms.TimeInput(attrs={"type": "time", "step": 300}, format="%H:%M"),
            "students": forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        self.role = role_of(user)
        self.suggestions, self.free_rooms, self.conflicts = [], [], []
        super().__init__(*args, **kwargs)
        self.fields["classroom"].queryset = Classroom.objects.select_related("building")
        self.fields["faculty"].queryset = User.objects.filter(profile__role=FACULTY, is_active=True).order_by("first_name")
        self.fields["faculty"].label_from_instance = lambda u: u.get_full_name() or u.username
        self.fields["students"].queryset = User.objects.filter(profile__role=STUDENT, is_active=True).order_by("first_name")
        self.fields["students"].label_from_instance = lambda u: u.get_full_name() or u.username
        self.fields["students"].required = False
        if self.role == STUDENT:
            # A student manages a personal entry: they are always the (only) enrolled student.
            for name in ("students", "status", "publish_change"):
                self.fields.pop(name)
        elif self.role == FACULTY:
            self.fields["faculty"].initial = user.pk
            self.fields["faculty"].disabled = True
        if not self.instance.pk:
            self.fields.pop("status", None)
            self.fields.pop("change_note", None)
            self.fields.pop("publish_change", None)
        if "publish_change" in self.fields and not user.has_perm("scheduler.publish_schedule_change"):
            self.fields.pop("publish_change")

    def involved_students(self):
        if self.role == STUDENT:
            existing = set(self.instance.students.all()) if self.instance.pk else set()
            return existing | {self.user}
        return set(self.cleaned_data.get("students") or [])

    def clean(self):
        data = super().clean()
        day, start, end, room = data.get("date"), data.get("start_time"), data.get("end_time"), data.get("classroom")
        if self.role == FACULTY:
            data["faculty"] = self.user
        if not (day and start and end and room):
            return data
        if end <= start:
            self.add_error("end_time", "End time must be after the start time.")
            return data
        if start < time(7, 0) or end > time(21, 0):
            raise forms.ValidationError("Classes must run between 07:00 and 21:00.")
        if not self.instance.pk and day < timezone.localdate():
            self.add_error("date", "You cannot schedule a class in the past.")
            return data
        if data.get("status") == ClassSession.Status.CANCELLED:
            return data  # cancelling never conflicts
        students = self.involved_students()
        faculty = data.get("faculty")
        self.conflicts = services.find_conflicts(day, start, end, room, students, faculty, self.instance.pk)
        if self.conflicts:
            duration = services.to_min(end) - services.to_min(start)
            self.suggestions = services.suggest_slots(
                day, duration, room, students, faculty, self.instance.pk, preferred_start=start
            )
            self.free_rooms = services.free_classrooms(day, start, end, self.instance.pk)
            raise forms.ValidationError(
                [c["label"] for c in self.conflicts]
                + ["Overlapping classes are not allowed — pick a suggested slot or a free room below."]
            )
        return data

    def save(self, commit=True):
        obj = super().save(commit=False)
        if not obj.pk:
            obj.created_by = self.user
        if self.role == FACULTY:
            obj.faculty = self.user
        if commit:
            obj.save()
            if self.role == STUDENT:
                obj.students.add(self.user)
            else:
                self.save_m2m()
        return obj


class SmartSlotForm(BootstrapFormMixin, forms.Form):
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    duration = forms.TypedChoiceField(choices=DURATION_CHOICES, coerce=int, initial=60)
    preferred_start = forms.TimeField(required=False, widget=forms.TimeInput(attrs={"type": "time"}))
    classroom = forms.ModelChoiceField(
        queryset=Classroom.objects.select_related("building"), required=False, empty_label="Any classroom"
    )
    min_capacity = forms.IntegerField(required=False, min_value=0, max_value=2000, label="Minimum seats")

    def clean_date(self):
        d = self.cleaned_data["date"]
        if d < timezone.localdate():
            raise forms.ValidationError("Pick today or a future date.")
        return d


class TimetableFilterForm(BootstrapFormMixin, forms.Form):
    testid_prefix = "filter"
    DAY_CHOICES = [("", "All days"), ("0", "Monday"), ("1", "Tuesday"), ("2", "Wednesday"),
                   ("3", "Thursday"), ("4", "Friday"), ("5", "Saturday")]
    subject = forms.CharField(required=False, widget=forms.TextInput(attrs={"placeholder": "Subject or code"}))
    classroom = forms.ModelChoiceField(
        queryset=Classroom.objects.select_related("building"), required=False, empty_label="All classrooms"
    )
    day = forms.ChoiceField(choices=DAY_CHOICES, required=False)
