from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch
from decimal import Decimal

from django.conf import settings
from django.db import connections
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.content.models import SiteSettings
from apps.orders.models import ContactEnquiry, OrderEnquiry


class CheckoutTests(APITestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Luxury Bathroom Vanity Cabinet", sku="PBK-001", status="published",
            price=Decimal("250000.00"), stock_quantity=5,
        )
        self.settings = SiteSettings.get()
        self.settings.whatsapp_number = "+234 801 234 5678"
        self.settings.site_url = "https://example.com"
        self.settings.save()
        self.url = "/api/v1/orders/checkout/"

    def payload(self, **extra):
        return {
            "client_reference": "PBK-ABC123",
            "customer_name": "Ada Okafor",
            "phone": "08012345678",
            "delivery_location": "Lekki, Lagos",
            "notes": "Please call before delivery",
            "items": [{"product_id": self.product.pk, "quantity": 1, "unit_price": "250000.00"}],
            **extra,
        }

    def test_checkout_creates_enquiry_and_encoded_message(self):
        response = self.client.post(self.url, self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        enquiry = OrderEnquiry.objects.get(reference="PBK-ABC123")
        self.assertEqual(enquiry.items.count(), 1)
        self.assertEqual(enquiry.estimated_total, Decimal("250000.00"))
        self.assertEqual(enquiry.phone, "2348012345678")
        self.assertIn("PBK-ABC123", response.data["message"])
        self.assertIn("₦250,000", response.data["message"])
        self.assertIn("wa.me/2348012345678", response.data["whatsapp_url"])
        self.assertIn("%E2%82%A6", response.data["whatsapp_url"])

    def test_duplicate_checkout_does_not_create_second_enquiry(self):
        self.client.post(self.url, self.payload(), format="json")
        response = self.client.post(self.url, self.payload(), format="json")
        self.assertTrue(response.data["duplicate"])
        self.assertEqual(OrderEnquiry.objects.filter(client_reference="PBK-ABC123").count(), 1)

    def test_reusing_checkout_key_with_changed_details_keeps_original_private(self):
        self.client.post(self.url, self.payload(), format="json")
        response = self.client.post(self.url, self.payload(customer_name="Another customer"), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("Ada Okafor", str(response.data))
        self.assertEqual(OrderEnquiry.objects.count(), 1)

    def test_click_is_recorded_only_with_signed_token(self):
        checkout = self.client.post(self.url, self.payload(), format="json")
        enquiry = OrderEnquiry.objects.get()
        self.assertFalse(enquiry.whatsapp_clicked)
        url = "/api/v1/orders/checkout/click/"
        self.assertEqual(self.client.post(url, {"token": "invalid"}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"token": checkout.data["click_token"]}, format="json").status_code, 204)
        enquiry.refresh_from_db()
        self.assertTrue(enquiry.whatsapp_clicked)
        self.assertEqual(enquiry.status, "checkout_initiated")

    def test_duplicate_checkout_preserves_message_order(self):
        second_product = Product.objects.create(
            name="Sink", sku="PBK-SINK", status="published", price=Decimal("1000.00"), stock_quantity=5,
        )
        payload = self.payload(items=[
            {"product_id": self.product.pk, "quantity": 1},
            {"product_id": second_product.pk, "quantity": 1},
        ])
        first = self.client.post(self.url, payload, format="json")
        repeated = self.client.post(self.url, payload, format="json")
        self.assertEqual(first.status_code, 200, first.data)
        self.assertEqual(repeated.status_code, 200, repeated.data)
        self.assertEqual(first.data["message"], repeated.data["message"])

    @skipUnless(settings.USE_MONGODB, "Run against a MongoDB replica set.")
    def test_simultaneous_checkout_retries_create_one_enquiry(self):
        from rest_framework.test import APIClient

        payload = self.payload()
        writes = Barrier(2)
        create_enquiry = OrderEnquiry.objects.create

        def create_after_validation(**kwargs):
            writes.wait(timeout=10)
            return create_enquiry(**kwargs)

        def submit():
            try:
                return APIClient().post(self.url, payload, format="json")
            finally:
                connections.close_all()

        with patch.object(OrderEnquiry.objects, "create", side_effect=create_after_validation):
            with ThreadPoolExecutor(max_workers=2) as workers:
                responses = list(workers.map(lambda _: submit(), range(2)))

        self.assertEqual([response.status_code for response in responses], [200, 200])
        self.assertEqual(OrderEnquiry.objects.count(), 1)
        self.assertEqual(sorted(response.data["duplicate"] for response in responses), [False, True])
        self.assertEqual(responses[0].data["reference"], responses[1].data["reference"])

    def test_price_mismatch_is_rejected(self):
        response = self.client.post(self.url, self.payload(items=[{"product_id": self.product.pk, "quantity": 1, "unit_price": "1.00"}]), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(OrderEnquiry.objects.count(), 0)
        self.assertIn("price_mismatch", response.data["details"])

    def test_out_of_stock_is_rejected(self):
        self.product.stock_quantity = 0
        self.product.save()
        response = self.client.post(self.url, self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(OrderEnquiry.objects.count(), 0)

    def test_draft_product_cannot_be_ordered(self):
        self.product.status = "draft"
        self.product.save()
        response = self.client.post(self.url, self.payload(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_cart_is_rejected(self):
        response = self.client.post(self.url, {**self.payload(), "items": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_contact_form_creates_enquiry(self):
        response = self.client.post("/api/v1/orders/contact/", {
            "name": "Tunde", "email": "tunde@example.com", "subject": "Bulk quote", "message": "Please quote 20 basins",
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ContactEnquiry.objects.filter(name="Tunde").exists())


class OrderStatusTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin@example.com", "StrongPass123!", full_name="Admin")
        self.sales = User.objects.create_user("sales@example.com", "StrongPass123!", full_name="Sales", role="sales")
        self.product = Product.objects.create(name="Faucet", sku="F-1", status="published", price=Decimal("35000"), stock_quantity=3)
        self.enquiry = OrderEnquiry.objects.create(reference="PBK-STATUS1", estimated_total=Decimal("70000"))

    def test_sales_can_update_status_and_history_is_recorded(self):
        self.client.force_authenticate(self.sales)
        response = self.client.post(f"/api/v1/orders/enquiries/{self.enquiry.pk}/status/", {"status": "payment_confirmed", "note": "Payment confirmed by bank transfer"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.status, "payment_confirmed")
        self.assertIsNotNone(self.enquiry.confirmed_at)
        self.assertEqual(self.enquiry.history.count(), 1)

    def test_staff_follow_up_uses_customer_number_and_keeps_checkout_click_unchanged(self):
        self.enquiry.phone = "08012345678"
        self.enquiry.save()
        self.client.force_authenticate(self.sales)
        url = f"/api/v1/orders/enquiries/{self.enquiry.pk}/"
        response = self.client.get(url)
        self.assertIn("wa.me/2348012345678", response.data["follow_up_url"])
        self.assertEqual(self.client.post(url + "mark-whatsapp-clicked/").status_code, 200)
        self.enquiry.refresh_from_db()
        self.assertFalse(self.enquiry.whatsapp_clicked)

    def test_customer_data_is_not_exposed_anonymously(self):
        response = self.client.get("/api/v1/orders/enquiries/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
