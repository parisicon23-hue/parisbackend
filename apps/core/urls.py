from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.core import views

router = DefaultRouter()
router.register("audit-logs", views.AuditLogViewSet, basename="audit-logs")

urlpatterns = [
    path("dashboard/", views.dashboard, name="admin-dashboard"),
    path("", include(router.urls)),
]
