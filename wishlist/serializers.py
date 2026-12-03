from rest_framework import serializers

from products.models import Product
from wishlist.models import WishlistItem


class WishlistItemSerializer(serializers.ModelSerializer):
    product_id = serializers.PrimaryKeyRelatedField(queryset=Product.objects.filter(is_active=True), source='product', write_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    product_image = serializers.SerializerMethodField()
    is_in_stock = serializers.BooleanField(source='product.is_in_stock', read_only=True)

    class Meta:
        model = WishlistItem
        fields = ('id', 'product_id', 'product_name', 'product_slug', 'product_price',
                   'product_image', 'is_in_stock', 'created_at')

    def get_product_image(self, obj):
        img = obj.product.primary_image
        return img.image.url if img else None
