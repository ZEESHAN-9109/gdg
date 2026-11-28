from .models import Notification


def notify(recipients, title, message, kind="system", link="", dedupe=None):
    """Create one in-app notification per recipient. `dedupe` makes it idempotent per user."""
    objs = [
        Notification(
            recipient=u,
            title=title[:150],
            message=message[:400],
            kind=kind,
            link=link,
            dedupe_key=f"{dedupe}:{u.pk}"[:120] if dedupe else None,
        )
        for u in recipients
    ]
    if objs:
        Notification.objects.bulk_create(objs, ignore_conflicts=bool(dedupe))
    return len(objs)
