from django.contrib import admin

from apps.catalog.models import Brand, Category, Collection, Product, ProductImage, ProductSpecification, ProductVariant


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class VariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class SpecificationInline(admin.TabularInline):
    model = ProductSpecification
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "price", "status", "featured", "new_arrival", "stock_quantity")
    list_filter = ("status", "featured", "new_arrival", "category", "brand")
    search_fields = ("name", "sku", "description")
    prepopulated_fields = {}
    inlines = [ProductImageInline, VariantInline, SpecificationInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "sort_order", "is_active")
    list_filter = ("is_active", "parent")
    search_fields = ("name",)
    prepopulated_fields = {}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    search_fields = ("name",)


admin.site.register(Collection)
