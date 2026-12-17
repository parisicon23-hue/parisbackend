from django.contrib import admin

from apps.content.models import Banner, FAQ, SEOMetadata, SiteSettings, Testimonial


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("site_name", "whatsapp_number", "updated_at")


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "placement", "is_active", "sort_order")
    list_filter = ("placement", "is_active")


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("customer_name", "rating", "is_approved", "is_featured")
    list_filter = ("is_approved", "is_featured")


admin.site.register(FAQ)
admin.site.register(SEOMetadata)
