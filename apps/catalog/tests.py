from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.catalog.models import Category, Product, ProductVariant


class ProductApiTests(APITestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Faucets and Taps", slug="faucets-and-taps", is_active=True)
        self.admin = User.objects.create_superuser("admin@example.com", "StrongPass123!", full_name="Admin")
        self.manager = User.objects.create_user("manager@example.com", "StrongPass123!", full_name="Manager", role="product_manager")
        self.sales = User.objects.create_user("sales@example.com", "StrongPass123!", full_name="Sales", role="sales")

    def _payload(self, **extra):
        return {
            "name": "Test Kitchen Faucet",
            "sku": "TEST-001",
            "category": self.category.pk,
            "price": "45000.00",
            "status": "published",
            "stock_quantity": 10,
            "short_description": "A demonstration faucet for tests",
            **extra,
        }

    def test_manager_can_create_product_with_generated_slug(self):
        self.client.force_authenticate(self.manager)
        response = self.client.post("/api/v1/catalog/products/", self._payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["slug"], "test-kitchen-faucet")
        self.assertTrue(Product.objects.filter(sku="TEST-001").exists())

    def test_sales_cannot_create_product(self):
        self.client.force_authenticate(self.sales)
        response = self.client.post("/api/v1/catalog/products/", self._payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_public_cannot_see_draft_products(self):
        Product.objects.create(name="Hidden Draft", sku="DRAFT-1", status="draft", price=Decimal("1000"))
        response = self.client.get("/api/v1/catalog/products/")
        names = [item["name"] for item in response.data["results"]]
        self.assertNotIn("Hidden Draft", names)

    def test_search_category_and_price_filters(self):
        Product.objects.create(name="Gold Basin Mixer", sku="P-1", category=self.category, status="published", price=Decimal("50000"), stock_quantity=5)
        Product.objects.create(name="Cheap Towel Rail", sku="P-2", status="published", price=Decimal("12000"), stock_quantity=5)
        response = self.client.get("/api/v1/catalog/products/?search=basin")
        self.assertEqual(response.data["count"], 1)
        response = self.client.get("/api/v1/catalog/products/?category=faucets-and-taps")
        self.assertEqual(response.data["count"], 1)
        response = self.client.get("/api/v1/catalog/products/?min_price=40000&max_price=60000")
        self.assertEqual(response.data["count"], 1)

    def test_variant_effective_price(self):
        product = Product.objects.create(name="Vanity", sku="V-1", status="published", price=Decimal("250000"), stock_quantity=5)
        variant = ProductVariant.objects.create(product=product, name="White and Gold", price_adjustment=Decimal("5000"), stock_quantity=4)
        self.assertEqual(variant.price, Decimal("255000"))
        response = self.client.get(f"/api/v1/catalog/products/{product.slug}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["variants"][0]["effective_price"], "255000.00")

    def test_duplicate_product_creates_draft_copy(self):
        product = Product.objects.create(name="Original", sku="ORIG-1", status="published", price=Decimal("10000"))
        self.client.force_authenticate(self.admin)
        response = self.client.post(f"/api/v1/catalog/products/{product.pk}/duplicate/")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.filter(name__contains="Original (Copy)").count(), 1)
        self.assertTrue(Product.objects.get(sku="COPY-ORIG-1").status == "draft")

    def test_category_tree_endpoint(self):
        Category.objects.create(name="Child", slug="child", parent=self.category, is_active=True)
        response = self.client.get("/api/v1/catalog/categories/tree/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(len(response.data[0]["children"]), 1)


class CatalogueManagementTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user("catalogue@example.com", role="product_manager")
        self.client.force_authenticate(self.manager)
        self.product = Product.objects.create(name="Vanity cabinet", sku="V-10", status="draft", description="Editable content")

    def test_admin_detail_returns_editable_fields_and_updates_product(self):
        url = f"/api/v1/catalog/products/{self.product.pk}/"
        response = self.client.get(url)
        self.assertEqual(response.data["description"], "Editable content")
        response = self.client.patch(url, {"description": "Updated details"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.description, "Updated details")

    def test_category_parent_cannot_be_its_own_descendant(self):
        parent = Category.objects.create(name="Bathroom")
        child = Category.objects.create(name="Basins", parent=parent)
        response = self.client.patch(f"/api/v1/catalog/categories/{parent.pk}/", {"parent": child.pk}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_upload_batch_validates_all_images_and_generates_webp(self):
        from io import BytesIO
        from tempfile import TemporaryDirectory

        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image

        from apps.catalog.models import ProductImage

        def upload():
            out = BytesIO()
            Image.new("RGB", (32, 32), "navy").save(out, "PNG")
            return SimpleUploadedFile("valid.png", out.getvalue(), content_type="image/png")

        url = "/api/v1/catalog/product-images/upload-many/"
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            response = self.client.post(url, {"product": self.product.pk, "image": [
                upload(), SimpleUploadedFile("invalid.png", b"invalid", content_type="image/png"),
            ]}, format="multipart")
            self.assertEqual(response.status_code, 400)
            self.assertFalse(ProductImage.objects.exists())

            response = self.client.post(url, {"product": self.product.pk, "image": [upload(), upload()]}, format="multipart")
            self.assertEqual(response.status_code, 201, response.data)
            self.assertTrue(response.data[0]["url"].endswith(".webp"))
            self.assertTrue(response.data[0]["thumbnail"].endswith("-thumb.webp"))
            images = [item["id"] for item in response.data]
            response = self.client.post(
                "/api/v1/catalog/product-images/reorder/",
                {"product": self.product.pk, "ids": images[::-1]}, format="json",
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual([item["id"] for item in response.data], images[::-1])
