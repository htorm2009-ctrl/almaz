from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Amenity, PropertyRule, Property, PropertyImage, Booking, Review
from django.utils import timezone
User = get_user_model()


class AmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenity
        fields = ["id", "name", "icon"]

class UserMeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "role", "phone_number", "avatar"]

class PropertyRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyRule
        fields = ["id", "code"]


class PropertyImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyImage
        fields = ["id", "property", "image"]
        read_only_fields = ["property"]


class PropertySerializer(serializers.ModelSerializer):
    rules = serializers.PrimaryKeyRelatedField(
        many=True, queryset=PropertyRule.objects.all(), required=False
    )
    amenities = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Amenity.objects.all(), required=False
    )
    images = PropertyImageSerializer(many=True, read_only=True)

    class Meta:
        model = Property
        fields = [
            "id",
            "title", "title_ru", "title_en",
            "description", "description_ru", "description_en",
            "price_per_night",
            "city", "address",
            "property_type",
            "rules",
            "amenities",
            "max_guests", "bedrooms", "bathrooms",
            "owner",
            "is_active",
            "images",
        ]
        read_only_fields = ["owner"]

    def create(self, validated_data):
        rules = validated_data.pop("rules", [])
        amenities = validated_data.pop("amenities", [])
        request = self.context.get("request")
        validated_data["owner"] = request.user

        prop = Property.objects.create(**validated_data)

        if rules:
            prop.rules.set(rules)
        if amenities:
            prop.amenities.set(amenities)

        return prop

    def update(self, instance, validated_data):
        rules = validated_data.pop("rules", None)
        amenities = validated_data.pop("amenities", None)

        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()

        if rules is not None:
            instance.rules.set(rules)
        if amenities is not None:
            instance.amenities.set(amenities)

        return instance


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["id", "property", "guest", "check_in", "check_out", "status", "created_at"]
        read_only_fields = ["guest", "created_at"]

    def validate(self, attrs):
        check_in = attrs.get("check_in", getattr(self.instance, "check_in", None))
        check_out = attrs.get("check_out", getattr(self.instance, "check_out", None))
        prop = attrs.get("property", getattr(self.instance, "property", None))

        if check_in and check_out and check_out <= check_in:
            raise serializers.ValidationError("check_out must be after check_in")

        if prop and check_in and check_out:
            qs = Booking.objects.filter(property=prop).exclude(status__in=["rejected", "cancelled"])
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)

            overlap = qs.filter(check_in__lt=check_out, check_out__gt=check_in).exists()
            if overlap:
                raise serializers.ValidationError("Этот период уже занят (есть пересекающееся бронирование).")

        return attrs


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ["id", "property", "guest", "rating", "comment", "created_at"]
        read_only_fields = ["guest", "created_at"]

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user
        prop = attrs.get("property")
        today = timezone.now().date()
        ok = Booking.objects.filter(
            property=prop,
            guest=user,
            status="approved",
            check_out__lte=today
        ).exists()

        if not ok:
            raise serializers.ValidationError("Отзыв можно оставить только после завершённого (approved) бронирования.")
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        validated_data["guest"] = request.user
        return Review.objects.create(**validated_data)

class UserAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "role",
            "is_active",
            "phone_number",
            "avatar",
            "last_login",
            "date_joined",
        ]

class AdminStatsSerializer(serializers.Serializer):
    active_bookings = serializers.IntegerField()
    users_count = serializers.IntegerField()
    income_simple = serializers.IntegerField()
    top_locations = serializers.ListField()