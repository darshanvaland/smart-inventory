from django.urls import path

from . import site_views

app_name = 'products'

urlpatterns = [
    path('<slug:slug>/', site_views.product_detail, name='product_detail'),
]
