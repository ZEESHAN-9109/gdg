"""Intelligent lost ↔ found matching (category, keywords, date proximity, location)."""
import re

from django.db.models import Q

from notifications.services import notify

from .models import ItemReport

STOPWORDS = {
    "the", "and", "with", "for", "near", "from", "that", "this", "have", "has", "was", "were", "lost", "found",
    "item", "left", "some", "inside", "outside", "around", "my", "our", "its", "into", "onto", "about", "very",
    "small", "big", "one", "two", "has", "had", "are", "not", "but", "you", "your", "his", "her", "they",
    "campus", "floor", "room", "block", "today", "yesterday", "please", "contact",
}

WEIGHTS = {"category": 40, "keywords": 35, "date": 15, "location": 10}
NOTIFY_THRESHOLD = 60


def tokens(text):
    out = set()
    for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if len(w) < 3 or w in STOPWORDS:
            continue
        if len(w) > 4 and w.endswith("s"):
            w = w[:-1]
        out.add(w)
    return out


def _overlap(a, b):
    """Overlap coefficient |A∩B| / min(|A|,|B|) — robust to short vs long descriptions."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def match_score(lost, found):
    """Return (score 0–100, breakdown dict) for a lost/found pair."""
    category = WEIGHTS["category"] if lost.category == found.category else 0

    name_a, name_b = tokens(lost.item_name), tokens(found.item_name)
    all_a = name_a | tokens(lost.description)
    all_b = name_b | tokens(found.description)
    kw_ratio = 0.55 * _overlap(name_a, name_b) + 0.45 * _overlap(all_a, all_b)
    keywords = round(WEIGHTS["keywords"] * kw_ratio)

    delta = (found.date - lost.date).days
    if delta < -1:  # found long before it was lost — unlikely to be the same item
        date_pts = 0
    else:
        gap = abs(delta)
        date_pts = 15 if gap <= 1 else 12 if gap <= 3 else 8 if gap <= 7 else 4 if gap <= 14 else 0

    if lost.building_id == found.building_id:
        location = WEIGHTS["location"]
    elif lost.building.kind == found.building.kind:
        location = 4
    else:
        location = 0

    score = category + keywords + date_pts + location
    breakdown = {
        "category": category,
        "keywords": keywords,
        "date": date_pts,
        "location": location,
        "shared": sorted(all_a & all_b)[:6],
    }
    return min(score, 100), breakdown


def find_matches(report, min_score=30, limit=6):
    """Potential counterparts for a report, best first. Never exposes contact details."""
    opposite = ItemReport.Kind.FOUND if report.kind == ItemReport.Kind.LOST else ItemReport.Kind.LOST
    candidates = (
        ItemReport.objects.filter(kind=opposite, status=ItemReport.Status.OPEN, is_hidden=False)
        .exclude(reporter=report.reporter)
        .exclude(pk=report.pk)
        .select_related("building")
    )
    results = []
    for other in candidates:
        lost, found = (report, other) if report.kind == ItemReport.Kind.LOST else (other, report)
        score, breakdown = match_score(lost, found)
        if score >= min_score:
            results.append({"item": other, "score": score, "breakdown": breakdown})
    results.sort(key=lambda r: -r["score"])
    return results[:limit]


def notify_matches(report):
    """Tell both reporters about strong matches (contact details stay private)."""
    sent = 0
    for match in find_matches(report, min_score=NOTIFY_THRESHOLD, limit=3):
        other = match["item"]
        pair = "-".join(str(x) for x in sorted([report.pk, other.pk]))
        sent += notify(
            [report.reporter], f"Potential match ({match['score']}%) for {report.item_name}",
            f"A {other.get_kind_display().lower()} report '{other.item_name}' near {other.building.name} looks similar.",
            "lostfound", other.get_absolute_url(), dedupe=f"match-{pair}-a",
        )
        sent += notify(
            [other.reporter], f"Potential match ({match['score']}%) for {other.item_name}",
            f"A new {report.get_kind_display().lower()} report '{report.item_name}' looks similar to yours.",
            "lostfound", report.get_absolute_url(), dedupe=f"match-{pair}-b",
        )
    return sent


def search_reports(qs, data):
    q = (data.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(item_name__icontains=q) | Q(description__icontains=q) | Q(location_detail__icontains=q))
    if data.get("category"):
        qs = qs.filter(category=data["category"])
    if data.get("building"):
        b = data["building"]
        qs = qs.filter(Q(building=b) | Q(collection_point=b))
    if data.get("date_from"):
        qs = qs.filter(date__gte=data["date_from"])
    if data.get("date_to"):
        qs = qs.filter(date__lte=data["date_to"])
    return qs
