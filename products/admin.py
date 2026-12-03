from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from products.models import Category, Product, ProductImage, ProductVariant, Review


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ('name', 'parent', 'is_active', 'display_order', 'active_product_count', 'thumb')
    list_filter = ('is_active', 'parent')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('display_order', 'name')

    fieldsets = (
        ('Category', {'fields': ('name', 'slug', 'parent', 'image', 'description', 'is_active', 'display_order')}),
        ('SEO', {'classes': ('collapse',), 'fields': ('meta_title', 'meta_description', 'meta_keywords')}),
    )

    @admin.display(description='Image')
    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:32px;width:32px;object-fit:cover;border-radius:6px" />', obj.image.url)
        return '-'


class ProductImageInline(TabularInline):
    model = ProductImage
    extra = 1
    fields = ('image', 'alt_text', 'is_primary', 'display_order')


class ProductVariantInline(TabularInline):
    model = ProductVariant
    extra = 0
    fields = ('name', 'sku', 'price_override', 'stock_quantity', 'is_active')


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    list_display = ('thumb', 'name', 'shop', 'category', 'price', 'stock_badge', 'status', 'is_featured', 'rating_avg')
    list_filter = ('status', 'is_active', 'is_featured', 'category', 'shop')
    search_fields = ('name', 'sku', 'shop__name')
    autocomplete_fields = ('shop', 'category')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('total_sold', 'rating_avg', 'rating_count', 'created_at', 'updated_at')
    inlines = [ProductImageInline, ProductVariantInline]

    fieldsets = (
        ('Basics', {'fields': ('shop', 'category', 'name', 'slug', 'sku', 'short_description', 'description')}),
        ('Pricing', {'fields': ('price', 'compare_at_price', 'cost_price')}),
        ('Inventory', {'fields': ('track_inventory', 'stock_quantity', 'low_stock_threshold', 'weight_grams')}),
        ('Visibility', {'fields': ('status', 'is_active', 'is_featured')}),
        ('Stats', {'classes': ('collapse',), 'fields': ('total_sold', 'rating_avg', 'rating_count', 'created_at', 'updated_at')}),
        ('SEO', {'classes': ('collapse',), 'fields': ('meta_title', 'meta_description', 'meta_keywords')}),
    )

    @admin.display(description='')
    def thumb(self, obj):
        img = obj.primary_image
        if img:
            return format_html('<img src="{}" style="height:36px;width:36px;object-fit:cover;border-radius:6px" />', img.image.url)
        return '-'

    @admin.display(description='Stock')
    def stock_badge(self, obj):
        if not obj.track_inventory:
            return 'Not tracked'
        color = '#dc2626' if obj.stock_quantity == 0 else ('#f59e0b' if obj.is_low_stock else '#16a34a')
        return format_html('<b style="color:{}">{}</b>', color, obj.stock_quantity)


@admin.register(ProductVariant)
class ProductVariantAdmin(ModelAdmin):
    list_display = ('product', 'name', 'sku', 'effective_price', 'stock_quantity', 'is_active')
    search_fields = ('product__name', 'name', 'sku')
    autocomplete_fields = ('product',)


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = ('product', 'user', 'rating', 'is_verified_purchase', 'is_approved', 'created_at')
    list_filter = ('rating', 'is_approved', 'is_verified_purchase')
    search_fields = ('product__name', 'user__username', 'comment')
    autocomplete_fields = ('product', 'user')
