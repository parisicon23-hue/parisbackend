from django.conf import settings
from django.db import models

from apps.core.db import StoreModel

from apps.core.utils import generate_order_reference


class OrderEnquiry(StoreModel):
    STATUS_CHOICES = [
        ("checkout_initiated", "Checkout Initiated"),
        ("customer_contacted", "Customer Contacted"),
        ("awaiting_confirmation", "Awaiting Confirmation"),
        ("awaiting_payment", "Awaiting Payment"),
        ("payment_confirmed", "Payment Confirmed"),
        ("processing", "Processing"),
        ("dispatched", "Dispatched"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    reference = models.CharField(max_length=32, unique=True, default=generate_order_reference, db_index=True)
    client_reference = models.CharField(max_length=80, unique=True, null=True, blank=True)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default="checkout_initiated", db_index=True)
    customer_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    delivery_location = models.CharField(max_length=250, blank=True)
    notes = models.TextField(blank=True)
    staff_notes = models.TextField(blank=True)
    estimated_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    whatsapp_url = models.TextField(blank=True)
    whatsapp_clicked = models.BooleanField(default=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"]), models.Index(fields=["email"])]

    def __str__(self):
        return self.reference


class OrderEnquiryItem(StoreModel):
    enquiry = models.ForeignKey(OrderEnquiry, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", null=True, blank=True, on_delete=models.SET_NULL, related_name="enquiry_items")
    variant = models.ForeignKey("catalog.ProductVariant", null=True, blank=True, on_delete=models.SET_NULL)
    position = models.PositiveIntegerField(default=0)
    product_name = models.CharField(max_length=200)
    sku = models.CharField(max_length=80, blank=True)
    variant_name = models.CharField(max_length=160, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    product_link = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"


class OrderStatusHistory(StoreModel):
    enquiry = models.ForeignKey(OrderEnquiry, on_delete=models.CASCADE, related_name="history")
    status = models.CharField(max_length=32, choices=OrderEnquiry.STATUS_CHOICES)
    note = models.TextField(blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ContactEnquiry(StoreModel):
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    staff_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}: {self.subject or 'Enquiry'}"
