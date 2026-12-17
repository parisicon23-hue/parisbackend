from django.db.models import Count, Q, Sum
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from apps.catalog.models import Product
from apps.core.models import AuditLog
from apps.core.permissions import IsStaff, IsSuperAdmin
from apps.core.serializers import AuditLogSerializer
from apps.orders.models import OrderEnquiry, OrderEnquiryItem


def health(request):
    return JsonResponse({"status": "ok", "service": "paris-pbk-api"})


@api_view(["GET"])
def api_root(request):
    return Response(
        {
            "service": "Paris Bathroom & Kitchen Solutions API",
            "version": "v1",
            "endpoints": {
                "categories": "/api/v1/catalog/categories/",
                "products": "/api/v1/catalog/products/",
                "brands": "/api/v1/catalog/brands/",
                "site_settings": "/api/v1/site-settings/",
                "order_enquiries": "/api/v1/orders/enquiries/",
                "admin_login": "/api/v1/accounts/login/",
                "admin_dashboard": "/api/v1/core/dashboard/",
            },
        }
    )


@api_view(["GET"])
@permission_classes([IsStaff])
def dashboard(request):
    products = Product.objects.all()
    enquiries = OrderEnquiry.objects.all()
    most_requested = (
        OrderEnquiryItem.objects.values("product_name")
        .annotate(requested=Sum("quantity"), enquiries=Count("id"))
        .order_by("-requested")[:5]
    )
    return Response(
        {
            "products": {
                "total": products.count(),
                "active": products.filter(status="published").count(),
                "draft": products.filter(status="draft").count(),
                "out_of_stock": products.filter(Q(availability="out_of_stock") | Q(availability="in_stock", track_inventory=True, stock_quantity=0)).count(),
                "contact_for_price": products.filter(contact_for_price=True).count(),
            },
            "enquiries": {
                "total": enquiries.count(),
                "checkout_initiated": enquiries.filter(status="checkout_initiated").count(),
                "pending": enquiries.filter(status__in=["checkout_initiated", "customer_contacted", "awaiting_confirmation", "awaiting_payment"]).count(),
                "confirmed": enquiries.filter(status__in=["payment_confirmed", "processing", "dispatched", "completed"]).count(),
                "completed": enquiries.filter(status="completed").count(),
                "estimated_value": enquiries.exclude(status="cancelled").aggregate(total=Sum("estimated_total"))["total"] or 0,
            },
            "whatsapp_clicks": enquiries.filter(whatsapp_clicked=True).count(),
            "most_viewed": list(products.order_by("-view_count").values("id", "name", "slug", "view_count")[:5]),
            "most_requested": list(most_requested),
            "recent_activity": AuditLogSerializer(AuditLog.objects.select_related("user")[:10], many=True).data,
        }
    )


class AuditLogViewSet(ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsSuperAdmin]
    queryset = AuditLog.objects.select_related("user").all()
    filterset_fields = ["action", "model_name", "user"]
    search_fields = ["description", "object_id"]
