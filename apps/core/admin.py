from django.contrib import admin

from apps.core.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "model_name", "object_id")
    list_filter = ("action", "model_name")
    search_fields = ("description", "object_id")
    readonly_fields = ("user", "action", "model_name", "object_id", "description", "ip_address", "user_agent", "created_at")
