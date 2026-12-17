from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.content.views import SiteSettingsView
from apps.core.views import api_root, health

urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),
    path("api/", api_root),
    path("api/v1/site-settings/", SiteSettingsView.as_view(), name="site-settings-public"),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/catalog/", include("apps.catalog.urls")),
    path("api/v1/orders/", include("apps.orders.urls")),
    path("api/v1/content/", include("apps.content.urls")),
    path("api/v1/core/", include("apps.core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
