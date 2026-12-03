from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from core.sitemaps import CategorySitemap, ProductSitemap, ShopSitemap
from core.views import home, robots_txt

sitemaps = {
    'products': ProductSitemap,
    'categories': CategorySitemap,
    'shops': ShopSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),

    path('accounts/', include('accounts.site_urls')),
    path('products/', include('products.site_urls')),

    path('api/v1/accounts/', include('accounts.urls')),
    path('api/v1/vendors/', include('vendors.urls')),
    path('api/v1/', include('products.urls')),
    path('api/v1/cart/', include('cart.urls')),
    path('api/v1/wishlist/', include('wishlist.urls')),
    path('api/v1/orders/', include('orders.urls')),
    path('api-auth/', include('rest_framework.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
