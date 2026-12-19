from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import F
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from .models import Category, Event, Registration
from .serializers import CategorySerializer, EventSerializer


class IsOrganizerOrReadOnly(permissions.BasePermission):
    """Anyone can read; only the organizer (or staff) can modify/delete."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.organizer == request.user or request.user.is_staff


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]


def _parse_decimal(params, name):
    raw = params.get(name)
    if raw in (None, ""):
        return None
    try:
        return Decimal(raw)
    except InvalidOperation:
        raise ValidationError({name: "A valid number is required."})


class EventViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for events.

    GET    /api/events/            list (active events, paginated, filterable)
    POST   /api/events/            create          -> 201
    GET    /api/events/{id}/       retrieve        -> 200 / 404
    PUT    /api/events/{id}/       update          -> 200
    PATCH  /api/events/{id}/       partial update  -> 200
    DELETE /api/events/{id}/       delete          -> 204

    Filters : ?category=<slug>&min_price=&max_price=&search=&ordering=price
    Extras  : /api/events/cheap-or-webdev/  /api/events/overbooked/
              POST /api/events/{id}/register/
    """

    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOrganizerOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["title", "description", "location"]
    ordering_fields = ["price", "start_date", "created_at"]

    def get_queryset(self):
        if self.action == "list":
            qs = Event.objects.active_with_details()  # optimized, no N+1
        else:
            qs = Event.objects.with_details()

        params = self.request.query_params
        category = params.get("category")
        if category:
            qs = qs.filter(category__slug=category)
        min_price = _parse_decimal(params, "min_price")
        if min_price is not None:
            qs = qs.filter(price__gte=min_price)
        max_price = _parse_decimal(params, "max_price")
        if max_price is not None:
            qs = qs.filter(price__lte=max_price)
        return qs

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)

    def _paginated(self, qs):
        qs = self.filter_queryset(qs)
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=["get"], url_path="cheap-or-webdev")
    def cheap_or_webdev(self, request):
        """Q object demo: price < 50 OR category slug 'web-dev'."""
        return self._paginated(Event.objects.cheap_or_webdev().with_details())

    @action(detail=False, methods=["get"])
    def overbooked(self, request):
        """F expression demo: registered_attendees > max_capacity."""
        return self._paginated(Event.objects.overbooked().with_details())

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[permissions.IsAuthenticated],
    )
    def register(self, request, pk=None):
        """Register the current user as an attendee (uses F() for a safe increment)."""
        event = self.get_object()
        if Registration.objects.filter(event=event, user=request.user).exists():
            return Response(
                {"detail": "You are already registered for this event."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            updated = Event.objects.filter(
                pk=event.pk, registered_attendees__lt=F("max_capacity")
            ).update(registered_attendees=F("registered_attendees") + 1)
            if not updated:
                return Response(
                    {"detail": "This event is full."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            Registration.objects.create(event=event, user=request.user)
        return Response(
            {"detail": "Registration successful."}, status=status.HTTP_201_CREATED
        )
