from django.db.models import Q
from django_filters import rest_framework as filters

from apps.catalog.models import Category, Product


class ProductFilter(filters.FilterSet):
    search = filters.CharFilter(method="filter_search")
    category = filters.CharFilter(method="filter_categories")
    category_id = filters.NumberFilter(field_name="category__id")
    brand = filters.CharFilter(method="filter_brands")
    colour = filters.CharFilter(method="filter_colour")
    available = filters.BooleanFilter(method="filter_available")
    min_price = filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = filters.NumberFilter(field_name="price", lookup_expr="lte")
    featured = filters.BooleanFilter(field_name="featured")
    new_arrival = filters.BooleanFilter(field_name="new_arrival")
    status = filters.ChoiceFilter(choices=Product.STATUS_CHOICES)
    collection = filters.CharFilter(field_name="collections__slug")
    sort = filters.CharFilter(method="filter_sort")

    class Meta:
        model = Product
        fields = ["search", "category", "brand", "colour", "available", "min_price", "max_price", "featured", "new_arrival", "status"]

    def filter_categories(self, queryset, name, value):
        slugs = [slug.strip() for slug in value.split(",") if slug.strip()]
        if not slugs:
            return queryset
        categories = list(Category.objects.filter(is_active=True).values_list("id", "parent_id", "slug"))
        selected = {pk for pk, _, slug in categories if slug in slugs}
        current = selected
        while current:
            current = {pk for pk, parent, _ in categories if parent in current and pk not in selected}
            selected |= current
        return queryset.filter(category_id__in=selected)

    def filter_brands(self, queryset, name, value):
        slugs = [slug.strip() for slug in value.split(",") if slug.strip()]
        return queryset.filter(brand__slug__in=slugs).distinct() if slugs else queryset

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(sku__icontains=value)
            | Q(short_description__icontains=value)
            | Q(description__icontains=value)
            | Q(category__name__icontains=value)
            | Q(brand__name__icontains=value)
        ).distinct()

    def filter_colour(self, queryset, name, value):
        matches = Q()
        for colour in value.split(","):
            if colour.strip():
                matches |= Q(colours__icontains=colour.strip())
        return queryset.filter(matches)

    def filter_available(self, queryset, name, value):
        if value:
            return queryset.exclude(Q(availability="out_of_stock") | Q(availability="in_stock", track_inventory=True, stock_quantity=0))
        return queryset.filter(Q(availability="out_of_stock") | Q(availability="in_stock", track_inventory=True, stock_quantity=0))

    def filter_sort(self, queryset, name, value):
        mapping = {
            "price_asc": "price",
            "price_desc": "-price",
            "newest": "-published_at",
            "featured": "-featured",
            "name": "name",
            "popular": "-view_count",
        }
        return queryset.order_by(mapping.get(value, "-created_at"))
