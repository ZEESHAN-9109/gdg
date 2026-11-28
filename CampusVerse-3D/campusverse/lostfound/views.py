from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.roles import is_admin
from campus.utils import paginate
from notifications.services import notify

from . import services
from .forms import ClaimForm, ItemFilterForm, ItemReportForm
from .models import Claim, ItemReport


@login_required
def item_list(request):
    form = ItemFilterForm(request.GET or None)
    f = form.cleaned_data if form.is_valid() else {}
    kind = request.GET.get("kind", "")
    status = request.GET.get("status", "active")
    qs = ItemReport.objects.select_related("building", "collection_point")
    if not is_admin(request.user):
        qs = qs.filter(is_hidden=False)
    if kind in ItemReport.Kind.values:
        qs = qs.filter(kind=kind)
    if status == "active":
        qs = qs.exclude(status=ItemReport.Status.RETURNED)
    elif status in ItemReport.Status.values:
        qs = qs.filter(status=status)
    if request.GET.get("mine") == "1":
        qs = qs.filter(reporter=request.user)
    qs = services.search_reports(qs, f)
    page, qstring = paginate(request, qs, 9)
    base = ItemReport.objects.filter(is_hidden=False)
    return render(request, "lostfound/list.html", {
        "form": form, "page": page, "qstring": qstring, "kind": kind, "status": status,
        "counts": {
            "lost": base.filter(kind="lost", status="open").count(),
            "found": base.filter(kind="found", status="open").count(),
            "returned": base.filter(status__in=["claimed", "returned"]).count(),
        },
    })


@login_required
def item_create(request):
    initial = {"kind": request.GET.get("kind") if request.GET.get("kind") in ItemReport.Kind.values else "lost"}
    if request.GET.get("building"):
        initial["building"] = request.GET["building"]
    if request.user.email:
        initial["contact_info"] = request.user.email
    form = ItemReportForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST":
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.save()
            sent = services.notify_matches(report)
            msg = f"{report.get_kind_display()} report published."
            if sent:
                msg += " We found strong potential matches — check your notifications."
            messages.success(request, msg)
            return redirect(report)
        messages.error(request, "Please correct the highlighted fields.")
    return render(request, "lostfound/form.html", {"form": form})


@login_required
def item_edit(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    if report.reporter != request.user and not is_admin(request.user):
        raise PermissionDenied
    form = ItemReportForm(request.POST or None, request.FILES or None, instance=report)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Report updated.")
        return redirect(report)
    return render(request, "lostfound/form.html", {"form": form, "report": report})


@login_required
def item_detail(request, pk):
    report = get_object_or_404(ItemReport.objects.select_related("building", "collection_point", "reporter"), pk=pk)
    user = request.user
    is_owner = report.reporter_id == user.pk
    admin = is_admin(user)
    if report.is_hidden and not (is_owner or admin):
        raise Http404
    my_claim = report.claims.filter(claimant=user).first()
    can_claim = (
        report.kind == ItemReport.Kind.FOUND and report.is_open and not is_owner and my_claim is None
    )
    return render(request, "lostfound/detail.html", {
        "report": report,
        "is_owner": is_owner,
        "is_admin_user": admin,
        "show_contact": report.can_view_contact(user),
        "my_claim": my_claim,
        "claim_form": ClaimForm() if can_claim else None,
        "claims": report.claims.select_related("claimant") if (is_owner or admin) else [],
        "matches": services.find_matches(report) if (is_owner or admin) else [],
    })


@require_POST
@login_required
def claim_submit(request, pk):
    report = get_object_or_404(ItemReport, pk=pk, is_hidden=False)
    if report.kind != ItemReport.Kind.FOUND or not report.is_open:
        messages.error(request, "Claims can only be made on open found-item reports.")
        return redirect(report)
    if report.reporter == request.user:
        messages.error(request, "You cannot claim an item you reported.")
        return redirect(report)
    form = ClaimForm(request.POST)
    if report.claims.filter(claimant=request.user).exists():
        messages.info(request, "You already submitted a claim for this item.")
        return redirect(report)
    if form.is_valid():
        try:
            claim = form.save(commit=False)
            claim.item, claim.claimant = report, request.user
            with transaction.atomic():
                claim.save()
        except IntegrityError:
            messages.info(request, "You already submitted a claim for this item.")
            return redirect(report)
        notify([report.reporter], f"New claim on {report.item_name}",
               f"{request.user.get_full_name() or request.user.username} says this belongs to them. Review the proof.",
               "lostfound", report.get_absolute_url())
        messages.success(request, "Claim submitted. The finder will review it — contact details stay private until approved.")
    else:
        messages.error(request, " ".join(form.errors.get("message", ["Invalid claim."])))
    return redirect(report)


@require_POST
@login_required
def claim_review(request, pk, decision):
    claim = get_object_or_404(Claim.objects.select_related("item"), pk=pk)
    report = claim.item
    if report.reporter != request.user:
        raise PermissionDenied("Only the original reporter can review claims.")
    if claim.status != Claim.Status.PENDING:
        messages.info(request, "This claim was already reviewed.")
        return redirect(report)
    note = request.POST.get("note", "")[:200]
    claim.reviewed_at = timezone.now()
    claim.response_note = note
    if decision == "approve":
        if not report.is_open:
            messages.error(request, "Another claim was already approved for this item.")
            return redirect(report)
        claim.status = Claim.Status.APPROVED
        claim.save()
        report.status = ItemReport.Status.CLAIMED
        report.save(update_fields=["status", "updated_at"])
        notify([claim.claimant], f"Claim approved: {report.item_name}",
               f"The finder approved your claim. Contact details are now visible on the item page. {note}".strip(),
               "lostfound", report.get_absolute_url())
        messages.success(request, "Claim approved. The claimant can now see your contact details.")
    elif decision == "reject":
        claim.status = Claim.Status.REJECTED
        claim.save()
        notify([claim.claimant], f"Claim not approved: {report.item_name}",
               f"The finder could not verify your claim. {note}".strip(), "lostfound", report.get_absolute_url())
        messages.info(request, "Claim rejected.")
    else:
        raise Http404
    return redirect(report)


@require_POST
@login_required
def mark_returned(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    if report.reporter != request.user:
        raise PermissionDenied("Only the reporter can mark an item as returned.")
    report.status = ItemReport.Status.RETURNED
    report.save(update_fields=["status", "updated_at"])
    approved = [c.claimant for c in report.claims.filter(status=Claim.Status.APPROVED).select_related("claimant")]
    notify(approved, f"{report.item_name} marked as returned", "Glad it found its way home!", "lostfound", report.get_absolute_url())
    messages.success(request, "Marked as returned. Nice work, campus!")
    return redirect(report)


@permission_required("lostfound.moderate_report", raise_exception=True)
def moderation(request):
    qs = ItemReport.objects.select_related("reporter", "building").prefetch_related("claims")
    show = request.GET.get("show", "all")
    if show == "hidden":
        qs = qs.filter(is_hidden=True)
    elif show == "visible":
        qs = qs.filter(is_hidden=False)
    page, qstring = paginate(request, qs, 12)
    return render(request, "lostfound/moderation.html", {"page": page, "qstring": qstring, "show": show})


@require_POST
@permission_required("lostfound.moderate_report", raise_exception=True)
def moderate_action(request, pk):
    report = get_object_or_404(ItemReport, pk=pk)
    action = request.POST.get("action")
    if action == "hide":
        report.is_hidden = True
        report.moderation_note = request.POST.get("note", "")[:200] or "Hidden by moderator"
        report.save(update_fields=["is_hidden", "moderation_note", "updated_at"])
        notify([report.reporter], f"Report hidden: {report.item_name}", report.moderation_note, "lostfound", report.get_absolute_url())
        messages.warning(request, f"'{report.item_name}' hidden from the public hub.")
    elif action == "unhide":
        report.is_hidden = False
        report.save(update_fields=["is_hidden", "updated_at"])
        messages.success(request, f"'{report.item_name}' is visible again.")
    elif action == "delete":
        report.delete()
        messages.success(request, "Report deleted.")
    return redirect(request.POST.get("next") or "lostfound:moderation")
