import re
from decimal import Decimal

from django.db import DatabaseError, IntegrityError
from django.conf import settings as django_settings
from rest_framework import serializers

from apps.catalog.models import Product, ProductVariant
from apps.content.models import SiteSettings
from apps.core.db import atomic, is_mongo_write_conflict
from apps.core.utils import build_whatsapp_url, generate_order_reference, normalise_phone
from apps.orders.models import ContactEnquiry, OrderEnquiry, OrderEnquiryItem, OrderStatusHistory
from apps.orders.services import build_order_message, whatsapp_url_for


class CheckoutItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1, max_value=(1 << 53) - 1)
    variant_id = serializers.IntegerField(min_value=1, max_value=(1 << 53) - 1, required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=1, max_value=100)
    unit_price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False)


class CheckoutSerializer(serializers.Serializer):
    client_reference = serializers.CharField(max_length=80, required=False, allow_blank=True)
    customer_name = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    delivery_location = serializers.CharField(max_length=250, required=False, allow_blank=True, default="")
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    items = CheckoutItemSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("Your cart is empty.")
        if len(items) > 50:
            raise serializers.ValidationError("A maximum of 50 line items is supported.")
        keys = {(item["product_id"], item.get("variant_id") or None) for item in items}
        if len(keys) != len(items):
            raise serializers.ValidationError("Combine quantities for matching products and variants.")
        return items

    def create(self, validated_data):
        client_ref = (validated_data.get("client_reference") or "").strip()
        for attempt in range(3):
            try:
                return self.create_enquiry(validated_data)
            except IntegrityError:
                existing = OrderEnquiry.objects.filter(client_reference=client_ref).first() if client_ref else None
                if existing:
                    return self.use_existing(existing, validated_data)
                raise
            except DatabaseError as error:
                if attempt == 2 or not is_mongo_write_conflict(error):
                    raise

    def use_existing(self, existing, data):
        submitted = {(item["product_id"], item.get("variant_id"), item["quantity"]) for item in data["items"]}
        saved = set(existing.items.values_list("product_id", "variant_id", "quantity"))
        if submitted != saved or any(
            getattr(existing, field) != data.get(field, "")
            for field in ("customer_name", "email", "delivery_location", "notes")
        ) or existing.phone != normalise_phone(data.get("phone", "")):
            raise serializers.ValidationError({"client_reference": "Start a new checkout for these details."})
        self.duplicate = True
        return existing

    @atomic
    def create_enquiry(self, validated_data):
        client_ref = (validated_data.get("client_reference") or "").strip()[:80]
        if client_ref:
            enquiries = OrderEnquiry.objects.all()
            if not django_settings.USE_MONGODB:
                enquiries = enquiries.select_for_update()
            existing = enquiries.filter(client_reference=client_ref).first()
            if existing:
                return self.use_existing(existing, validated_data)

        resolved = []
        for entry in validated_data["items"]:
            product = Product.objects.filter(pk=entry["product_id"], status="published").first()
            if not product:
                raise serializers.ValidationError({"items": f"Product {entry['product_id']} is no longer available."})
            if product.contact_for_price:
                raise serializers.ValidationError({"items": f"{product.name} requires a price enquiry and cannot be checked out here."})
            if not product.is_available:
                raise serializers.ValidationError({"items": f"{product.name} is currently out of stock."})

            variant = None
            if entry.get("variant_id"):
                variant = ProductVariant.objects.filter(pk=entry["variant_id"], product=product, is_active=True).first()
                if not variant:
                    raise serializers.ValidationError({"items": f"Selected variant for {product.name} is unavailable."})

            current_price = variant.price if variant else product.price
            submitted = entry.get("unit_price")
            if submitted is not None and Decimal(str(submitted)).quantize(Decimal("0.01")) != Decimal(str(current_price)).quantize(Decimal("0.01")):
                raise serializers.ValidationError(
                    {"price_mismatch": {"product": product.name, "expected": str(current_price), "received": str(submitted)}}
                )

            available_stock = variant.stock_quantity if variant else product.stock_quantity
            if product.track_inventory and product.availability == "in_stock" and available_stock < entry["quantity"]:
                raise serializers.ValidationError({"items": f"Only {available_stock} of {product.name} are available."})

            subtotal = current_price * entry["quantity"]
            resolved.append(
                {
                    "product": product,
                    "variant": variant,
                    "product_name": product.name,
                    "sku": (variant.sku if variant else None) or product.sku,
                    "variant_name": variant.name if variant else "",
                    "slug": product.slug,
                    "quantity": entry["quantity"],
                    "unit_price": current_price,
                    "subtotal": subtotal,
                }
            )

        estimated_total = sum((item["subtotal"] for item in resolved), Decimal("0"))
        reference = client_ref if re.fullmatch(r"PBK-[A-F0-9]{6}", client_ref) else generate_order_reference()
        settings = SiteSettings.objects.first()
        site_url = django_settings.SITE_URL or (settings.site_url if settings else "")
        message = build_order_message(
            resolved,
            reference,
            validated_data.get("customer_name", ""),
            validated_data.get("delivery_location", ""),
            validated_data.get("notes", ""),
            estimated_total,
            site_url,
        )

        enquiry = OrderEnquiry.objects.create(
            reference=reference,
            client_reference=client_ref or None,
            customer_name=validated_data.get("customer_name", ""),
            phone=normalise_phone(validated_data.get("phone", "")),
            email=validated_data.get("email", ""),
            delivery_location=validated_data.get("delivery_location", ""),
            notes=validated_data.get("notes", ""),
            estimated_total=estimated_total,
            whatsapp_url=whatsapp_url_for(message),
            status="checkout_initiated",
        )
        for position, item in enumerate(resolved):
            OrderEnquiryItem.objects.create(
                enquiry=enquiry,
                position=position,
                product=item["product"],
                variant=item["variant"],
                product_name=item["product_name"],
                sku=item["sku"],
                variant_name=item["variant_name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                subtotal=item["subtotal"],
                product_link=f"{site_url}/product/{item['slug']}" if site_url else "",
            )
        OrderStatusHistory.objects.create(enquiry=enquiry, status="checkout_initiated", note="Order enquiry created from website checkout.")
        self.enquiry = enquiry
        self.message = message
        self.duplicate = False
        return enquiry


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderEnquiryItem
        fields = ["id", "product", "variant", "product_name", "sku", "variant_name", "quantity", "unit_price", "subtotal", "product_link"]


class StatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.get_full_name", read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "status", "note", "changed_by_name", "created_at"]


class OrderEnquirySerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    history = StatusHistorySerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    follow_up_url = serializers.SerializerMethodField()

    def get_follow_up_url(self, obj):
        phone = normalise_phone(obj.phone)
        if not re.fullmatch(r"[1-9][0-9]{7,14}", phone):
            return ""
        greeting = f"Hello {obj.customer_name}," if obj.customer_name else "Hello,"
        return build_whatsapp_url(
            f"{greeting} this is Paris Bathroom & Kitchen Solutions following up on enquiry {obj.reference}.",
            phone,
        )

    class Meta:
        model = OrderEnquiry
        fields = [
            "id", "reference", "client_reference", "status", "status_display", "customer_name", "phone", "email",
            "delivery_location", "notes", "staff_notes", "estimated_total", "whatsapp_url", "whatsapp_clicked", "follow_up_url",
            "confirmed_at", "completed_at", "created_at", "updated_at", "items", "history",
        ]
        read_only_fields = ["reference", "client_reference", "status", "estimated_total", "whatsapp_url", "whatsapp_clicked", "confirmed_at", "completed_at", "created_at", "updated_at"]


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=OrderEnquiry.STATUS_CHOICES)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class ContactEnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactEnquiry
        fields = ["id", "name", "email", "phone", "subject", "message", "is_read", "staff_notes", "created_at"]
        read_only_fields = ["is_read", "staff_notes", "created_at"]
