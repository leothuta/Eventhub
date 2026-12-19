from django.core.management.base import BaseCommand
from django.db import connection
from django.test.utils import CaptureQueriesContext

from events.models import Event


def touch_everything(events):
    """Access the related data exactly like a serializer would."""
    for e in events:
        _ = e.category.name
        _ = e.organizer.email
        _ = [r.user.email for r in e.registrations.all()]


class Command(BaseCommand):
    help = "Demonstrate the N+1 fix and the Q / F expression queries (take a screenshot)."

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("1) N+1 problem: BEFORE optimization"))
        with CaptureQueriesContext(connection) as before:
            touch_everything(Event.objects.filter(is_active=True))
        self.stdout.write(f"   Queries executed: {len(before)}")

        self.stdout.write(self.style.MIGRATE_HEADING("2) AFTER: Event.objects.active_with_details()"))
        with CaptureQueriesContext(connection) as after:
            touch_everything(Event.objects.active_with_details())
        self.stdout.write(f"   Queries executed: {len(after)}")

        self.stdout.write(self.style.MIGRATE_HEADING("3) Q object: price < 50 OR category slug 'web-dev'"))
        for e in Event.objects.cheap_or_webdev().select_related("category"):
            self.stdout.write(f"   - {e.title} | ${e.price} | {e.category.slug}")

        self.stdout.write(self.style.MIGRATE_HEADING("4) F expression: registered_attendees > max_capacity"))
        for e in Event.objects.overbooked():
            self.stdout.write(f"   - {e.title}: {e.registered_attendees} registered / {e.max_capacity} capacity")

        self.stdout.write(self.style.MIGRATE_HEADING("SQL of the optimized query"))
        self.stdout.write(str(Event.objects.active().select_related("category", "organizer").query))
