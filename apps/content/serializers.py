import re
from django.conf import settings
from urllib.parse import urlsplit

from rest_framework import serializers

from apps.catalog.validators import validate_product_image

from apps.content.models import Banner, FAQ, SEOMetadata, SiteSettings, Testimonial


class SiteSettingsSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()
    hero_image_url = serializers.SerializerMethodField()

    class Meta:
        model = SiteSettings
        fields = "__all__"
        read_only_fields = ["updated_at"]

    def validate(self, attrs):
        for field in ("announcement_link", "hero_primary_link", "hero_secondary_link"):
            value = attrs.get(field)
            if value and not ((value.startswith("/") and not value.startswith("//") and "\\" not in value) or urlsplit(value).scheme in {"https", "http"}):
                raise serializers.ValidationError({field: "Enter a site path or an HTTP(S) URL."})
        for field, pattern in (("ga_measurement_id", r"G-[A-Z0-9]+"), ("meta_pixel_id", r"[0-9]+")):
            value = attrs.get(field)
            if value and not re.fullmatch(pattern, value):
                raise serializers.ValidationError({field: "Enter a valid tracking ID."})
        value = attrs.get("whatsapp_number")
        if value and not re.fullmatch(r"[1-9][0-9]{7,14}", value):
            raise serializers.ValidationError({"whatsapp_number": "Use the international number with digits only."})
        return attrs

    def to_representation(self, instance):
        result = super().to_representation(instance)
        result["site_url"] = settings.SITE_URL or result["site_url"]
        return result

    def get_logo_url(self, obj):
        if obj.logo:
            return obj.logo.url
        return None

    def get_hero_image_url(self, obj):
        if obj.hero_image:
            return obj.hero_image.url
        return None


class BannerSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    image = serializers.ImageField(required=False, allow_null=True, validators=[validate_product_image])

    def validate_cta_link(self, value):
        if value and not ((value.startswith("/") and not value.startswith("//") and "\\" not in value) or urlsplit(value).scheme in {"https", "http"}):
            raise serializers.ValidationError("Enter a site path or an HTTP(S) URL.")
        return value

    class Meta:
        model = Banner
        fields = "__all__"

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return obj.image_url or None


class TestimonialSerializer(serializers.ModelSerializer):
    rating = serializers.IntegerField(min_value=1, max_value=5, required=False)
    class Meta:
        model = Testimonial
        fields = "__all__"


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = "__all__"


class SEOMetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = SEOMetadata
        fields = "__all__"
