from django.db import models

from apps.core.db import StoreModel


class SiteSettings(StoreModel):
    site_name = models.CharField(max_length=150, default="Paris Bathroom & Kitchen Solutions")
    is_demo = models.BooleanField(default=False, editable=False)
    tagline = models.CharField(max_length=200, default="Transforming Spaces. Elevating Living.")
    logo = models.ImageField(upload_to="settings/", null=True, blank=True)
    favicon = models.ImageField(upload_to="settings/", null=True, blank=True)
    announcement = models.CharField(max_length=300, default="Complimentary delivery consultation on selected bathroom and kitchen collections.")
    announcement_link = models.CharField(max_length=300, blank=True)
    hero_headline = models.CharField(max_length=250, default="Elevate Your Home With Timeless Luxury.")
    hero_description = models.TextField(
        default="Discover premium bathroom fittings, kitchen accessories and sanitary ware designed to bring elegance, comfort and functionality into your everyday spaces."
    )
    hero_image = models.ImageField(upload_to="content/", null=True, blank=True)
    hero_primary_cta = models.CharField(max_length=100, default="Shop Collection")
    hero_primary_link = models.CharField(max_length=250, default="/shop")
    hero_secondary_cta = models.CharField(max_length=100, default="Chat With Us")
    hero_secondary_link = models.CharField(max_length=250, blank=True)
    whatsapp_number = models.CharField(max_length=30, blank=True, default="", help_text="International format, digits only, no + or spaces")
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    business_hours = models.TextField(blank=True)
    google_maps_embed = models.TextField(blank=True)
    instagram_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    tiktok_url = models.URLField(blank=True)
    site_url = models.URLField(blank=True)
    about_story = models.TextField(blank=True)
    about_mission = models.TextField(blank=True)
    delivery_policy = models.TextField(blank=True)
    return_policy = models.TextField(blank=True)
    privacy_policy = models.TextField(blank=True)
    ga_measurement_id = models.CharField(max_length=50, blank=True)
    meta_pixel_id = models.CharField(max_length=50, blank=True)
    search_console_verification = models.CharField(max_length=200, blank=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Website settings"
        verbose_name_plural = "Website settings"

    def __str__(self):
        return self.site_name

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1, defaults={"announcement": ""})
        return obj


class Banner(StoreModel):
    PLACEMENT_CHOICES = [
        ("promo", "Promotional banner"),
        ("collection", "Featured collection"),
        ("b2b", "Bulk orders"),
    ]

    title = models.CharField(max_length=200)
    subtitle = models.TextField(blank=True)
    eyebrow = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to="banners/", null=True, blank=True)
    image_url = models.URLField(blank=True, help_text="Optional external image instead of upload")
    cta_label = models.CharField(max_length=100, blank=True)
    cta_link = models.CharField(max_length=300, blank=True)
    placement = models.CharField(max_length=20, choices=PLACEMENT_CHOICES, default="promo")
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "-id"]

    def __str__(self):
        return self.title


class Testimonial(StoreModel):
    customer_name = models.CharField(max_length=120)
    location = models.CharField(max_length=120, blank=True)
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(default=5)
    is_approved = models.BooleanField(default=False)
    is_demo = models.BooleanField(default=False, editable=False)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.customer_name


class FAQ(StoreModel):
    question = models.CharField(max_length=250)
    answer = models.TextField()
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.question


class SEOMetadata(StoreModel):
    page_path = models.CharField(max_length=250, unique=True)
    title = models.CharField(max_length=160)
    description = models.CharField(max_length=300, blank=True)
    og_image = models.ImageField(upload_to="seo/", null=True, blank=True)
    canonical = models.URLField(blank=True)
    robots = models.CharField(max_length=100, default="index, follow")

    class Meta:
        ordering = ["page_path"]

    def __str__(self):
        return self.page_path
