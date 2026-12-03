from django.contrib import admin
from django.core.exceptions import ValidationError
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from orders import services
from orders.models import Order, OrderItem, OrderStatusHistory, ReturnRequest

STATUS_COLORS = {
    Order.Status.PENDING: '#f59e0b',
    Order.Status.CONFIRMED: '#3b82f6',
    Order.Status.PROCESSING: '#8b5cf6',
    Order.Status.SHIPPED: '#06b6d4',
    Order.Status.OUT_FOR_DELIVERY: '#0ea5e9',
    Order.Status.DELIVERED: '#16a34a',
    Order.Status.CANCELLED: '#dc2626',
    Order.Status.RETURNED: '#6b7280',
}


def status_pill(status, display):
    color = STATUS_COLORS.get(status, '#6b7280')
    return format_html(
        '<span style="padding:2px 10px;border-radius:9999px;font-size:11px;font-weight:600;'
        'color:#fff;background:{}">{}</span>', color, display,
    )


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 0
    fields = ('product', 'variant', 'shop', 'product_name', 'unit_price', 'quantity', 'total_price', 'status')
    readonly_fields = ('product', 'variant', 'shop', 'product_name', 'unit_price', 'quantity', 'total_price')
    can_delete = False


class OrderStatusHistoryInline(TabularInline):
    model = OrderStatusHistory
    extra = 0
    fields = ('status', 'note', 'changed_by', 'created_at')
    readonly_fields = ('status', 'note', 'changed_by', 'created_at')
    can_delete = False
    ordering = ('created_at',)


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_display = ('order_number', 'user', 'status_badge', 'payment_method', 'payment_status', 'total', 'placed_at')
    list_filter = ('status', 'payment_status', 'payment_method', 'placed_at')
    search_fields = ('order_number', 'user__username', 'user__email')
    autocomplete_fields = ('user', 'shipping_address', 'billing_address')
    readonly_fields = ('order_number', 'placed_at', 'updated_at', 'subtotal', 'discount_amount',
                        'shipping_charge', 'tax_amount', 'total', 'cancelled_at', 'delivered_at')
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    actions = ['mark_confirmed', 'mark_processing', 'mark_shipped', 'mark_out_for_delivery',
               'mark_delivered', 'cancel_orders']

    fieldsets = (
        ('Order', {'fields': ('order_number', 'user', 'status', 'placed_at', 'updated_at')}),
        ('Delivery', {'fields': ('shipping_address', 'billing_address', 'delivered_at')}),
        ('Payment', {'fields': ('payment_method', 'payment_status')}),
        ('Amounts', {'fields': ('subtotal', 'discount_amount', 'shipping_charge', 'tax_amount', 'total')}),
        ('Notes', {'fields': ('customer_note', 'cancellation_reason', 'cancelled_at')}),
    )

    @admin.display(description='Status')
    def status_badge(self, obj):
        return status_pill(obj.status, obj.get_status_display())

    def _bulk_transition(self, request, queryset, new_status):
        ok, failed = 0, 0
        for order in queryset:
            try:
                services.transition_order_status(order, new_status, note='Updated by admin', changed_by=request.user)
                ok += 1
            except ValidationError:
                failed += 1
        self.message_user(request, f'{ok} order(s) updated. {failed} skipped (invalid transition).')

    @admin.action(description='Mark as Confirmed')
    def mark_confirmed(self, request, queryset):
        self._bulk_transition(request, queryset, Order.Status.CONFIRMED)

    @admin.action(description='Mark as Processing')
    def mark_processing(self, request, queryset):
        self._bulk_transition(request, queryset, Order.Status.PROCESSING)

    @admin.action(description='Mark as Shipped')
    def mark_shipped(self, request, queryset):
        self._bulk_transition(request, queryset, Order.Status.SHIPPED)

    @admin.action(description='Mark as Out for Delivery')
    def mark_out_for_delivery(self, request, queryset):
        self._bulk_transition(request, queryset, Order.Status.OUT_FOR_DELIVERY)

    @admin.action(description='Mark as Delivered')
    def mark_delivered(self, request, queryset):
        self._bulk_transition(request, queryset, Order.Status.DELIVERED)

    @admin.action(description='Cancel selected orders (restocks items)')
    def cancel_orders(self, request, queryset):
        ok, failed = 0, 0
        for order in queryset:
            try:
                services.cancel_order(order, reason='Cancelled by admin', cancelled_by=request.user)
                ok += 1
            except ValidationError:
                failed += 1
        self.message_user(request, f'{ok} order(s) cancelled. {failed} skipped (not cancellable).')


@admin.register(OrderItem)
class OrderItemAdmin(ModelAdmin):
    list_display = ('order', 'product_name', 'shop', 'quantity', 'total_price', 'status')
    list_filter = ('status',)
    search_fields = ('order__order_number', 'product_name', 'product_sku')
    autocomplete_fields = ('order', 'product', 'variant', 'shop')


@admin.register(ReturnRequest)
class ReturnRequestAdmin(ModelAdmin):
    list_display = ('order_item', 'order_link', 'reason', 'status_badge', 'refund_amount', 'requested_at')
    list_filter = ('status', 'reason')
    search_fields = ('order_item__product_name', 'order_item__order__order_number')
    autocomplete_fields = ('order_item',)
    readonly_fields = ('requested_at', 'resolved_at')
    actions = ['approve_returns', 'reject_returns', 'schedule_pickups', 'mark_picked_up_action', 'mark_refunded_action']

    @admin.display(description='Order')
    def order_link(self, obj):
        return obj.order_item.order.order_number

    @admin.display(description='Status')
    def status_badge(self, obj):
        colors = {
            ReturnRequest.Status.REQUESTED: '#f59e0b',
            ReturnRequest.Status.APPROVED: '#3b82f6',
            ReturnRequest.Status.REJECTED: '#dc2626',
            ReturnRequest.Status.PICKUP_SCHEDULED: '#8b5cf6',
            ReturnRequest.Status.PICKED_UP: '#06b6d4',
            ReturnRequest.Status.REFUNDED: '#16a34a',
            ReturnRequest.Status.CANCELLED: '#6b7280',
        }
        color = colors.get(obj.status, '#6b7280')
        return format_html(
            '<span style="padding:2px 10px;border-radius:9999px;font-size:11px;font-weight:600;'
            'color:#fff;background:{}">{}</span>', color, obj.get_status_display(),
        )

    def _bulk(self, request, queryset, fn, success_msg):
        ok, failed = 0, 0
        for rr in queryset:
            try:
                fn(rr)
                ok += 1
            except ValidationError:
                failed += 1
        self.message_user(request, f'{ok} {success_msg}. {failed} skipped (invalid state).')

    @admin.action(description='Approve selected return requests')
    def approve_returns(self, request, queryset):
        self._bulk(request, queryset, lambda rr: services.approve_return(rr), 'approved')

    @admin.action(description='Reject selected return requests')
    def reject_returns(self, request, queryset):
        self._bulk(request, queryset, lambda rr: services.reject_return(rr, admin_note='Rejected by admin'), 'rejected')

    @admin.action(description='Schedule pickup for selected returns')
    def schedule_pickups(self, request, queryset):
        self._bulk(request, queryset, services.schedule_pickup, 'scheduled for pickup')

    @admin.action(description='Mark selected returns as picked up')
    def mark_picked_up_action(self, request, queryset):
        self._bulk(request, queryset, services.mark_picked_up, 'marked as picked up')

    @admin.action(description='Mark selected returns as refunded (restocks items)')
    def mark_refunded_action(self, request, queryset):
        self._bulk(request, queryset, lambda rr: services.mark_refunded(rr, processed_by=request.user), 'refunded')
