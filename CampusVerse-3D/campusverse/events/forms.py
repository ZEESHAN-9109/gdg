from datetime import timedelta

from django import forms
from django.utils import timezone

from campus.models import Building
from campus.utils import BootstrapFormMixin

from .models import Event

DT_WIDGET = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")


class EventForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            "title", "category", "description", "venue", "venue_detail", "organizer_name",
            "start", "end", "registration_deadline", "capacity",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "start": DT_WIDGET,
            "end": DT_WIDGET,
            "registration_deadline": DT_WIDGET,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ("start", "end", "registration_deadline"):
            self.fields[f].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"]
        self.fields["venue"].queryset = Building.objects.all()

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 4:
            raise forms.ValidationError("Give the event a descriptive title (4+ characters).")
        return title

    def clean(self):
        data = super().clean()
        start, end, deadline = data.get("start"), data.get("end"), data.get("registration_deadline")
        if start and not self.instance.pk and start < timezone.now():
            self.add_error("start", "New events must start in the future.")
        if start and end:
            if end <= start:
                self.add_error("end", "The event must end after it starts.")
            elif end - start > timedelta(days=7):
                self.add_error("end", "Events can last at most 7 days.")
        if start and deadline and deadline > start:
            self.add_error("registration_deadline", "Registration must close before the event starts.")
        capacity = data.get("capacity")
        if self.instance.pk and capacity and capacity < self.instance.registrations.count():
            self.add_error("capacity", "Capacity cannot be lower than the current number of registrations.")
        return data


class EventFilterForm(BootstrapFormMixin, forms.Form):
    testid_prefix = "filter"
    WHEN = [("upcoming", "Upcoming"), ("today", "Today"), ("week", "Next 7 days"), ("past", "Past"), ("all", "All")]
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={"placeholder": "Search events…"}))
    category = forms.ChoiceField(choices=[("", "All categories")] + list(Event.Category.choices), required=False)
    venue = forms.ModelChoiceField(
        queryset=Building.objects.all(), required=False, empty_label="All venues", to_field_name="slug"
    )
    when = forms.ChoiceField(choices=WHEN, required=False)
