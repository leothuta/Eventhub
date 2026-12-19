from decimal import Decimal

from rest_framework import serializers

from accounts.serializers import UserSerializer

from .models import Category, Event


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class EventSerializer(serializers.ModelSerializer):
    # Read side: nested objects (served by select_related, no extra queries)
    category = CategorySerializer(read_only=True)
    organizer = UserSerializer(read_only=True)
    # Write side: client sends only the category id
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category", write_only=True
    )
    attendees = serializers.SerializerMethodField()
    seats_left = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id", "title", "description", "category", "category_id",
            "organizer", "location", "start_date", "price",
            "max_capacity", "registered_attendees", "seats_left",
            "attendees", "is_active", "created_at",
        ]
        read_only_fields = ["registered_attendees", "created_at"]

    def get_attendees(self, obj):
        # .all() uses the prefetched cache -> no query per event
        return [reg.user.email for reg in obj.registrations.all()]

    def get_seats_left(self, obj):
        return max(obj.max_capacity - obj.registered_attendees, 0)

    def validate_price(self, value):
        if value < Decimal("0.00"):
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    def validate_max_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError("Capacity must be at least 1.")
        return value
