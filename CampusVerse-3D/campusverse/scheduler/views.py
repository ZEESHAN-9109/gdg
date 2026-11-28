from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_time

from accounts.roles import ADMIN, STUDENT, role_of
from campus.models import Classroom
from notifications.services import notify

from . import services
from .forms import ClassSessionForm, SmartSlotForm, TimetableFilterForm
from .models import ClassSession


def can_manage(user, session):
    if user.has_perm("scheduler.manage_all_classes") or role_of(user) == ADMIN:
        return True
    if session.created_by_id == user.pk:
        return True
    return session.faculty_id == user.pk and user.has_perm("scheduler.manage_assigned_classes")


@login_required
def timetable(request):
    view = request.GET.get("view", "week")
    if view not in ("day", "week"):
        view = "week"
    anchor = parse_date(request.GET.get("date") or "") or timezone.localdate()
    form = TimetableFilterForm(request.GET or None)
    filters = form.cleaned_data if form.is_valid() else {}
    room = filters.get("classroom")

    # Clicking a classroom (map / building page) shows that room's full campus schedule.
    qs = ClassSession.objects.select_related("classroom__building", "faculty") if room else services.sessions_for_user(request.user)
    if room:
        qs = qs.filter(classroom=room)
    if filters.get("subject"):
        qs = qs.filter(Q(subject__icontains=filters["subject"]) | Q(course_code__icontains=filters["subject"]))

    days = [anchor] if view == "day" else services.week_days(anchor)
    if view == "week" and filters.get("day") not in (None, ""):
        days = [d for d in days if d.weekday() == int(filters["day"])]
    sessions = list(qs.filter(date__in=days).prefetch_related("students").order_by("date", "start_time"))
    columns = []
    for d in days:
        day_sessions = [s for s in sessions if s.date == d]
        columns.append({
            "date": d,
            "is_today": d == timezone.localdate(),
            "timeline": services.build_timeline(day_sessions),
            "count": len([s for s in day_sessions if s.status != "cancelled"]),
            "free": services.free_minutes(day_sessions),
        })
    step = timedelta(days=1 if view == "day" else 7)
    params = request.GET.copy()
    for k in ("date", "view"):
        params.pop(k, None)
    return render(request, "scheduler/timetable.html", {
        "view": view, "anchor": anchor, "columns": columns, "form": form, "room": room,
        "prev": anchor - step, "next": anchor + step, "filter_qs": params.urlencode(),
        "next_session": services.next_class(request.user),
        "total": len([s for s in sessions if s.status != "cancelled"]),
        "overlaps": sum(1 for c in columns for i in c["timeline"] if i["type"] == "class" and getattr(i["session"], "has_overlap", False)),
    })


def _render_form(request, form, session=None):
    return render(request, "scheduler/class_form.html", {"form": form, "session": session})


@login_required
def class_create(request):
    initial = {}
    for key in ("date", "start_time", "end_time"):
        if request.GET.get(key):
            initial[key] = request.GET[key]
    if request.GET.get("classroom"):
        initial["classroom"] = request.GET["classroom"]
    form = ClassSessionForm(request.POST or None, user=request.user, initial=initial)
    if request.method == "POST":
        if form.is_valid():
            session = form.save()
            if role_of(request.user) != STUDENT:
                notify(
                    session.students.exclude(pk=request.user.pk),
                    f"New class: {session.subject}",
                    f"{session.date:%a %d %b} {session.start_time:%H:%M}–{session.end_time:%H:%M} in {session.classroom}.",
                    "class", f"/schedule/?view=day&date={session.date:%Y-%m-%d}",
                )
            messages.success(request, f"'{session.subject}' added — no conflicts detected.")
            return redirect(f"/schedule/?view=day&date={session.date:%Y-%m-%d}")
        messages.error(request, "The class could not be saved. Review the conflicts and suggestions.")
    return _render_form(request, form)


@login_required
def class_edit(request, pk):
    session = get_object_or_404(ClassSession, pk=pk)
    if not can_manage(request.user, session):
        raise PermissionDenied("You can only edit classes you created or teach.")
    form = ClassSessionForm(request.POST or None, instance=session, user=request.user)
    if request.method == "POST":
        if form.is_valid():
            changed = form.changed_data
            session = form.save()
            if form.cleaned_data.get("publish_change") and changed:
                if session.status == ClassSession.Status.SCHEDULED and {"date", "start_time", "end_time", "classroom"} & set(changed):
                    session.status = ClassSession.Status.RESCHEDULED
                    session.save(update_fields=["status"])
                note = f" Note: {session.change_note}" if session.change_note else ""
                n = notify(
                    session.students.exclude(pk=request.user.pk),
                    f"Schedule change: {session.subject} ({session.get_status_display()})",
                    f"Now {session.date:%a %d %b} {session.start_time:%H:%M}–{session.end_time:%H:%M} in {session.classroom}.{note}",
                    "class", f"/schedule/?view=day&date={session.date:%Y-%m-%d}",
                )
                messages.success(request, f"Change published to {n} student(s).")
            else:
                messages.success(request, "Class updated.")
            return redirect(f"/schedule/?view=day&date={session.date:%Y-%m-%d}")
        messages.error(request, "The class could not be saved. Review the conflicts and suggestions.")
    return _render_form(request, form, session)


@login_required
def class_delete(request, pk):
    session = get_object_or_404(ClassSession, pk=pk)
    if not can_manage(request.user, session):
        raise PermissionDenied("You can only delete classes you created or teach.")
    if request.method == "POST":
        if role_of(request.user) != STUDENT:
            notify(
                session.students.exclude(pk=request.user.pk),
                f"Class removed: {session.subject}",
                f"The class on {session.date:%a %d %b} at {session.start_time:%H:%M} was removed from the timetable.",
                "class", "/schedule/",
            )
        day = session.date
        session.delete()
        messages.success(request, "Class deleted.")
        return redirect(f"/schedule/?date={day:%Y-%m-%d}")
    return render(request, "scheduler/class_confirm_delete.html", {"session": session})


@login_required
def smart_scheduler(request):
    data = request.GET if "date" in request.GET else None
    form = SmartSlotForm(data, initial={"date": timezone.localdate(), "duration": 60})
    result = None
    me = request.user
    students = [me] if role_of(me) == STUDENT else []
    faculty = me if role_of(me) != STUDENT and role_of(me) != ADMIN else None
    if form.is_valid():
        d = form.cleaned_data
        room, duration, pref = d["classroom"], d["duration"], d["preferred_start"]
        result = {"suggestions": services.suggest_slots(d["date"], duration, room, students, faculty, preferred_start=pref, limit=8)}
        if pref:
            end = services.to_time(services.to_min(pref) + duration)
            result["proposed"] = {"start": pref, "end": end}
            result["conflicts"] = services.find_conflicts(d["date"], pref, end, room, students, faculty)
            result["rooms"] = services.free_classrooms(d["date"], pref, end, min_capacity=d.get("min_capacity") or 0)
        result["room"] = room
    # Free-period forecast for the next 6 academic days
    forecast, day = [], timezone.localdate()
    my_sessions = services.sessions_for_user(me)
    while len(forecast) < 6:
        if day.weekday() != 6:
            day_sessions = list(my_sessions.filter(date=day))
            minutes = services.free_minutes(day_sessions)
            forecast.append({"date": day, "free": minutes, "pct": round(minutes * 100 / 600), "classes": len(day_sessions)})
        day += timedelta(days=1)
    return render(request, "scheduler/smart.html", {"form": form, "result": result, "forecast": forecast})
