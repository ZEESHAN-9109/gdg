"""Unified 3D campus dashboards (student / faculty / administrator)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.models import Profile
from accounts.roles import ADMIN, FACULTY, STUDENT, role_of, role_required
from events.models import Event, EventRegistration
from events.services import recommend_events, upcoming_events, with_counts
from lostfound.models import Claim, ItemReport
from lostfound.services import find_matches
from notifications.models import Notification
from scheduler.models import ClassSession
from scheduler.services import build_timeline, free_minutes, next_class, sessions_for_user

from .services import building_stats

User = get_user_model()


@login_required
def dashboard_router(request):
    return redirect({ADMIN: "dashboard_admin", FACULTY: "dashboard_faculty"}.get(role_of(request.user), "dashboard_student"))


def _common(request):
    user, today, now = request.user, timezone.localdate(), timezone.now()
    today_sessions = list(sessions_for_user(user).filter(date=today).order_by("start_time"))
    if role_of(user) == ADMIN:
        today_sessions = today_sessions[:8]
    return {
        "buildings": building_stats(),
        "today": today,
        "timeline": build_timeline(today_sessions),
        "free_today": free_minutes(today_sessions),
        "next_session": next_class(user),
        "upcoming": upcoming_events()[:4],
        "recent_notifications": Notification.objects.filter(recipient=user)[:5],
        "recent_items": ItemReport.objects.filter(is_hidden=False).select_related("building")[:4],
        "summary": {
            "classes_today": ClassSession.objects.filter(date=today).exclude(status="cancelled").count(),
            "events_week": Event.objects.filter(status="published", start__gte=now, start__lte=now + timedelta(days=7)).count(),
            "events_today": Event.objects.filter(status="published", start__date=today).count(),
            "open_lost": ItemReport.objects.filter(kind="lost", status="open", is_hidden=False).count(),
            "open_found": ItemReport.objects.filter(kind="found", status="open", is_hidden=False).count(),
            "reunited": ItemReport.objects.filter(status__in=["claimed", "returned"]).count(),
            "registrations": EventRegistration.objects.filter(event__end__gt=now).count(),
        },
    }


@role_required(STUDENT)
def student_dashboard(request):
    ctx = _common(request)
    user = request.user
    matches = []
    for report in ItemReport.objects.filter(reporter=user, status="open", is_hidden=False)[:5]:
        for m in find_matches(report, min_score=40, limit=2):
            matches.append({"mine": report, **m})
    ctx.update({
        "recommended": recommend_events(user),
        "my_events": with_counts(Event.objects.filter(registrations__student=user, end__gt=timezone.now()))[:4],
        "matches": sorted(matches, key=lambda m: -m["score"])[:4],
    })
    return render(request, "dashboard/student.html", ctx)


@role_required(FACULTY)
def faculty_dashboard(request):
    ctx = _common(request)
    user = request.user
    ctx.update({
        "my_events": with_counts(Event.objects.filter(organizer=user)).order_by("-start")[:6],
        "teaching_week": ClassSession.objects.filter(
            faculty=user, date__gte=ctx["today"], date__lt=ctx["today"] + timedelta(days=7)
        ).exclude(status="cancelled").count(),
        "students_reached": User.objects.filter(enrolled_sessions__faculty=user).distinct().count(),
    })
    return render(request, "dashboard/faculty.html", ctx)


@role_required(ADMIN)
def admin_dashboard(request):
    ctx = _common(request)
    ctx.update({
        "role_counts": dict(Profile.objects.values_list("role").annotate(n=Count("id")).values_list("role", "n")),
        "pending_claims": Claim.objects.filter(status="pending").count(),
        "hidden_reports": ItemReport.objects.filter(is_hidden=True).count(),
        "moderation_queue": ItemReport.objects.filter(is_hidden=False).select_related("reporter", "building")[:6],
        "cancelled_events": Event.objects.filter(status="cancelled").count(),
        "top_events": with_counts(Event.objects.filter(status="published", end__gt=timezone.now())).order_by("-num_registered")[:5],
        "room_count": sum(b.room_count for b in ctx["buildings"]),
        "conflict_free": not ClassSession.objects.filter(
            Q(date__gte=ctx["today"]) & ~Q(status="cancelled")
        ).values("classroom", "date", "start_time").annotate(n=Count("id")).filter(n__gt=1).exists(),
    })
    return render(request, "dashboard/admin.html", ctx)
