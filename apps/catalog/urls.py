from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.catalog import views

router = DefaultRouter()
router.register("categories", views.CategoryViewSet, basename="categories")
router.register("brands", views.BrandViewSet, basename="brands")
router.register("products", views.ProductViewSet, basename="products")
router.register("product-images", views.ProductImageViewSet, basename="product-images")
router.register("variants", views.ProductVariantViewSet, basename="variants")
router.register("specifications", views.ProductSpecificationViewSet, basename="specifications")
router.register("collections", views.CollectionViewSet, basename="collections")

urlpatterns = [
    path("public/brands/", views.public_brands, name="public-brands"),
    path("", include(router.urls)),
]
