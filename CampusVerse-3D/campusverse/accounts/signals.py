from django.conf import settings
from django.db.models.signals import post_migrate, post_save
from django.dispatch import receiver

from .models import Profile
from .roles import ADMIN, ensure_role_groups, sync_user_role


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created and not hasattr(instance, "profile"):
        Profile.objects.create(user=instance, role=ADMIN if instance.is_superuser else Profile.Role.STUDENT)


@receiver(post_save, sender=Profile)
def sync_groups(sender, instance, **kwargs):
    sync_user_role(instance.user, instance.role)


@receiver(post_migrate)
def create_groups(sender, **kwargs):
    # Runs after every app's migrate so permissions of apps listed after `accounts` exist too (idempotent).
    ensure_role_groups()
