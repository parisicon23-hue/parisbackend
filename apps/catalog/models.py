import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

from apps.catalog.validators import validate_product_image, validate_product_video
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.db import StoreModel

from apps.core.utils import unique_slug


class Category(StoreModel):
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", null=True, blank=True)
    icon = models.CharField(max_length=60, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["sort_order", "name"]
        indexes = [models.Index(fields=["slug", "is_active"]), models.Index(fields=["parent", "is_active"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Category, self.name, self)
        super().save(*args, **kwargs)

    @property
    def product_count(self):
        return self.products.filter(status="published").count()


class Brand(StoreModel):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=150, unique=True)
    logo = models.ImageField(upload_to="brands/", null=True, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Brand, self.name, self)
        super().save(*args, **kwargs)


class Product(StoreModel):
    STATUS_CHOICES = [("draft", "Draft"), ("published", "Published"), ("archived", "Archived")]
    AVAILABILITY_CHOICES = [
        ("in_stock", "In stock"),
        ("out_of_stock", "Out of stock"),
        ("preorder", "Available on pre-order"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    sku = models.CharField(max_length=80, unique=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    short_description = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft", db_index=True)
    availability = models.CharField(max_length=20, choices=AVAILABILITY_CHOICES, default="in_stock")
    contact_for_price = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    compare_at_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    stock_quantity = models.PositiveIntegerField(default=0)
    track_inventory = models.BooleanField(default=True)
    colours = models.JSONField(default=list, blank=True)
    finish = models.CharField(max_length=120, blank=True)
    material = models.CharField(max_length=160, blank=True)
    dimensions = models.CharField(max_length=200, blank=True)
    video_url = models.URLField(blank=True)
    video = models.FileField(upload_to="videos/", blank=True, validators=[validate_product_video])
    featured = models.BooleanField(default=False, db_index=True)
    new_arrival = models.BooleanField(default=False, db_index=True)
    view_count = models.PositiveIntegerField(default=0)
    weight_kg = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "featured"]),
            models.Index(fields=["status", "new_arrival"]),
            models.Index(fields=["category", "status"]),
            models.Index(fields=["brand", "status"]),
            models.Index(fields=["price"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Product, self.name, self)
        if self.status == "published" and not self.published_at:
            from django.utils import timezone

            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_primary_image(self):
        images = list(self.images.all())
        return next((image for image in images if image.is_primary), images[0] if images else None)

    @property
    def primary_image(self):
        image = self.get_primary_image()
        return image.image if image else None

    @property
    def primary_image_alt(self):
        image = self.get_primary_image()
        return image.alt_text if image else self.name

    @property
    def discount_percentage(self):
        if self.compare_at_price and self.compare_at_price > 0 and self.price < self.compare_at_price:
            return int(((self.compare_at_price - self.price) / self.compare_at_price) * 100)
        return 0

    @property
    def is_available(self):
        if self.availability == "out_of_stock":
            return False
        if self.track_inventory and self.availability == "in_stock" and self.stock_quantity <= 0:
            return False
        return True


class ProductImage(StoreModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/", validators=[validate_product_image])
    thumbnail = models.ImageField(upload_to="products/", blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            validate_product_image(self.image)
            with Image.open(self.image) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
            name = uuid.uuid4().hex
            image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
            data = io.BytesIO()
            image.save(data, "WEBP", quality=82)
            self.image = ContentFile(data.getvalue(), name=f"{name}.webp")
            image.thumbnail((480, 480), Image.Resampling.LANCZOS)
            data = io.BytesIO()
            image.save(data, "WEBP", quality=75)
            self.thumbnail = ContentFile(data.getvalue(), name=f"{name}-thumb.webp")
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.product.name} image {self.sort_order}"


class ProductVariant(StoreModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    name = models.CharField(max_length=160)
    sku = models.CharField(max_length=80, blank=True)
    price_adjustment = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    stock_quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="variants/", null=True, blank=True)
    attributes = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.product.name} — {self.name}"

    @property
    def price(self):
        return self.product.price + self.price_adjustment


class ProductSpecification(StoreModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="specifications")
    key = models.CharField(max_length=120)
    value = models.CharField(max_length=300)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.key}: {self.value}"


class Collection(StoreModel):
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="collections/", null=True, blank=True)
    products = models.ManyToManyField(Product, blank=True, related_name="collections")
    is_active = models.BooleanField(default=True)
    featured = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(Collection, self.name, self)
        super().save(*args, **kwargs)
