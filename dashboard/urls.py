from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard_home'),
    path('vendors/', views.vendor_list, name='vendor_list'),
    path('products/', views.product_list, name='product_list'),
]