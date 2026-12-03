from django.contrib.sitemaps import Sitemap

from products.models import Category, Product
from vendors.models import Shop


class ProductSitemap(Sitemap):
    changefreq = 'daily'
    priority = 0.8

    def items(self):
        return Product.objects.filter(status=Product.Status.PUBLISHED, is_active=True)

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return f'/products/{obj.slug}/'


class CategorySitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Category.objects.filter(is_active=True)

    def location(self, obj):
        return f'/categories/{obj.slug}/'


class ShopSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.5

    def items(self):
        return Shop.objects.filter(status=Shop.Status.APPROVED, is_active=True)

    def location(self, obj):
        return f'/shop/{obj.slug}/'
