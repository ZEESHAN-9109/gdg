"""'Approaching start time' reminders for events and classes (idempotent via dedupe keys)."""
from datetime import timedelta

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from .services import notify


def run_due_reminders(now=None):
    from events.models import Event
    from scheduler.models import ClassSession

    now = now or timezone.now()
    created = 0

    horizon = now + timedelta(hours=settings.EVENT_REMINDER_HOURS)
    events = Event.objects.filter(status=Event.Status.PUBLISHED, start__gt=now, start__lte=horizon).select_related("venue")
    for ev in events:
        users = [r.student for r in ev.registrations.select_related("student")]
        local = timezone.localtime(ev.start)
        created += notify(
            users,
            f"Starting soon: {ev.title}",
            f"{ev.title} starts {local:%a %d %b at %H:%M} in {ev.venue.name}. See you there!",
            "event",
            ev.get_absolute_url(),
            dedupe=f"event-rem-{ev.pk}-{int(ev.start.timestamp())}",
        )

    local_now = timezone.localtime(now)
    until = local_now + timedelta(minutes=settings.CLASS_REMINDER_MINUTES)
    if until.date() == local_now.date():
        sessions = (
            ClassSession.objects.filter(date=local_now.date(), start_time__gt=local_now.time(), start_time__lte=until.time())
            .exclude(status=ClassSession.Status.CANCELLED)
            .select_related("classroom__building")
            .prefetch_related("students")
        )
        for s in sessions:
            created += notify(
                list(s.students.all()),
                f"Next class: {s.subject}",
                f"Starts at {s.start_time:%H:%M} in {s.classroom.name}, {s.classroom.building.name}.",
                "class",
                f"{reverse('scheduler:timetable')}?view=day&date={s.date:%Y-%m-%d}",
                dedupe=f"class-rem-{s.pk}-{s.date:%Y%m%d}-{s.start_time:%H%M}",
            )
    return created
