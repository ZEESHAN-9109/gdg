from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.roles import STUDENT, role_of
from campus.utils import paginate

from . import services
from .forms import EventFilterForm
from .forms import EventForm
from .models import Event, EventRegistration


def can_edit(user, event):
    return user.has_perm("events.manage_all_events") or (event.organizer_id == user.pk and user.has_perm("events.publish_event"))


@login_required
def event_list(request):
    form = EventFilterForm(request.GET or None)
    f = form.cleaned_data if form.is_valid() else {}
    now, today = timezone.now(), timezone.localdate()
    qs = services.with_counts(Event.objects.all()).order_by("start", "pk")
    when = f.get("when") or "upcoming"
    if when == "upcoming":
        qs = qs.filter(end__gt=now)
    elif when == "today":
        qs = qs.filter(start__date=today)
    elif when == "week":
        qs = qs.filter(end__gt=now, start__lte=now + timedelta(days=7))
    elif when == "past":
        qs = qs.filter(end__lte=now).order_by("-start")
    if f.get("q"):
        qs = qs.filter(Q(title__icontains=f["q"]) | Q(description__icontains=f["q"]) | Q(organizer_name__icontains=f["q"]))
    if f.get("category"):
        qs = qs.filter(category=f["category"])
    if f.get("venue"):
        qs = qs.filter(venue=f["venue"])
    if request.GET.get("mine") == "1":
        qs = qs.filter(Q(organizer=request.user) | Q(registrations__student=request.user)).distinct()
    page, qstring = paginate(request, qs, 9)
    my_ids = set(request.user.event_registrations.values_list("event_id", flat=True))
    return render(request, "events/list.html", {
        "form": form, "page": page, "qstring": qstring, "my_ids": my_ids, "when": when,
        "active_category": f.get("category") or "", "categories": Event.Category.choices,
        "recommended": services.recommend_events(request.user) if role_of(request.user) == STUDENT else [],
        "today_count": Event.objects.filter(status="published", start__date=today).count(),
    })


@login_required
def event_detail(request, pk):
    event = get_object_or_404(services.with_counts(Event.objects.all()), pk=pk)
    registration = event.registrations.filter(student=request.user).first()
    return render(request, "events/detail.html", {
        "event": event,
        "registration": registration,
        "can_edit": can_edit(request.user, event),
        "can_register": role_of(request.user) == STUDENT,
        "related": services.with_counts(
            Event.objects.filter(category=event.category, status="published", end__gt=timezone.now()).exclude(pk=event.pk)
        )[:3],
    })


@require_POST
@login_required
def event_register(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if role_of(request.user) != STUDENT:
        messages.error(request, "Only students can register for events.")
    elif event.is_cancelled:
        messages.error(request, "This event was cancelled.")
    elif timezone.now() > event.registration_deadline:
        messages.error(request, "Registration for this event has closed.")
    else:
        try:
            with transaction.atomic():
                if event.registrations.count() >= event.capacity:
                    messages.error(request, "Sorry — this event is full.")
                else:
                    EventRegistration.objects.create(event=event, student=request.user)
                    messages.success(request, f"You're registered for {event.title}! A reminder will arrive before it starts.")
        except IntegrityError:
            messages.info(request, "You are already registered for this event.")
    return redirect(event)


@require_POST
@login_required
def event_unregister(request, pk):
    event = get_object_or_404(Event, pk=pk)
    deleted, _ = EventRegistration.objects.filter(event=event, student=request.user).delete()
    if deleted:
        messages.success(request, "Registration cancelled.")
    else:
        messages.info(request, "You were not registered for this event.")
    return redirect(event)


@permission_required("events.publish_event", raise_exception=True)
def event_create(request):
    initial = {"venue": request.GET.get("venue")} if request.GET.get("venue") else {}
    form = EventForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.organizer = request.user
        event.save()
        n = services.notify_event_created(event)
        messages.success(request, f"Event published — {n} students notified.")
        return redirect(event)
    return render(request, "events/form.html", {"form": form})


@permission_required("events.publish_event", raise_exception=True)
def event_edit(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_edit(request.user, event):
        raise PermissionDenied("Only the organiser or an administrator can edit this event.")
    form = EventForm(request.POST or None, instance=event)
    if request.method == "POST" and form.is_valid():
        event = form.save()
        n = services.notify_event_updated(event) if form.changed_data else 0
        messages.success(request, f"Event updated — {n} registered participant(s) notified.")
        return redirect(event)
    return render(request, "events/form.html", {"form": form, "event": event})


@require_POST
@permission_required("events.publish_event", raise_exception=True)
def event_cancel(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not can_edit(request.user, event):
        raise PermissionDenied
    if event.is_cancelled:
        messages.info(request, "Event is already cancelled.")
    else:
        event.status = Event.Status.CANCELLED
        event.save(update_fields=["status", "updated_at"])
        n = services.notify_event_cancelled(event)
        messages.warning(request, f"Event cancelled — {n} participant(s) notified.")
    return redirect(event)


@permission_required("events.view_event_registrations", raise_exception=True)
def event_registrations(request, pk):
    event = get_object_or_404(services.with_counts(Event.objects.all()), pk=pk)
    if not can_edit(request.user, event):
        raise PermissionDenied("You can only view registrations for your own events.")
    regs = event.registrations.select_related("student__profile")
    page, qstring = paginate(request, regs, 20)
    return render(request, "events/registrations.html", {"event": event, "page": page, "qstring": qstring})
