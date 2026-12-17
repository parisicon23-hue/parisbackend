from django.conf import settings
from django.db import models

from apps.core.db import StoreModel


class AuditLog(StoreModel):
    ACTION_CHOICES = [
        ("create", "Create"),
        ("update", "Update"),
        ("delete", "Delete"),
        ("publish", "Publish"),
        ("login", "Login"),
        ("logout", "Logout"),
        ("status_change", "Status change"),
        ("import", "Import"),
        ("export", "Export"),
        ("other", "Other"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_logs")
    action = models.CharField(max_length=32, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    ip_address = models.CharField(max_length=64, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"]), models.Index(fields=["model_name", "created_at"])]

    def __str__(self):
        return f"{self.action} {self.model_name} {self.object_id}"
