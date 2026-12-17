from django.contrib import admin

from apps.orders.models import ContactEnquiry, OrderEnquiry, OrderEnquiryItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderEnquiryItem
    readonly_fields = ("product_name", "sku", "variant_name", "quantity", "unit_price", "subtotal")
    extra = 0


class StatusInline(admin.TabularInline):
    model = OrderStatusHistory
    readonly_fields = ("status", "note", "changed_by", "created_at")
    extra = 0


@admin.register(OrderEnquiry)
class OrderEnquiryAdmin(admin.ModelAdmin):
    list_display = ("reference", "customer_name", "status", "estimated_total", "created_at")
    list_filter = ("status",)
    search_fields = ("reference", "customer_name", "phone", "email")
    readonly_fields = ("reference", "client_reference", "estimated_total", "whatsapp_url", "created_at")
    inlines = [OrderItemInline, StatusInline]


@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "is_read", "created_at")
    list_filter = ("is_read",)
    search_fields = ("name", "email", "subject")
