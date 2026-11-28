"""Role helpers, group/permission mapping and the role_required decorator."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

STUDENT, FACULTY, ADMIN = "student", "faculty", "admin"

GROUP_FOR_ROLE = {STUDENT: "Students", FACULTY: "Faculty", ADMIN: "Administrators"}

FACULTY_PERMS = [
    "events.publish_event",
    "events.view_event_registrations",
    "scheduler.manage_assigned_classes",
    "scheduler.publish_schedule_change",
]
ROLE_PERMISSIONS = {
    STUDENT: [],
    FACULTY: FACULTY_PERMS,
    ADMIN: FACULTY_PERMS
    + [
        "events.manage_all_events",
        "scheduler.manage_all_classes",
        "lostfound.moderate_report",
        "campus.manage_campus",
        "accounts.manage_users",
    ],
}


def role_of(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return ADMIN
    profile = getattr(user, "profile", None)
    return profile.role if profile else STUDENT


def is_admin(user):
    return role_of(user) == ADMIN


def is_faculty(user):
    return role_of(user) == FACULTY


def is_student(user):
    return role_of(user) == STUDENT


def role_required(*roles):
    """Login required + the user's role must be one of `roles` (403 otherwise)."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(request, *args, **kwargs):
            if role_of(request.user) not in roles:
                raise PermissionDenied("Your role cannot access this page.")
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


def ensure_role_groups():
    """Create the three role groups and attach their permissions (idempotent)."""
    from django.contrib.auth.models import Group, Permission

    for role, group_name in GROUP_FOR_ROLE.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        perms = []
        for dotted in ROLE_PERMISSIONS[role]:
            app_label, codename = dotted.split(".")
            perm = Permission.objects.filter(content_type__app_label=app_label, codename=codename).first()
            if perm:
                perms.append(perm)
        group.permissions.set(perms)


def sync_user_role(user, role):
    """Put the user in exactly the group for `role`, and toggle is_staff for admins."""
    from django.contrib.auth.models import Group

    group_names = list(GROUP_FOR_ROLE.values())
    user.groups.remove(*Group.objects.filter(name__in=group_names))
    group = Group.objects.filter(name=GROUP_FOR_ROLE[role]).first()
    if group:
        user.groups.add(group)
    staff = role == ADMIN or user.is_superuser
    if user.is_staff != staff:
        type(user).objects.filter(pk=user.pk).update(is_staff=staff)
        user.is_staff = staff
