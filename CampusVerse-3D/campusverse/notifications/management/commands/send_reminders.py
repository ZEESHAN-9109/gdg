from django.core.management.base import BaseCommand

from notifications.reminders import run_due_reminders


class Command(BaseCommand):
    help = "Generate 'starting soon' notifications for upcoming events and classes (safe to run repeatedly)."

    def handle(self, *args, **options):
        n = run_due_reminders()
        self.stdout.write(self.style.SUCCESS(f"Reminder pass complete ({n} candidate notifications)."))
