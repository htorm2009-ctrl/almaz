from django.db.models import Count, Sum, Avg
from rest_framework import viewsets, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from .models import Amenity, Property, PropertyImage, Booking, Review
from .serializers import (
    AmenitySerializer,
    PropertySerializer, PropertyImageSerializer,
    BookingSerializer, ReviewSerializer, UserAdminSerializer,UserMeSerializer
)
from .permissions import IsHost, IsAdminRole
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from .filters import PropertyFilter

User = get_user_model()


class AmenityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Amenity.objects.all().order_by("name")
    serializer_class = AmenitySerializer
    permission_classes = [permissions.AllowAny]


class AmenityAdminViewSet(viewsets.ModelViewSet):
    queryset = Amenity.objects.all().order_by("name")
    serializer_class = AmenitySerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]


class PropertySearchViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PropertySerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = PropertyFilter

    search_fields = [
        "title", "description",
        "title_ru", "title_en",
        "description_ru", "description_en",
        "address", "city",
    ]
    ordering_fields = ["price_per_night", "created_at", "avg_rating"]

    def get_queryset(self):
        qs = (
            Property.objects.filter(is_active=True)
            .select_related("owner")
            .prefetch_related("rules", "amenities", "images")
            .annotate(
                avg_rating=Avg("reviews__rating"),
                reviews_count=Count("reviews", distinct=True),
            )
        )
        return qs


class HostPropertyViewSet(viewsets.ModelViewSet):
    serializer_class = PropertySerializer
    permission_classes = [permissions.IsAuthenticated, IsHost]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Property.objects.none()
        return Property.objects.filter(owner=self.request.user).prefetch_related("rules", "amenities", "images")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        prop = self.get_object()
        prop.is_active = True
        prop.save(update_fields=["is_active"])
        return Response({"status": "activated"})

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        prop = self.get_object()
        prop.is_active = False
        prop.save(update_fields=["is_active"])
        return Response({"status": "deactivated"})

    @action(detail=True, methods=["post"], url_path="images")
    def add_image(self, request, pk=None):
        prop = self.get_object()
        file = request.FILES.get("image")
        if not file:
            return Response({"detail": "image is required"}, status=400)
        img = PropertyImage.objects.create(property=prop, image=file)
        return Response(PropertyImageSerializer(img).data, status=201)


class HostImageDeleteViewSet(viewsets.ModelViewSet):
    queryset = PropertyImage.objects.select_related("property")
    serializer_class = PropertyImageSerializer
    permission_classes = [permissions.IsAuthenticated, IsHost]

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.property.owner_id != request.user.id:
            return Response({"detail": "not your property image"}, status=403)
        return super().destroy(request, *args, **kwargs)


class HostBookingViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated, IsHost]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Booking.objects.none()
        return Booking.objects.filter(property__owner=self.request.user).select_related("property", "guest")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        booking = self.get_object()
        booking.status = "approved"
        booking.save(update_fields=["status"])
        return Response({"status": "approved"})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        booking = self.get_object()
        booking.status = "rejected"
        booking.save(update_fields=["status"])
        return Response({"status": "rejected"})


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Booking.objects.none()

        if user.role == "host":
            return Booking.objects.filter(property__owner=user).select_related("property", "guest")
        return Booking.objects.filter(guest=user).select_related("property", "guest")

    def create(self, request, *args, **kwargs):
        if request.user.role != "guest":
            return Response({"detail": "Только guest может создавать бронирования."}, status=403)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(guest=self.request.user, status="pending")

    def update(self, request, *args, **kwargs):
        booking = self.get_object()
        if request.user.role == "host":
            if booking.property.owner_id != request.user.id:
                return Response({"detail": "Это не ваше жильё."}, status=403)
            new_status = request.data.get("status")
            if new_status not in ["approved", "rejected", "cancelled"]:
                return Response({"detail": "status должен быть: approved / rejected / cancelled"}, status=400)
            booking.status = new_status
            booking.save(update_fields=["status"])
            return Response(self.get_serializer(booking).data)
        if "status" in request.data:
            return Response({"detail": "Гость не может менять статус бронирования."}, status=403)

        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)



class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Review.objects.select_related("property", "guest")

    def perform_create(self, serializer):
        serializer.save(guest=self.request.user)

    @action(detail=False, methods=["get"], url_path=r"property/(?P<property_id>\d+)")
    def by_property(self, request, property_id=None):
        qs = Review.objects.filter(property_id=property_id).select_related("guest")
        return Response(ReviewSerializer(qs, many=True).data)


class AdminUserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    @action(detail=True, methods=["post"])
    def block(self, request, pk=None):
        u = self.get_object()
        u.is_active = False
        u.save(update_fields=["is_active"])
        return Response({"status": "blocked"})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated, IsAdminRole])
def admin_stats(request):
    active_bookings = Booking.objects.filter(status="approved").count()
    users_count = User.objects.count()
    income = Booking.objects.filter(status="approved").aggregate(
        total=Sum("property__price_per_night")
    )["total"] or 0

    popular_locations = (
        Property.objects.filter(is_active=True)
        .values("city")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")[:5]
    )

    return Response({
        "active_bookings": active_bookings,
        "users_count": users_count,
        "income_simple": income,
        "top_locations": list(popular_locations),
    })


class AuthUserView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserMeSerializer

    def get(self, request):
        return Response(self.get_serializer(request.user).data)