import csv

from django.conf import settings
from django.core import signing
from django.db.models import Count, Sum
from rest_framework.filters import OrderingFilter, SearchFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.content.models import SiteSettings
from apps.core.db import atomic, with_prefetch
from apps.core.permissions import CanManageOrders
from apps.core.utils import log_action
from apps.orders.models import ContactEnquiry, OrderEnquiry, OrderEnquiryItem, OrderStatusHistory
from apps.orders.serializers import (
    CheckoutSerializer,
    ContactEnquirySerializer,
    OrderEnquirySerializer,
    OrderStatusUpdateSerializer,
)
from apps.orders.services import build_order_message, whatsapp_url_for


class CheckoutView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "order"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enquiry = serializer.save()
        if getattr(serializer, "duplicate", False):
            items = [
                {
                    "product_name": item.product_name,
                    "sku": item.sku,
                    "variant_name": item.variant_name,
                    "slug": item.product.slug if item.product else "",
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "subtotal": item.subtotal,
                }
                for item in enquiry.items.select_related("product")
            ]
            site_settings = SiteSettings.objects.first()
            site_url = settings.SITE_URL or (site_settings.site_url if site_settings else "")
            message = build_order_message(
                items, enquiry.reference, enquiry.customer_name, enquiry.delivery_location,
                enquiry.notes, enquiry.estimated_total, site_url,
            )
        else:
            message = serializer.message
        return Response(
            {
                "reference": enquiry.reference,
                "click_token": signing.dumps(enquiry.pk, salt="checkout-whatsapp"),
                "message": message,
                "whatsapp_url": enquiry.whatsapp_url or whatsapp_url_for(message),
                "estimated_total": enquiry.estimated_total,
                "duplicate": getattr(serializer, "duplicate", False),
                "note": "Availability, delivery charges and payment details are confirmed by our sales team.",
            },
            status=status.HTTP_200_OK,
        )


class CheckoutClickView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "order"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        try:
            pk = signing.loads(request.data.get("token") or "", salt="checkout-whatsapp", max_age=86400)
        except (signing.BadSignature, TypeError, AttributeError):
            return Response({"detail": "Invalid checkout token."}, status=status.HTTP_400_BAD_REQUEST)
        OrderEnquiry.objects.filter(pk=pk).update(whatsapp_clicked=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ContactEnquiryPublicView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "contact"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        serializer = ContactEnquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enquiry = serializer.save()
        return Response({"detail": "Thank you. Our team will contact you shortly.", "id": enquiry.id}, status=status.HTTP_201_CREATED)


class OrderEnquiryViewSet(viewsets.ModelViewSet):
    queryset = with_prefetch(OrderEnquiry.objects.all(), "items", "history")
    serializer_class = OrderEnquirySerializer
    permission_classes = [CanManageOrders]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status"]
    search_fields = ["reference", "customer_name", "phone", "email", "delivery_location"]
    ordering_fields = ["created_at", "estimated_total", "status"]

    @action(detail=True, methods=["post"], url_path="status")
    @atomic
    def update_status(self, request, pk=None):
        queryset = OrderEnquiry.objects.all()
        if not settings.USE_MONGODB:
            queryset = queryset.select_for_update()
        enquiry = queryset.get(pk=self.get_object().pk)
        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        previous = enquiry.status
        enquiry.status = serializer.validated_data["status"]
        enquiry.staff_notes = serializer.validated_data.get("note", enquiry.staff_notes)
        if enquiry.status == "payment_confirmed" and not enquiry.confirmed_at:
            enquiry.confirmed_at = timezone.now()
        if enquiry.status == "completed" and not enquiry.completed_at:
            enquiry.completed_at = timezone.now()
        enquiry.save()
        OrderStatusHistory.objects.create(
            enquiry=enquiry,
            status=enquiry.status,
            note=serializer.validated_data.get("note", f"Status changed from {previous} to {enquiry.status}."),
            changed_by=request.user,
        )
        log_action(request.user, "status_change", "OrderEnquiry", enquiry.pk, f"{enquiry.reference}: {previous} → {enquiry.status}", request)
        return Response(self.get_serializer(enquiry).data)

    @action(detail=True, methods=["post"], url_path="mark-whatsapp-clicked")
    def mark_clicked(self, request, pk=None):
        enquiry = self.get_object()
        log_action(request.user, "other", "OrderEnquiry", enquiry.pk, f"Opened staff follow-up for {enquiry.reference}", request)
        return Response({"detail": "WhatsApp follow-up recorded."})

    @action(detail=False, methods=["get"])
    def export(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="paris-order-enquiries.csv"'
        writer = csv.writer(response)
        writer.writerow(["reference", "status", "customer_name", "phone", "email", "delivery_location", "estimated_total", "created_at"])
        for enquiry in self.filter_queryset(self.get_queryset()):
            writer.writerow(
                [enquiry.reference, enquiry.get_status_display(), enquiry.customer_name, enquiry.phone,
                 enquiry.email, enquiry.delivery_location, enquiry.estimated_total, enquiry.created_at]
            )
        log_action(request.user, "export", "OrderEnquiry", None, "Exported order enquiries", request)
        return response

    @action(detail=False, methods=["get"])
    def summary(self, request):
        data = self.filter_queryset(self.get_queryset()).aggregate(total=Count("id"), value=Sum("estimated_total"))
        return Response(data)


class ContactEnquiryViewSet(viewsets.ModelViewSet):
    queryset = ContactEnquiry.objects.all()
    serializer_class = ContactEnquirySerializer
    permission_classes = [CanManageOrders]
    filterset_fields = ["is_read"]
    search_fields = ["name", "email", "subject", "message"]

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        enquiry = self.get_object()
        enquiry.is_read = True
        enquiry.save(update_fields=["is_read"])
        return Response(self.get_serializer(enquiry).data)
