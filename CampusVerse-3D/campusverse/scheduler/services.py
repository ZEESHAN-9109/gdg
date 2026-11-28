"""
Smart scheduling algorithm.

* find_conflicts  — overlap detection for a proposed slot against the classroom, the
                    faculty member and every enrolled student.
* suggest_slots   — scans the day (and following days) for windows where *everyone*
                    involved and the classroom are free, returning ranked alternatives.
* free_classrooms — rooms that are free for the exact proposed time.
* build_timeline  — merges a day's classes with highlighted free periods.
"""
import math
from datetime import date as date_cls, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from accounts.roles import ADMIN, FACULTY, role_of
from campus.models import Classroom

from .models import DAY_END, DAY_START, ClassSession

MIN_FREE_MINUTES = 30


def to_min(t: time) -> int:
    return t.hour * 60 + t.minute


def to_time(m: int) -> time:
    m = max(0, min(m, 23 * 60 + 59))
    return time(m // 60, m % 60)


def overlaps(s1, e1, s2, e2) -> bool:
    """Half-open interval overlap: [s1, e1) ∩ [s2, e2) ≠ ∅ (back-to-back classes are fine)."""
    return s1 < e2 and s2 < e1


def active_sessions():
    return ClassSession.objects.exclude(status=ClassSession.Status.CANCELLED)


def _ids(people):
    return {getattr(p, "pk", p) for p in people if p is not None}


def find_conflicts(day, start, end, classroom=None, students=(), faculty=None, exclude_id=None):
    """Return a list of human-readable conflicts for the proposed slot."""
    student_ids = _ids(students)
    qs = (
        active_sessions()
        .filter(date=day, start_time__lt=end, end_time__gt=start)
        .select_related("classroom__building", "faculty")
        .prefetch_related("students")
    )
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    conflicts = []
    User = get_user_model()
    for s in qs:
        span = f"{s.start_time:%H:%M}–{s.end_time:%H:%M}"
        if classroom is not None and s.classroom_id == classroom.pk:
            conflicts.append({"type": "classroom", "session": s, "label": f"Room {s.classroom} is booked for {s.subject} ({span})."})
        if faculty is not None and s.faculty_id == getattr(faculty, "pk", faculty):
            conflicts.append({"type": "faculty", "session": s, "label": f"{s.faculty_display} already teaches {s.subject} ({span})."})
        clash = student_ids & {u.pk for u in s.students.all()}
        if clash:
            names = ", ".join(
                (u.get_full_name() or u.username) for u in User.objects.filter(pk__in=list(clash)[:3])
            )
            more = f" +{len(clash) - 3} more" if len(clash) > 3 else ""
            conflicts.append({"type": "student", "session": s, "label": f"{names}{more} already attend{'s' if len(clash) == 1 else ''} {s.subject} ({span})."})
    return conflicts


def merge_intervals(intervals):
    merged = []
    for s, e in sorted(intervals):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [tuple(x) for x in merged]


def busy_intervals(day, classroom=None, students=(), faculty=None, exclude_id=None):
    q = Q()
    if classroom is not None:
        q |= Q(classroom=classroom)
    if faculty is not None:
        q |= Q(faculty=faculty)
    student_ids = _ids(students)
    if student_ids:
        q |= Q(students__in=student_ids)
    if not q:
        return []
    qs = active_sessions().filter(q, date=day).distinct()
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return merge_intervals((to_min(s.start_time), to_min(s.end_time)) for s in qs)


def free_windows(busy, day_start=DAY_START, day_end=DAY_END, min_len=MIN_FREE_MINUTES):
    """Gaps between merged busy intervals inside the academic day."""
    cursor, end = to_min(day_start), to_min(day_end)
    windows = []
    for s, e in busy:
        if s > cursor and s - cursor >= min_len:
            windows.append((cursor, min(s, end)))
        cursor = max(cursor, e)
        if cursor >= end:
            break
    if end - cursor >= min_len:
        windows.append((cursor, end))
    return [(s, e) for s, e in windows if e - s >= min_len]


def suggest_slots(day, duration, classroom=None, students=(), faculty=None, exclude_id=None,
                  preferred_start=None, days=5, limit=6, step=30, per_window=2):
    """Ranked list of free {date, start, end} slots where everybody involved is available."""
    now = timezone.localtime()
    suggestions = []
    for offset in range(days + 2):
        d = day + timedelta(days=offset)
        if d.weekday() == 6 or d < now.date():  # no Sunday classes, no past days
            continue
        busy = busy_intervals(d, classroom, students, faculty, exclude_id)
        for ws, we in free_windows(busy, min_len=duration):
            m = int(math.ceil(ws / step) * step)
            taken = 0
            while m + duration <= we and taken < per_window:
                if d == now.date() and m < to_min(now.time()):
                    m += step
                    continue
                suggestions.append({"date": d, "start": to_time(m), "end": to_time(m + duration), "offset": offset})
                taken += 1
                m += step
        if len({s["date"] for s in suggestions}) >= days:
            break
    if preferred_start:
        pref = to_min(preferred_start)
        suggestions.sort(key=lambda s: (s["offset"], abs(to_min(s["start"]) - pref)))
    return suggestions[:limit]


def free_classrooms(day, start, end, exclude_id=None, min_capacity=0, limit=6):
    busy = active_sessions().filter(date=day, start_time__lt=end, end_time__gt=start)
    if exclude_id:
        busy = busy.exclude(pk=exclude_id)
    return list(
        Classroom.objects.exclude(pk__in=busy.values_list("classroom_id", flat=True))
        .filter(capacity__gte=min_capacity)
        .select_related("building")[:limit]
    )


def sessions_for_user(user):
    """Personal timetable: enrolled (students), teaching/created (faculty), everything (admins)."""
    role = role_of(user)
    qs = ClassSession.objects.select_related("classroom__building", "faculty")
    if role == ADMIN:
        return qs
    if role == FACULTY:
        return qs.filter(Q(faculty=user) | Q(created_by=user)).distinct()
    return qs.filter(students=user)


def build_timeline(sessions, day_start=DAY_START, day_end=DAY_END):
    """Day timeline mixing classes with free periods; flags overlapping classes."""
    items, cursor, last_end = [], to_min(day_start), None
    active = [s for s in sessions if s.status != ClassSession.Status.CANCELLED]
    for s in sorted(sessions, key=lambda x: x.start_time):
        s_start, s_end = to_min(s.start_time), to_min(s.end_time)
        if s.status != ClassSession.Status.CANCELLED:
            if s_start - cursor >= MIN_FREE_MINUTES and s_start > to_min(day_start):
                items.append({"type": "free", "start": to_time(cursor), "end": s.start_time, "minutes": s_start - cursor})
            s.has_overlap = any(
                o.pk != s.pk and overlaps(s_start, s_end, to_min(o.start_time), to_min(o.end_time)) for o in active
            )
            cursor = max(cursor, s_end)
        items.append({"type": "class", "session": s})
        last_end = cursor
    end = to_min(day_end)
    cursor = last_end if last_end is not None else cursor
    if end - cursor >= MIN_FREE_MINUTES:
        items.append({"type": "free", "start": to_time(cursor), "end": day_end, "minutes": end - cursor})
    return items


def free_minutes(sessions, day_start=DAY_START, day_end=DAY_END):
    busy = merge_intervals(
        (to_min(s.start_time), to_min(s.end_time)) for s in sessions if s.status != ClassSession.Status.CANCELLED
    )
    return sum(e - s for s, e in free_windows(busy, day_start, day_end))


def next_class(user):
    now = timezone.localtime()
    return (
        sessions_for_user(user)
        .exclude(status=ClassSession.Status.CANCELLED)
        .filter(Q(date__gt=now.date()) | Q(date=now.date(), end_time__gt=now.time()))
        .order_by("date", "start_time")
        .first()
    )


def week_days(anchor: date_cls):
    monday = anchor - timedelta(days=anchor.weekday())
    return [monday + timedelta(days=i) for i in range(6)]  # Mon–Sat


def combine(day, t):
    return timezone.make_aware(datetime.combine(day, t))
