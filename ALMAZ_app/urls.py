from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AuthUserView
from .views import (
    AmenityViewSet, AmenityAdminViewSet,
    PropertySearchViewSet,
    HostPropertyViewSet, HostBookingViewSet, HostImageDeleteViewSet,
    BookingViewSet, ReviewViewSet,
    AdminUserViewSet, admin_stats,
)

router = DefaultRouter()
router.register(r"properties", PropertySearchViewSet, basename="public-properties")
router.register(r"amenities", AmenityViewSet, basename="amenities")
router.register(r"bookings", BookingViewSet, basename="my-bookings")
router.register(r"reviews", ReviewViewSet, basename="reviews")
router.register(r"host/properties", HostPropertyViewSet, basename="host-properties")
router.register(r"host/bookings", HostBookingViewSet, basename="host-bookings")
router.register(r"host/images", HostImageDeleteViewSet, basename="host-images")
router.register(r"admin/users", AdminUserViewSet, basename="admin-users")
router.register(r"admin/amenities", AmenityAdminViewSet, basename="admin-amenities")

urlpatterns = [
    path("", include(router.urls)),
    path("admin/stats/", admin_stats, name="admin-stats"),
    path("auth/user/", AuthUserView.as_view(), name="auth-user"),
]
