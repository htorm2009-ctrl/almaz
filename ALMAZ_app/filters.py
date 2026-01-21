import django_filters
from django_filters import rest_framework as filters
from .models import Property


class PropertyFilter(filters.FilterSet):
    city = filters.CharFilter(field_name="city", lookup_expr="icontains")
    property_type = filters.CharFilter(field_name="property_type", lookup_expr="exact")
    guests = filters.NumberFilter(field_name="max_guests", lookup_expr="gte")
    min_price = filters.NumberFilter(field_name="price_per_night", lookup_expr="gte")
    max_price = filters.NumberFilter(field_name="price_per_night", lookup_expr="lte")
    rules = django_filters.MultipleChoiceFilter(
        field_name="rules__code",
        lookup_expr="in",
        choices=Property._meta.get_field("rules").related_model.RULE_CHOICES
        if hasattr(Property._meta.get_field("rules").related_model, "RULE_CHOICES")
        else []
    )
    amenities = django_filters.NumberFilter(method="filter_amenities")


    def filter_amenities(self, queryset, name, value):
        raw = self.data.get("amenities")
        if not raw:
            return queryset
        try:
            ids = [int(x) for x in raw.split(",") if x.strip().isdigit()]
        except ValueError:
            return queryset
        if ids:
            return queryset.filter(amenities__id__in=ids).distinct()
        return queryset

    class Meta:
        model = Property
        fields = ["city", "property_type", "guests", "min_price", "max_price", "rules", "amenities"]
