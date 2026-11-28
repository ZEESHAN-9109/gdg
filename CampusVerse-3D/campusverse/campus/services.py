"""Campus map statistics and the CSS heatmap levels."""
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from .models import Building


def building_stats(highlight=None):
    """All buildings annotated with live activity numbers + a heat level for the 3D map."""
    today = timezone.localdate()
    now = timezone.now()
    week = now + timedelta(days=7)
    buildings = list(
        Building.objects.annotate(
            classes_today=Count(
                "classrooms__sessions",
                filter=Q(classrooms__sessions__date=today) & ~Q(classrooms__sessions__status="cancelled"),
                distinct=True,
            ),
            events_week=Count(
                "events",
                filter=Q(events__status="published", events__end__gt=now, events__start__lte=week),
                distinct=True,
            ),
            open_items=Count(
                "item_reports",
                filter=Q(item_reports__status="open", item_reports__is_hidden=False),
                distinct=True,
            ),
            room_count=Count("classrooms", distinct=True),
        )
    )
    for b in buildings:
        b.activity = b.classes_today * 2 + b.events_week * 3 + b.open_items
    peak = max([b.activity for b in buildings] or [0]) or 1
    for b in buildings:
        ratio = b.activity / peak
        b.heat_pct = round(ratio * 100)
        b.heat = "idle" if b.activity == 0 else "high" if ratio >= 0.66 else "medium" if ratio >= 0.33 else "low"
        b.is_highlighted = bool(highlight) and b.slug == highlight
    return buildings
