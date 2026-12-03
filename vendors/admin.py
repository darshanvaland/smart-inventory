from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from unfold.admin import ModelAdmin

from vendors.models import Shop
from vendors import services


STATUS_COLORS = {
    Shop.Status.PENDING: '#f59e0b',
    Shop.Status.APPROVED: '#16a34a',
    Shop.Status.REJECTED: '#dc2626',
    Shop.Status.SUSPENDED: '#6b7280',
}


@admin.register(Shop)
class ShopAdmin(ModelAdmin):
    list_display = ('name', 'owner', 'status_badge', 'city', 'commission_rate', 'product_count', 'applied_at')
    list_filter = ('status', 'is_active', 'state')
    search_fields = ('name', 'owner__username', 'owner__email', 'support_email', 'gst_number')
    readonly_fields = ('applied_at', 'approved_at', 'updated_at', 'slug')
    autocomplete_fields = ('owner',)
    actions = ['approve_shops', 'reject_shops', 'suspend_shops']

    fieldsets = (
        ('Shop', {'fields': ('owner', 'name', 'slug', 'logo', 'banner', 'description')}),
        ('Contact', {'fields': ('support_email', 'support_phone', 'gst_number', 'pan_number')}),
        ('Address', {'fields': ('address_line', 'city', 'state', 'postal_code')}),
        ('Status', {'fields': ('status', 'is_active', 'commission_rate', 'rejection_reason',
                                'applied_at', 'approved_at', 'updated_at')}),
        ('SEO', {'classes': ('collapse',), 'fields': ('meta_title', 'meta_description', 'meta_keywords')}),
    )

    @admin.display(description='Status')
    def status_badge(self, obj):
        color = STATUS_COLORS.get(obj.status, '#6b7280')
        return format_html(
            '<span style="padding:2px 10px;border-radius:9999px;font-size:11px;font-weight:600;'
            'color:#fff;background:{}">{}</span>', color, obj.get_status_display(),
        )

    @admin.display(description='Products')
    def product_count(self, obj):
        return obj.products.count()

    @admin.action(description='Approve selected shops')
    def approve_shops(self, request, queryset):
        count = 0
        for shop in queryset.exclude(status=Shop.Status.APPROVED):
            services.approve_shop(shop, reviewed_by=request.user)
            count += 1
        self.message_user(request, f'{count} shop(s) approved.')

    @admin.action(description='Reject selected shops')
    def reject_shops(self, request, queryset):
        count = queryset.exclude(status=Shop.Status.REJECTED).update(
            status=Shop.Status.REJECTED, rejection_reason='Rejected by admin', is_active=False,
        )
        self.message_user(request, f'{count} shop(s) rejected.')

    @admin.action(description='Suspend selected shops')
    def suspend_shops(self, request, queryset):
        count = queryset.update(status=Shop.Status.SUSPENDED, is_active=False)
        self.message_user(request, f'{count} shop(s) suspended.')
