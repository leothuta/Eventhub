from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EventQuerySet(models.QuerySet):
    """Custom QuerySet / manager holding all the ORM business logic (Task 3)."""

    def active(self):
        return self.filter(is_active=True)

    def with_details(self):
        """
        Fixes the N+1 problem:
        - select_related  -> category and organizer fetched with a SQL JOIN
        - prefetch_related -> attendee registrations (+ their users) fetched in
          2 extra queries total, instead of 1 query per event.
        """
        return self.select_related("category", "organizer").prefetch_related(
            "registrations__user"
        )

    def active_with_details(self):
        """All active events with category, organizer and attendees, optimized."""
        return self.active().with_details()

    # ---- Advanced lookups: Q objects -------------------------------------
    def cheap_or_webdev(self):
        """Events where price < 50.00 OR the category slug is 'web-dev'."""
        return self.filter(
            Q(price__lt=Decimal("50.00")) | Q(category__slug="web-dev")
        )

    # ---- Advanced lookups: F expressions ---------------------------------
    def overbooked(self):
        """Events where registered attendees exceed max_capacity."""
        return self.filter(registered_attendees__gt=F("max_capacity"))


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="events"
    )
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organized_events"
    )
    location = models.CharField(max_length=200, blank=True)
    start_date = models.DateTimeField()
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    max_capacity = models.PositiveIntegerField(default=100)
    registered_attendees = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = EventQuerySet.as_manager()

    class Meta:
        ordering = ["start_date"]

    def __str__(self):
        return self.title


class Registration(models.Model):
    """An attendee registered to an event."""

    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="registrations"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="event_registrations",
    )
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "user"], name="unique_event_registration"
            )
        ]

    def __str__(self):
        return f"{self.user} -> {self.event}"
