from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.content import views

router = DefaultRouter()
router.register("banners", views.BannerViewSet, basename="banners")
router.register("testimonials", views.TestimonialViewSet, basename="testimonials")
router.register("faqs", views.FAQViewSet, basename="faqs")
router.register("seo", views.SEOMetadataViewSet, basename="seo")

urlpatterns = [
    path("settings/", views.AdminSiteSettingsView.as_view(), name="admin-site-settings"),
    path("faqs/public/", views.public_faqs, name="public-faqs"),
    path("", include(router.urls)),
]
