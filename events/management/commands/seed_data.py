from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Category, Event, Registration

PASSWORD = "Passw0rd!123"


class Command(BaseCommand):
    help = "Create sample categories, users, events and registrations."

    def handle(self, *args, **options):
        User = get_user_model()

        organizer, _ = User.objects.get_or_create(
            email="organizer@example.com",
            defaults={"first_name": "Olivia", "last_name": "Organizer"},
        )
        organizer.set_password(PASSWORD)
        organizer.save()

        attendees = []
        for i in range(1, 5):
            user, _ = User.objects.get_or_create(
                email=f"attendee{i}@example.com",
                defaults={"first_name": f"Attendee{i}", "last_name": "Test"},
            )
            user.set_password(PASSWORD)
            user.save()
            attendees.append(user)

        web, _ = Category.objects.get_or_create(slug="web-dev", defaults={"name": "Web Development"})
        ai, _ = Category.objects.get_or_create(slug="ai", defaults={"name": "Artificial Intelligence"})
        mobile, _ = Category.objects.get_or_create(slug="mobile", defaults={"name": "Mobile"})

        now = timezone.now()
        samples = [
            ("Django Summit", web, "120.00", 100, 40, True),
            ("React Basics Webinar", web, "20.00", 200, 150, True),
            ("AI Futures Conference", ai, "350.00", 300, 120, True),
            ("Intro to ML (free)", ai, "0.00", 50, 20, True),
            ("Flutter Day", mobile, "45.00", 80, 60, True),
            ("Swift Workshop", mobile, "99.00", 30, 35, True),   # overbooked (35 > 30)
            ("Old Retired Meetup", mobile, "10.00", 40, 10, False),  # inactive
        ]
        for idx, (title, cat, price, cap, reg, active) in enumerate(samples):
            Event.objects.get_or_create(
                title=title,
                defaults={
                    "description": f"{title} - sample event.",
                    "category": cat,
                    "organizer": organizer,
                    "location": "Bangkok",
                    "start_date": now + timedelta(days=7 * (idx + 1)),
                    "price": Decimal(price),
                    "max_capacity": cap,
                    "registered_attendees": reg,
                    "is_active": active,
                },
            )

        for event in Event.objects.all()[:4]:
            for user in attendees:
                Registration.objects.get_or_create(event=event, user=user)

        self.stdout.write(self.style.SUCCESS("Sample data created."))
        self.stdout.write(f"Login with email 'organizer@example.com' / password '{PASSWORD}'")
