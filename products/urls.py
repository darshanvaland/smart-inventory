from django.urls import include, path
from rest_framework.routers import DefaultRouter

from products import views

router = DefaultRouter()
router.register('categories', views.CategoryViewSet, basename='category')
router.register('products', views.ProductViewSet, basename='product')
router.register('my-products', views.VendorProductViewSet, basename='vendor-product')
router.register('reviews', views.ReviewViewSet, basename='review')

app_name = 'products_api'

urlpatterns = [
    path('', include(router.urls)),
]
