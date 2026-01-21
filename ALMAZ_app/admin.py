import ALMAZ_app.translation
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from .models import (
    User,
    Property,
    PropertyRule,
    PropertyImage,
    Booking,
    Review,
)


class TabbedTranslationAdmin(TranslationAdmin):
    class Media:
        js = (
            'http://ajax.googleapis.com/ajax/libs/jquery/1.9.1/jquery.min.js',
            'http://ajax.googleapis.com/ajax/libs/jqueryui/1.10.2/jquery-ui.min.js',
            'modeltranslation/js/tabbed_translation_fields.js',
        )
        css = {
            'screen': ('modeltranslation/css/tabbed_translation_fields.css',),
        }


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    readonly_fields = ("created_at",)


class ReviewInline(admin.TabularInline):
    model = Review
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (_("Personal info"), {"fields": ("first_name", "last_name", "email", "phone_number", "avatar")}),
        (_("Permissions"), {"fields": ("role", "is_staff", "is_superuser", "is_active", "groups", "user_permissions")}),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("username", "email", "role", "password1", "password2"),
        }),
    )

    list_display = ("id", "username", "email", "role", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("username", "email")


@admin.register(Property)
class PropertyAdmin(TabbedTranslationAdmin):
    list_display = (
        "id",
        "title",
        "city",
        "price_per_night",
        "property_type",
        "owner",
        "is_active",
    )
    list_filter = ("property_type", "city", "is_active")
    search_fields = ("title", "city", "address", "owner__username")
    raw_id_fields = ("owner",)

    inlines = [PropertyImageInline, BookingInline, ReviewInline]

    def get_inline_instances(self, request, obj=None):
        if obj is not None:
            return []
        return super().get_inline_instances(request, obj)


@admin.register(PropertyRule)
class PropertyRuleAdmin(admin.ModelAdmin):
    list_display = ("id", "code")
