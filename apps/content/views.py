from django.conf import settings
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import Banner, FAQ, SEOMetadata, SiteSettings, Testimonial
from apps.content.serializers import BannerSerializer, FAQSerializer, SEOMetadataSerializer, SiteSettingsSerializer, TestimonialSerializer
from apps.core.permissions import CanManageContent
from apps.core.utils import log_action


class SiteSettingsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(SiteSettingsSerializer(SiteSettings.get(), context={"request": request}).data)


class AdminSiteSettingsView(APIView):
    permission_classes = [CanManageContent]

    def get(self, request):
        return Response(SiteSettingsSerializer(SiteSettings.get(), context={"request": request}).data)

    def patch(self, request):
        settings = SiteSettings.get()
        serializer = SiteSettingsSerializer(settings, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request.user, "update", "SiteSettings", settings.pk, "Updated website settings", request)
        return Response(serializer.data)


class PublicOrAdminViewSet(viewsets.ModelViewSet):
    admin_permission = CanManageContent

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [AllowAny()]
        return [permission() for permission in (self.admin_permission,)]

    def is_admin(self):
        user = self.request.user
        return bool(user and CanManageContent().has_permission(self.request, self))

    def perform_create(self, serializer):
        super().perform_create(serializer)
        log_action(self.request.user, "create", self.model_name, serializer.instance.pk, str(serializer.instance), self.request)

    def perform_update(self, serializer):
        super().perform_update(serializer)
        log_action(self.request.user, "update", self.model_name, serializer.instance.pk, str(serializer.instance), self.request)

    def perform_destroy(self, instance):
        log_action(self.request.user, "delete", self.model_name, instance.pk, str(instance), self.request)
        super().perform_destroy(instance)


class BannerViewSet(PublicOrAdminViewSet):
    queryset = Banner.objects.all()
    serializer_class = BannerSerializer
    model_name = "Banner"

    def get_queryset(self):
        qs = self.queryset
        if not self.is_admin():
            qs = qs.filter(is_active=True)
            placement = self.request.query_params.get("placement")
            if placement:
                qs = qs.filter(placement=placement)
        return qs


class TestimonialViewSet(PublicOrAdminViewSet):
    queryset = Testimonial.objects.all()
    serializer_class = TestimonialSerializer
    model_name = "Testimonial"

    def get_queryset(self):
        if self.is_admin():
            return self.queryset
        return self.queryset.filter(is_approved=True, is_demo=False)


class FAQViewSet(PublicOrAdminViewSet):
    queryset = FAQ.objects.all()
    serializer_class = FAQSerializer
    model_name = "FAQ"

    def get_queryset(self):
        return self.queryset if self.is_admin() else self.queryset.filter(is_active=True)


class SEOMetadataViewSet(PublicOrAdminViewSet):
    queryset = SEOMetadata.objects.all()
    filterset_fields = ["page_path"]

    def get_queryset(self):
        if self.is_admin():
            return self.queryset
        page_path = self.request.query_params.get("page_path")
        return self.queryset.filter(page_path=page_path) if page_path else self.queryset.none()

    serializer_class = SEOMetadataSerializer
    model_name = "SEOMetadata"


@api_view(["GET"])
@permission_classes([AllowAny])
def public_faqs(request):
    return Response(FAQSerializer(FAQ.objects.filter(is_active=True), many=True).data)
