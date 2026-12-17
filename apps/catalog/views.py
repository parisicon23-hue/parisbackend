import csv
import io

from django.core.files.base import ContentFile
from django.conf import settings
from django.utils import timezone
from django.db.models import F, Max
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.filters import OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from apps.catalog.filters import ProductFilter
from apps.catalog.models import Brand, Category, Collection, Product, ProductImage, ProductSpecification, ProductVariant
from apps.catalog.serializers import (
    BrandSerializer,
    BrandWriteSerializer,
    CategorySerializer,
    CategoryWriteSerializer,
    CollectionSerializer,
    ImageWriteSerializer,
    ProductDetailSerializer,
    ProductImageSerializer,
    ProductListSerializer,
    ProductSpecificationSerializer,
    ProductVariantSerializer,
    ProductWriteSerializer,
    SpecificationWriteSerializer,
    VariantWriteSerializer,
)
from apps.core.db import atomic, with_prefetch
from apps.core.permissions import CanManageCollections, CanManageProducts
from rest_framework.exceptions import ValidationError
from apps.core.utils import log_action, unique_slug


class PublicOrAdminMixin:
    write_permission = CanManageProducts

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        action_permissions = getattr(self, "permission_classes", None)
        if action_permissions and action_permissions != type(self).permission_classes:
            return [permission() for permission in action_permissions]
        return [permission() for permission in (self.write_permission,)]

    def is_admin_request(self):
        user = self.request.user
        return bool(user and user.is_authenticated and self.write_permission().has_permission(self.request, self))


class CategoryViewSet(PublicOrAdminMixin, viewsets.ModelViewSet):
    queryset = with_prefetch(Category.objects.select_related("parent"), "children")

    def get_serializer_class(self):
        return CategoryWriteSerializer if self.action not in {"list", "retrieve"} or self.is_admin_request() else CategorySerializer

    def get_queryset(self):
        qs = self.queryset
        if not self.is_admin_request():
            qs = qs.filter(is_active=True)
        return qs

    def perform_create(self, serializer):
        super().perform_create(serializer)
        log_action(self.request.user, "create", "Category", serializer.instance.pk, serializer.instance.name, self.request)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        log_action(self.request.user, "update", "Category", serializer.instance.pk, serializer.instance.name, self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", "Category", instance.pk, instance.name, self.request)
        super().perform_destroy(instance)

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def tree(self, request):
        roots = self.queryset.filter(parent__isnull=True, is_active=True)
        return Response(CategorySerializer(roots, many=True, context={"request": request}).data)


class BrandViewSet(PublicOrAdminMixin, viewsets.ModelViewSet):
    queryset = Brand.objects.all()

    def get_serializer_class(self):
        return BrandWriteSerializer if self.action not in {"list", "retrieve"} or self.is_admin_request() else BrandSerializer

    def get_queryset(self):
        return self.queryset if self.is_admin_request() else self.queryset.filter(is_active=True)


class ProductViewSet(PublicOrAdminMixin, viewsets.ModelViewSet):
    queryset = with_prefetch(Product.objects.select_related("category", "brand"), "images", "variants", "specifications")
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ["name", "sku", "description"]
    ordering_fields = ["price", "created_at", "name", "view_count"]

    def get_serializer_class(self):
        if self.action == "retrieve" and self.is_admin_request():
            return ProductWriteSerializer
        if self.action == "retrieve":
            return ProductDetailSerializer
        if self.action in {"create", "update", "partial_update"}:
            return ProductWriteSerializer
        if self.is_admin_request() and self.action == "list":
            return ProductWriteSerializer
        return ProductListSerializer

    def get_queryset(self):
        qs = self.queryset
        if not self.is_admin_request():
            qs = qs.filter(status="published")
        else:
            show_all = self.request.query_params.get("all") in {"1", "true", "yes"}
            if not show_all and self.action == "list":
                qs = qs.filter(status="published")
        return qs

    def get_object(self):
        pk = self.kwargs.get("pk")
        if pk is not None and not str(pk).isdigit():
            queryset = self.filter_queryset(self.get_queryset())
            instance = get_object_or_404(queryset, slug=pk)
            self.check_object_permissions(self.request, instance)
            return instance
        return super().get_object()

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not self.is_admin_request():
            Product.objects.filter(pk=instance.pk).update(view_count=F("view_count") + 1)
            instance.view_count += 1
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_create(self, serializer):
        super().perform_create(serializer)
        log_action(self.request.user, "create", "Product", serializer.instance.pk, serializer.instance.name, self.request)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        log_action(self.request.user, "update", "Product", serializer.instance.pk, serializer.instance.name, self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "archive", "Product", instance.pk, instance.name, self.request)
        instance.status = "archived"
        instance.save(update_fields=["status"])

    @action(detail=True, methods=["post"], url_path="duplicate")
    @atomic
    def duplicate(self, request, pk=None):
        original = self.get_object()
        images = list(original.images.all())
        variants = list(original.variants.all())
        specs = list(original.specifications.all())
        original.pk = None
        original.slug = ""
        base_sku = f"COPY-{original.sku}"[:72]
        original.sku = base_sku
        suffix = 2
        while Product.objects.filter(sku=original.sku).exists():
            original.sku = f"{base_sku}-{suffix}"
            suffix += 1
        original.published_at = None
        original.name = f"{original.name} (Copy)"
        original.status = "draft"
        original.view_count = 0
        original.save()
        for image in images:
            with image.image.open("rb") as source:
                ProductImage.objects.create(
                    product=original, image=ContentFile(source.read(), name=image.image.name.rsplit("/", 1)[-1]),
                    alt_text=image.alt_text, sort_order=image.sort_order, is_primary=image.is_primary,
                )
        for variant in variants:
            ProductVariant.objects.create(
                product=original, name=variant.name, sku=variant.sku, price_adjustment=variant.price_adjustment,
                stock_quantity=variant.stock_quantity, image=variant.image.name if variant.image else None,
                attributes=variant.attributes, is_active=variant.is_active, sort_order=variant.sort_order,
            )
        for spec in specs:
            ProductSpecification.objects.create(product=original, key=spec.key, value=spec.value, sort_order=spec.sort_order)
        log_action(request.user, "create", "Product", original.pk, f"Duplicated product {original.name}", request)
        return Response(self.get_serializer(original).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def export(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="paris-products.csv"'
        writer = csv.writer(response)
        writer.writerow(["sku", "name", "category", "brand", "price", "compare_at_price", "status", "stock_quantity", "description", "colours", "featured", "new_arrival"])
        for product in self.get_queryset():
            writer.writerow(
                [
                    product.sku, product.name, product.category.name if product.category else "",
                    product.brand.name if product.brand else "", product.price, product.compare_at_price or "",
                    product.status, product.stock_quantity, product.description, "|".join(product.colours),
                    product.featured, product.new_arrival,
                ]
            )
        log_action(request.user, "export", "Product", None, "Exported product catalogue", request)
        return response

    @action(detail=False, methods=["post"], url_path="import")
    def import_csv(self, request):
        uploaded = request.FILES.get("file")
        if not uploaded or not uploaded.name.lower().endswith(".csv"):
            return Response({"error": "A CSV file is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            rows = list(csv.DictReader(io.TextIOWrapper(uploaded.file, encoding="utf-8-sig")))
        except Exception as exc:  # pragma: no cover - defensive
            return Response({"error": f"Could not read CSV: {exc}"}, status=status.HTTP_400_BAD_REQUEST)
        created, errors = 0, []
        for index, row in enumerate(rows, start=2):
            try:
                sku = (row.get("sku") or "").strip()
                name = (row.get("name") or "").strip()
                if not sku or not name:
                    raise ValueError("sku and name are required")
                if Product.objects.filter(sku=sku).exists():
                    raise ValueError("duplicate SKU")
                category = None
                if row.get("category"):
                    category, _ = Category.objects.get_or_create(
                        name=row["category"].strip(), defaults={"slug": unique_slug(Category, row["category"])}
                    )
                brand = None
                if row.get("brand"):
                    brand, _ = Brand.objects.get_or_create(
                        name=row["brand"].strip(), defaults={"slug": unique_slug(Brand, row["brand"])}
                    )
                Product.objects.create(
                    sku=sku, name=name, slug=unique_slug(Product, name), category=category, brand=brand,
                    price=row.get("price") or 0,
                    compare_at_price=row.get("compare_at_price") or None,
                    stock_quantity=int(row.get("stock_quantity") or 0),
                    status="draft", short_description=row.get("description", "")[:300],
                    description=row.get("description", ""),
                    colours=[c.strip() for c in (row.get("colours") or "").split("|") if c.strip()],
                    featured=str(row.get("featured", "")).lower() in {"1", "true", "yes"},
                    new_arrival=str(row.get("new_arrival", "")).lower() in {"1", "true", "yes"},
                )
                created += 1
            except Exception as exc:
                errors.append({"row": index, "error": str(exc)})
        log_action(request.user, "import", "Product", None, f"Imported {created} products", request)
        return Response({"created": created, "failed": len(errors), "errors": errors[:30]})


class AdminOwnedMixin:
    permission_classes = [CanManageProducts]
    pagination_class = None
    filterset_fields = ["product"]

    def perform_create(self, serializer):
        super().perform_create(serializer)
        log_action(self.request.user, "create", self.model_name, serializer.instance.pk, str(serializer.instance), self.request)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        log_action(self.request.user, "update", self.model_name, serializer.instance.pk, str(serializer.instance), self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", self.model_name, instance.pk, str(instance), self.request)
        super().perform_destroy(instance)


class ProductImageViewSet(AdminOwnedMixin, viewsets.ModelViewSet):
    queryset = ProductImage.objects.all()
    serializer_class = ImageWriteSerializer
    model_name = "ProductImage"

    def get_product_for_image_update(self, product_id):
        if not settings.USE_MONGODB:
            return get_object_or_404(Product.objects.select_for_update(), pk=product_id)
        # A write to the parent document makes concurrent image edits conflict
        # within the MongoDB transaction instead of assigning overlapping orders.
        product = get_object_or_404(Product, pk=product_id)
        Product.objects.filter(pk=product.pk).update(updated_at=timezone.now())
        return product

    def get_serializer_class(self):
        return ProductImageSerializer if self.action in {"list", "retrieve"} else ImageWriteSerializer

    def perform_create(self, serializer):
        instance = serializer.save()
        if instance.is_primary:
            ProductImage.objects.filter(product=instance.product).exclude(pk=instance.pk).update(is_primary=False)
        log_action(self.request.user, "create", "ProductImage", instance.pk, str(instance), self.request)

    @action(detail=True, methods=["post"])
    def set_primary(self, request, pk=None):
        image = self.get_object()
        ProductImage.objects.filter(product=image.product).update(is_primary=False)
        image.is_primary = True
        image.save(update_fields=["is_primary"])
        return Response({"detail": "Primary image updated"})

    @action(detail=False, methods=["post"], url_path="upload-many")
    @atomic
    def upload_many(self, request):
        files = request.FILES.getlist("image")
        if not 1 <= len(files) <= 20:
            raise ValidationError("Upload between 1 and 20 images.")
        product = self.get_product_for_image_update(request.data.get("product"))
        last_order = product.images.aggregate(last=Max("sort_order"))["last"]
        start = 0 if last_order is None else last_order + 1
        serializer = ImageWriteSerializer(data=[
            {"product": product.pk, "image": file, "alt_text": product.name,
             "sort_order": start + index, "is_primary": start == 0 and index == 0}
            for index, file in enumerate(files)
        ], many=True)
        serializer.is_valid(raise_exception=True)
        created = serializer.save()
        log_action(request.user, "create", "ProductImage", product.pk, f"Uploaded {len(created)} images", request)
        return Response(ProductImageSerializer(created, many=True, context={"request": request}).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="reorder")
    @atomic
    def reorder(self, request):
        product = self.get_product_for_image_update(request.data.get("product"))
        ids = request.data.get("ids")
        images = {image.pk: image for image in product.images.all()}
        if not isinstance(ids, list) or any(type(pk) is not int for pk in ids) or len(ids) != len(images) or set(ids) != set(images):
            raise ValidationError("Provide every image ID for this product once.")
        for index, pk in enumerate(ids):
            images[pk].sort_order = index
        ProductImage.objects.bulk_update(images.values(), ["sort_order"])
        log_action(request.user, "update", "ProductImage", product.pk, "Reordered product images", request)
        return Response(ProductImageSerializer([images[pk] for pk in ids], many=True, context={"request": request}).data)


class ProductVariantViewSet(AdminOwnedMixin, viewsets.ModelViewSet):
    queryset = ProductVariant.objects.all()
    serializer_class = VariantWriteSerializer
    model_name = "ProductVariant"

    def get_serializer_class(self):
        return ProductVariantSerializer if self.request.query_params.get("public") else VariantWriteSerializer


class ProductSpecificationViewSet(AdminOwnedMixin, viewsets.ModelViewSet):
    queryset = ProductSpecification.objects.all()
    serializer_class = SpecificationWriteSerializer
    model_name = "ProductSpecification"

    def get_serializer_class(self):
        return ProductSpecificationSerializer if self.request.query_params.get("public") else SpecificationWriteSerializer


class CollectionViewSet(PublicOrAdminMixin, viewsets.ModelViewSet):
    write_permission = CanManageCollections
    lookup_field = "slug"
    queryset = with_prefetch(Collection.objects.all(), "products")
    serializer_class = CollectionSerializer

    def get_object(self):
        slug = self.kwargs["slug"]
        if self.is_admin_request() and slug.isdigit():
            return get_object_or_404(self.get_queryset(), pk=slug)
        return super().get_object()

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, "create", "Collection", instance.pk, instance.name, self.request)

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, "update", "Collection", instance.pk, instance.name, self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", "Collection", instance.pk, instance.name, self.request)
        super().perform_destroy(instance)

    def get_queryset(self):
        return self.queryset if self.is_admin_request() else self.queryset.filter(is_active=True)


@api_view(["GET"])
@permission_classes([AllowAny])
def public_brands(request):
    return Response(BrandSerializer(Brand.objects.filter(is_active=True), many=True, context={"request": request}).data)
