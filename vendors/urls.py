from django.urls import include, path
from rest_framework.routers import DefaultRouter

from vendors import views

router = DefaultRouter()
router.register('shops', views.ShopPublicViewSet, basename='shop')

app_name = 'vendors'

urlpatterns = [
    path('my-shop/', views.MyShopView.as_view(), name='my-shop'),
    path('', include(router.urls)),
]
