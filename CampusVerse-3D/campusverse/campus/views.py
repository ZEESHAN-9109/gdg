from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from events.models import Event
from events.services import with_counts
from lostfound.models import ItemReport
from scheduler.models import ClassSession

from .forms import BuildingForm, ClassroomForm
from .models import Building, Classroom
from .services import building_stats


def landing(request):
    buildings = building_stats()
    stats = {
        "buildings": len(buildings),
        "classes": ClassSession.objects.filter(date=timezone.localdate()).exclude(status="cancelled").count(),
        "events": Event.objects.filter(status="published", end__gt=timezone.now()).count(),
        "reunited": ItemReport.objects.filter(status__in=["claimed", "returned"]).count(),
    }
    return render(request, "campus/landing.html", {"buildings": buildings, "stats": stats})


@login_required
def campus_map(request):
    highlight = request.GET.get("highlight")
    buildings = building_stats(highlight)
    focus = next((b for b in buildings if b.is_highlighted), None)
    return render(request, "campus/map.html", {
        "buildings": buildings,
        "focus": focus,
        "heat_sorted": sorted(buildings, key=lambda b: -b.activity),
    })


@login_required
def building_detail(request, slug):
    building = get_object_or_404(Building, slug=slug)
    day = parse_date(request.GET.get("date") or "") or timezone.localdate()
    rooms = list(building.classrooms.all())
    sessions = (
        ClassSession.objects.filter(classroom__building=building, date=day)
        .select_related("classroom", "faculty")
        .order_by("start_time")
    )
    by_room = {r.pk: [] for r in rooms}
    for s in sessions:
        by_room.setdefault(s.classroom_id, []).append(s)
    for r in rooms:
        r.day_sessions = by_room.get(r.pk, [])
    events = with_counts(building.events.filter(status="published", end__gt=timezone.now()))[:6]
    items = (
        ItemReport.objects.filter(Q(building=building) | Q(collection_point=building), is_hidden=False)
        .exclude(status="returned")
        .select_related("building")[:6]
    )
    stats = next((b for b in building_stats(slug) if b.pk == building.pk), building)
    return render(request, "campus/building_detail.html", {
        "building": building, "stats": stats, "rooms": rooms, "day": day,
        "prev_day": day - timedelta(days=1), "next_day": day + timedelta(days=1),
        "events": events, "items": items, "buildings": building_stats(slug),
    })


@permission_required("campus.manage_campus", raise_exception=True)
def manage_campus(request):
    return render(request, "campus/manage.html", {
        "buildings": building_stats(),
        "classrooms": Classroom.objects.select_related("building"),
    })


def _form_page(request, form, title, back):
    return render(request, "campus/form.html", {"form": form, "title": title, "back": back})


@permission_required("campus.manage_campus", raise_exception=True)
def building_form(request, slug=None):
    obj = get_object_or_404(Building, slug=slug) if slug else None
    form = BuildingForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        b = form.save()
        messages.success(request, f"Building '{b.name}' saved and placed on the 3D map.")
        return redirect("campus:manage")
    return _form_page(request, form, f"Edit {obj.name}" if obj else "Add building", "campus:manage")


@permission_required("campus.manage_campus", raise_exception=True)
def classroom_form(request, pk=None):
    obj = get_object_or_404(Classroom, pk=pk) if pk else None
    form = ClassroomForm(request.POST or None, instance=obj, initial={"building": request.GET.get("building")})
    if request.method == "POST" and form.is_valid():
        c = form.save()
        messages.success(request, f"Classroom {c} saved.")
        return redirect("campus:manage")
    return _form_page(request, form, f"Edit room {obj}" if obj else "Add classroom", "campus:manage")


@require_POST
@permission_required("campus.manage_campus", raise_exception=True)
def campus_delete(request, kind, pk):
    model = Building if kind == "building" else Classroom
    obj = get_object_or_404(model, pk=pk)
    try:
        obj.delete()
        messages.success(request, f"Deleted {obj}.")
    except ProtectedError:
        messages.error(request, f"{obj} is still referenced by classes, events or reports — reassign those first.")
    return redirect("campus:manage")


def error_404(request, exception=None):
    return render(request, "404.html", status=404)
