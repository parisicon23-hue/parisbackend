from rest_framework import serializers

from apps.catalog.models import Brand, Category, Collection, Product, ProductImage, ProductSpecification, ProductVariant


class CategorySerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    children = serializers.SerializerMethodField()
    product_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = [
            "id", "name", "slug", "description", "image", "image_url", "icon", "parent", "children",
            "sort_order", "is_active", "seo_title", "seo_description", "product_count",
        ]

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return None

    def get_children(self, obj):
        if self.context.get("include_children", True):
            return CategorySerializer(
                obj.children.filter(is_active=True), many=True, context={**self.context, "include_children": False}
            ).data
        return []


class BrandSerializer(serializers.ModelSerializer):
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = ["id", "name", "slug", "description", "logo", "logo_url", "is_active"]

    def get_logo_url(self, obj):
        if obj.logo:
            return obj.logo.url
        return None


class ProductImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    thumbnail = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["id", "image", "url", "thumbnail", "alt_text", "sort_order", "is_primary"]

    def get_url(self, obj):
        return obj.image.url

    def get_thumbnail(self, obj):
        url = (obj.thumbnail or obj.image).url
        return url


class ProductVariantSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(source="product.price", read_only=True, max_digits=14, decimal_places=2)
    effective_price = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = [
            "id", "name", "sku", "price_adjustment", "stock_quantity", "image", "image_url",
            "attributes", "is_active", "sort_order", "price", "effective_price",
        ]

    def get_effective_price(self, obj):
        return format(obj.price, ".2f")

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return None


class ProductSpecificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSpecification
        fields = ["id", "key", "value", "sort_order"]


class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    brand_name = serializers.CharField(source="brand.name", read_only=True)
    image_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()

    def get_thumbnail_url(self, obj):
        image = obj.get_primary_image()
        return (image.thumbnail or image.image).url if image else None
    price = serializers.DecimalField(max_digits=14, decimal_places=2, coerce_to_string=True)
    compare_at_price = serializers.DecimalField(max_digits=14, decimal_places=2, coerce_to_string=True, allow_null=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    is_available = serializers.BooleanField(read_only=True)
    has_variants = serializers.SerializerMethodField()

    def get_has_variants(self, obj):
        return any(variant.is_active for variant in obj.variants.all())

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "sku", "category", "category_name", "category_slug", "brand", "brand_name",
            "short_description", "status", "availability", "contact_for_price", "price", "compare_at_price",
            "discount_percentage", "stock_quantity", "track_inventory", "image_url", "thumbnail_url", "colours", "featured", "new_arrival",
            "is_available", "has_variants", "created_at",
        ]

    def get_image_url(self, obj):
        image = obj.primary_image
        if image:
            return image.url
        return None


class ProductDetailSerializer(ProductListSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    specifications = ProductSpecificationSerializer(many=True, read_only=True)
    description = serializers.CharField()
    material = serializers.CharField()
    dimensions = serializers.CharField()
    finish = serializers.CharField()
    video_url = serializers.CharField()
    video_file_url = serializers.SerializerMethodField()

    def get_video_file_url(self, obj):
        return obj.video.url if obj.video else None
    seo_title = serializers.CharField()
    seo_description = serializers.CharField()

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "description", "material", "dimensions", "finish", "video_url", "video_file_url", "weight_kg",
            "images", "variants", "specifications", "seo_title", "seo_description", "updated_at",
        ]


class ProductWriteSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    specifications = ProductSpecificationSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = "__all__"
        read_only_fields = ["slug", "view_count", "created_at", "updated_at", "published_at", "images", "variants", "specifications"]


class CategoryWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"
        read_only_fields = ["slug", "created_at", "updated_at"]

    def validate_parent(self, parent):
        ancestor = parent
        while ancestor is not None:
            if self.instance and ancestor.pk == self.instance.pk:
                raise serializers.ValidationError("Choose a parent outside this category's descendants.")
            ancestor = ancestor.parent
        return parent


class BrandWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = "__all__"
        read_only_fields = ["slug"]


class ImageWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "product", "image", "alt_text", "sort_order", "is_primary"]


class VariantWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = "__all__"


class SpecificationWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductSpecification
        fields = "__all__"


class CollectionSerializer(serializers.ModelSerializer):
    products = serializers.PrimaryKeyRelatedField(many=True, queryset=Product.objects.all(), required=False)

    def to_internal_value(self, data):
        if hasattr(data, "getlist") and data.getlist("products") == [""]:
            data = data.copy()
            data.setlist("products", [])
        return super().to_internal_value(data)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        view = self.context.get("view")
        if view and not view.is_admin_request():
            data["products"] = [product.pk for product in instance.products.all() if product.status == "published"]
        return data

    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = "__all__"
        read_only_fields = ["slug"]

    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return None
