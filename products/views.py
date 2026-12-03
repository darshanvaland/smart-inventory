from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from products.models import Category, Product, Review
from products.serializers import (
    CategorySerializer, ProductDetailSerializer, ProductListSerializer,
    ReviewSerializer, VendorProductSerializer,
)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'
    filterset_fields = ['parent']
    search_fields = ['name']


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Public storefront catalog - published & active products only."""
    queryset = Product.objects.filter(status=Product.Status.PUBLISHED, is_active=True).select_related('shop', 'category')
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'
    filterset_fields = ['category__slug', 'shop__slug', 'is_featured']
    search_fields = ['name', 'sku', 'description']
    ordering_fields = ['price', 'created_at', 'rating_avg', 'total_sold']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        return ProductListSerializer


class VendorProductViewSet(viewsets.ModelViewSet):
    """Shop owners manage their own catalog here. Requires an approved shop."""
    serializer_class = VendorProductSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'slug'
    filterset_fields = ['status', 'is_active', 'category']
    search_fields = ['name', 'sku']

    def get_queryset(self):
        if not hasattr(self.request.user, 'shop'):
            return Product.objects.none()
        return Product.objects.filter(shop=self.request.user.shop)

    def perform_create(self, serializer):
        shop = getattr(self.request.user, 'shop', None)
        if shop is None or not shop.can_sell:
            raise PermissionDenied('Your shop must be approved before you can list products.')
        serializer.save(shop=shop)


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ['product', 'rating']

    def get_queryset(self):
        return Review.objects.filter(is_approved=True)

    def perform_create(self, serializer):
        product_id = self.request.data.get('product')
        has_purchased = self.request.user.orders.filter(
            items__product_id=product_id, items__status__in=['active', 'returned'],
        ).exists()
        serializer.save(user=self.request.user, product_id=product_id, is_verified_purchase=has_purchased)
