from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.orders import views

router = DefaultRouter()
router.register("enquiries", views.OrderEnquiryViewSet, basename="order-enquiries")
router.register("contact-enquiries", views.ContactEnquiryViewSet, basename="contact-enquiries")

urlpatterns = [
    path("checkout/click/", views.CheckoutClickView.as_view(), name="checkout-click"),
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("contact/", views.ContactEnquiryPublicView.as_view(), name="contact-public"),
    path("", include(router.urls)),
]
