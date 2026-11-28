import logging

from django.core.cache import cache

from .reminders import run_due_reminders

logger = logging.getLogger(__name__)


class ReminderMiddleware:
    """Generates due reminders lazily on page loads (at most once a minute per process)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            not request.path.startswith(("/static/", "/media/"))
            and request.user.is_authenticated
            and cache.add("campusverse:reminders-lock", 1, 60)
        ):
            try:
                run_due_reminders()
            except Exception:  # reminders must never break a page
                logger.exception("Reminder generation failed")
        return self.get_response(request)
