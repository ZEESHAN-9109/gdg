from .models import Notification


def notifications(request):
    if not request.user.is_authenticated:
        return {}
    qs = Notification.objects.filter(recipient=request.user)
    return {
        "unread_count": qs.filter(is_read=False).count(),
        "nav_notifications": qs.filter(is_read=False)[:5],
    }
