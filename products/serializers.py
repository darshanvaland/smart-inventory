from rest_framework import serializers

from products.models import Category, Product, ProductImage, ProductVariant, Review


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(source='active_product_count', read_only=True)

    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'parent', 'image', 'description', 'is_active',
                  'display_order', 'product_count')


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ('id', 'image', 'alt_text', 'is_primary', 'display_order')


class ProductVariantSerializer(serializers.ModelSerializer):
    effective_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = ProductVariant
        fields = ('id', 'name', 'sku', 'price_override', 'effective_price', 'stock_quantity', 'is_active')


class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Review
        fields = ('id', 'user', 'rating', 'title', 'comment', 'is_verified_purchase', 'created_at')
        read_only_fields = ('id', 'user', 'is_verified_purchase', 'created_at')


class ProductListSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    primary_image = serializers.SerializerMethodField()
    discount_percent = serializers.IntegerField(read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = ('id', 'name', 'slug', 'sku', 'shop_name', 'category_name', 'price', 'compare_at_price',
                   'discount_percent', 'primary_image', 'is_in_stock', 'is_featured', 'rating_avg', 'rating_count')

    def get_primary_image(self, obj):
        img = obj.primary_image
        return img.image.url if img else None


class ProductDetailSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    shop_slug = serializers.CharField(source='shop.slug', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)
    meta_title = serializers.CharField(read_only=True)
    meta_description = serializers.CharField(read_only=True)

    class Meta:
        model = Product
        fields = ('id', 'name', 'slug', 'sku', 'shop_name', 'shop_slug', 'category', 'category_name',
                   'short_description', 'description', 'price', 'compare_at_price', 'discount_percent',
                   'stock_quantity', 'is_in_stock', 'is_featured', 'rating_avg', 'rating_count',
                   'images', 'variants', 'reviews', 'meta_title', 'meta_description', 'created_at')


class VendorProductSerializer(serializers.ModelSerializer):
    """Used by shop owners to manage their own catalog."""

    class Meta:
        model = Product
        fields = ('id', 'category', 'name', 'slug', 'sku', 'short_description', 'description',
                   'price', 'compare_at_price', 'cost_price', 'stock_quantity', 'low_stock_threshold',
                   'track_inventory', 'weight_grams', 'status', 'is_active', 'is_featured',
                   'meta_title', 'meta_description', 'meta_keywords', 'created_at', 'updated_at')
        read_only_fields = ('id', 'slug', 'created_at', 'updated_at')
