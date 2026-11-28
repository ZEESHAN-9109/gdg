"""Event queries, notifications and interest-based recommendations."""
from collections import Counter

from django.contrib.auth import get_user_model
from django.db.models import Count
from django.utils import timezone

from notifications.services import notify

from .models import Event

User = get_user_model()


def with_counts(qs):
    return qs.annotate(num_registered=Count("registrations", distinct=True)).select_related("venue", "organizer")


def upcoming_events():
    return with_counts(Event.objects.filter(status=Event.Status.PUBLISHED, end__gt=timezone.now())).order_by("start")


def _when(event):
    return timezone.localtime(event.start).strftime("%a %d %b, %H:%M")


def registered_users(event):
    return User.objects.filter(event_registrations__event=event)


def notify_event_created(event):
    students = User.objects.filter(profile__role="student", is_active=True)
    return notify(
        students,
        f"New {event.get_category_display()}: {event.title}",
        f"{_when(event)} at {event.venue.name}. Registration closes "
        f"{timezone.localtime(event.registration_deadline):%d %b %H:%M}.",
        "event",
        event.get_absolute_url(),
    )


def notify_event_updated(event):
    return notify(
        registered_users(event),
        f"Event updated: {event.title}",
        f"Details changed — now {_when(event)} at {event.venue.name}.",
        "event",
        event.get_absolute_url(),
    )


def notify_event_cancelled(event):
    return notify(
        registered_users(event),
        f"Event cancelled: {event.title}",
        f"{event.title} scheduled for {_when(event)} has been cancelled by the organiser.",
        "event",
        event.get_absolute_url(),
    )


def recommend_events(user, limit=3):
    """Score open events by interests, registration history, timing and popularity."""
    now = timezone.now()
    profile = getattr(user, "profile", None)
    interests = set(profile.interest_list) if profile else set()
    history = Counter(user.event_registrations.values_list("event__category", flat=True))
    labels = dict(Event.Category.choices)
    candidates = (
        upcoming_events()
        .filter(registration_deadline__gte=now)
        .exclude(registrations__student=user)
        .exclude(organizer=user)[:80]
    )
    scored = []
    for e in candidates:
        if e.seats_left <= 0:
            continue
        score, reasons = 0, []
        if e.category in interests:
            score += 50
            reasons.append("Matches your interests")
        if history[e.category]:
            score += min(30, 10 * history[e.category])
            reasons.append(f"You joined {history[e.category]} {labels[e.category].lower()} event(s)")
        if (e.start - now).days <= 7:
            score += 10
            reasons.append("Happening this week")
        score += min(10, round(e.fill_percent / 10))
        if score:
            e.rec_score = min(score, 100)
            e.rec_reasons = reasons or ["Trending on campus"]
            scored.append(e)
    scored.sort(key=lambda e: (-e.rec_score, e.start))
    return scored[:limit]
