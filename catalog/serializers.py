from rest_framework import serializers

from catalog.models import Category, Product, ProductImage


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["name", "slug", "description"]


class ProductImageSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ["url", "alt_text", "is_primary"]

    def get_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url


class ProductSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name")
    category_slug = serializers.CharField(source="category.slug")
    availability_label = serializers.CharField(source="get_availability_display")
    images = ProductImageSerializer(many=True, read_only=True)
    related = serializers.SlugRelatedField(many=True, read_only=True, slug_field="slug")

    class Meta:
        model = Product
        fields = [
            "slug", "name", "sku", "category", "category_slug", "short_description", "description",
            "specifications", "purchase_mode", "base_price", "discount_price", "gst_rate", "stock",
            "availability", "availability_label", "delivery_estimate", "warranty", "is_featured",
            "images", "related",
        ]
