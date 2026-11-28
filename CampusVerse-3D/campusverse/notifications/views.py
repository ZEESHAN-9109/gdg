from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from campus.utils import paginate

from .models import Notification


@login_required
def center(request):
    qs = Notification.objects.filter(recipient=request.user)
    kind = request.GET.get("kind", "")
    state = request.GET.get("state", "")
    if kind in Notification.Kind.values:
        qs = qs.filter(kind=kind)
    if state == "unread":
        qs = qs.filter(is_read=False)
    page, qstring = paginate(request, qs, 15)
    mine = Notification.objects.filter(recipient=request.user)
    return render(request, "notifications/center.html", {
        "page": page, "qstring": qstring, "kind": kind, "state": state, "kinds": Notification.Kind.choices,
        "kind_counts": {k: mine.filter(kind=k, is_read=False).count() for k in Notification.Kind.values},
    })


@login_required
def open_notification(request, pk):
    n = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not n.is_read:
        n.is_read = True
        n.save(update_fields=["is_read"])
    if n.link and url_has_allowed_host_and_scheme(n.link, allowed_hosts={request.get_host()}):
        return redirect(n.link)
    return redirect("notifications:center")


@require_POST
@login_required
def mark_read(request, pk):
    Notification.objects.filter(pk=pk, recipient=request.user).update(is_read=True)
    return redirect(request.POST.get("next") or "notifications:center")


@require_POST
@login_required
def mark_all_read(request):
    n = Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    messages.success(request, f"{n} notification(s) marked as read.")
    return redirect("notifications:center")


@require_POST
@login_required
def delete_notification(request, pk):
    Notification.objects.filter(pk=pk, recipient=request.user).delete()
    messages.info(request, "Notification removed.")
    return redirect("notifications:center")
