"""
Order lifecycle business logic: placing orders, status transitions / tracking,
customer self-service cancellation, and the return workflow (request, approve,
reject, pickup, refund, and customer-side return cancellation).

Views and admin actions should only ever call into this module - never mutate
Order/OrderItem/ReturnRequest fields directly - so stock and history stay consistent.
"""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from inventory import services as inventory_services
from orders.models import Order, OrderItem, OrderStatusHistory, ReturnRequest

ORDER_STATUS_TRANSITIONS = {
    Order.Status.PENDING: {Order.Status.CONFIRMED, Order.Status.CANCELLED},
    Order.Status.CONFIRMED: {Order.Status.PROCESSING, Order.Status.CANCELLED},
    Order.Status.PROCESSING: {Order.Status.SHIPPED, Order.Status.CANCELLED},
    Order.Status.SHIPPED: {Order.Status.OUT_FOR_DELIVERY},
    Order.Status.OUT_FOR_DELIVERY: {Order.Status.DELIVERED},
    Order.Status.DELIVERED: set(),
    Order.Status.CANCELLED: set(),
    Order.Status.RETURNED: set(),
}


def calculate_totals(cart):
    subtotal = cart.subtotal
    shipping_charge = Decimal('0.00') if subtotal >= settings.FREE_SHIPPING_THRESHOLD else Decimal(str(settings.DEFAULT_SHIPPING_CHARGE))
    tax_amount = (subtotal * Decimal(str(settings.TAX_PERCENT)) / Decimal('100')).quantize(Decimal('0.01'))
    total = subtotal + shipping_charge + tax_amount
    return {
        'subtotal': subtotal,
        'shipping_charge': shipping_charge,
        'tax_amount': tax_amount,
        'total': total,
    }


@transaction.atomic
def place_order(user, cart, shipping_address, billing_address=None, payment_method=Order.PaymentMethod.COD,
                 customer_note=''):
    if not cart.items.exists():
        raise ValidationError('Your cart is empty.')

    for cart_item in cart.items.select_related('product', 'variant'):
        available = cart_item.variant.stock_quantity if cart_item.variant_id else cart_item.product.stock_quantity
        track = cart_item.product.track_inventory
        if track and available < cart_item.quantity:
            raise ValidationError(f'Only {available} unit(s) of "{cart_item.product.name}" left in stock.')

    totals = calculate_totals(cart)
    order = Order.objects.create(
        user=user,
        shipping_address=shipping_address,
        billing_address=billing_address or shipping_address,
        payment_method=payment_method,
        customer_note=customer_note,
        **totals,
    )

    for cart_item in cart.items.select_related('product', 'variant', 'product__shop'):
        OrderItem.objects.create(
            order=order,
            product=cart_item.product,
            variant=cart_item.variant,
            shop=cart_item.product.shop,
            product_name=cart_item.product.name,
            product_sku=cart_item.variant.sku if cart_item.variant_id else cart_item.product.sku,
            unit_price=cart_item.unit_price,
            quantity=cart_item.quantity,
            total_price=cart_item.line_total,
        )
        if cart_item.product.track_inventory:
            inventory_services.deduct_for_sale(
                cart_item.product, cart_item.variant, cart_item.quantity, order.order_number, user=user,
            )
        cart_item.product.total_sold = cart_item.product.total_sold + cart_item.quantity
        cart_item.product.save(update_fields=['total_sold'])

    OrderStatusHistory.objects.create(order=order, status=Order.Status.PENDING, note='Order placed', changed_by=user)
    cart.items.all().delete()
    return order


@transaction.atomic
def transition_order_status(order, new_status, note='', changed_by=None):
    allowed = ORDER_STATUS_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise ValidationError(f'Cannot move order from "{order.status}" to "{new_status}".')

    order.status = new_status
    if new_status == Order.Status.DELIVERED:
        order.delivered_at = timezone.now()
    order.save()
    OrderStatusHistory.objects.create(order=order, status=new_status, note=note, changed_by=changed_by)
    return order


@transaction.atomic
def cancel_order(order, reason='', cancelled_by=None):
    if not order.is_cancellable:
        raise ValidationError('This order can no longer be cancelled.')

    for item in order.items.filter(status=OrderItem.ItemStatus.ACTIVE):
        _restock_item(item, order.order_number, cancelled_by)
        item.status = OrderItem.ItemStatus.CANCELLED
        item.save(update_fields=['status'])

    order.status = Order.Status.CANCELLED
    order.cancellation_reason = reason
    order.cancelled_at = timezone.now()
    order.save(update_fields=['status', 'cancellation_reason', 'cancelled_at', 'updated_at'])
    OrderStatusHistory.objects.create(
        order=order, status=Order.Status.CANCELLED, note=reason or 'Cancelled by customer', changed_by=cancelled_by,
    )
    return order


@transaction.atomic
def cancel_order_item(order_item, reason='', cancelled_by=None):
    order = order_item.order
    if not order.is_cancellable:
        raise ValidationError('This order can no longer be modified.')
    if order_item.status != OrderItem.ItemStatus.ACTIVE:
        raise ValidationError('This item is not active.')

    _restock_item(order_item, order.order_number, cancelled_by)
    order_item.status = OrderItem.ItemStatus.CANCELLED
    order_item.save(update_fields=['status'])
    OrderStatusHistory.objects.create(
        order=order, status=order.status, note=f'Item cancelled: {order_item.product_name} ({reason})',
        changed_by=cancelled_by,
    )

    if not order.items.filter(status=OrderItem.ItemStatus.ACTIVE).exists():
        order.status = Order.Status.CANCELLED
        order.cancellation_reason = reason
        order.cancelled_at = timezone.now()
        order.save(update_fields=['status', 'cancellation_reason', 'cancelled_at', 'updated_at'])
        OrderStatusHistory.objects.create(
            order=order, status=Order.Status.CANCELLED, note='All items cancelled', changed_by=cancelled_by,
        )
    return order_item


def _restock_item(order_item, reference, user):
    if order_item.product.track_inventory:
        inventory_services.restock_for_cancellation(
            order_item.product, order_item.variant, order_item.quantity, reference, user=user,
        )


# ---------------------------------------------------------------------------
# Returns
# ---------------------------------------------------------------------------

@transaction.atomic
def request_return(order_item, reason, description='', requested_by=None):
    if not order_item.is_returnable:
        raise ValidationError('This item is not eligible for return.')

    return_request = ReturnRequest.objects.create(
        order_item=order_item, reason=reason, description=description,
    )
    order_item.status = OrderItem.ItemStatus.RETURN_REQUESTED
    order_item.save(update_fields=['status'])
    OrderStatusHistory.objects.create(
        order=order_item.order, status=order_item.order.status,
        note=f'Return requested for {order_item.product_name}', changed_by=requested_by,
    )
    return return_request


def approve_return(return_request, admin_note='', refund_amount=None):
    if return_request.status != ReturnRequest.Status.REQUESTED:
        raise ValidationError('Only pending return requests can be approved.')
    return_request.status = ReturnRequest.Status.APPROVED
    return_request.admin_note = admin_note
    return_request.refund_amount = refund_amount or return_request.order_item.total_price
    return_request.save(update_fields=['status', 'admin_note', 'refund_amount'])
    return return_request


def reject_return(return_request, admin_note=''):
    if return_request.status != ReturnRequest.Status.REQUESTED:
        raise ValidationError('Only pending return requests can be rejected.')
    return_request.status = ReturnRequest.Status.REJECTED
    return_request.admin_note = admin_note
    return_request.resolved_at = timezone.now()
    return_request.save(update_fields=['status', 'admin_note', 'resolved_at'])

    order_item = return_request.order_item
    order_item.status = OrderItem.ItemStatus.ACTIVE
    order_item.save(update_fields=['status'])
    return return_request


def schedule_pickup(return_request):
    if return_request.status != ReturnRequest.Status.APPROVED:
        raise ValidationError('Only approved returns can be scheduled for pickup.')
    return_request.status = ReturnRequest.Status.PICKUP_SCHEDULED
    return_request.save(update_fields=['status'])
    return return_request


def mark_picked_up(return_request):
    if return_request.status != ReturnRequest.Status.PICKUP_SCHEDULED:
        raise ValidationError('Return item has not been scheduled for pickup yet.')
    return_request.status = ReturnRequest.Status.PICKED_UP
    return_request.save(update_fields=['status'])
    return return_request


@transaction.atomic
def mark_refunded(return_request, processed_by=None):
    if return_request.status != ReturnRequest.Status.PICKED_UP:
        raise ValidationError('Item must be picked up before it can be refunded.')

    return_request.status = ReturnRequest.Status.REFUNDED
    return_request.resolved_at = timezone.now()
    return_request.save(update_fields=['status', 'resolved_at'])

    order_item = return_request.order_item
    order_item.status = OrderItem.ItemStatus.RETURNED
    order_item.save(update_fields=['status'])

    _restock_item(order_item, order_item.order.order_number, processed_by)

    order = order_item.order
    if not order.items.exclude(status=OrderItem.ItemStatus.RETURNED).exists():
        order.status = Order.Status.RETURNED
    order.payment_status = Order.PaymentStatus.PARTIALLY_REFUNDED
    if order.items.filter(status=OrderItem.ItemStatus.RETURNED).count() == order.items.count():
        order.payment_status = Order.PaymentStatus.REFUNDED
    order.save(update_fields=['status', 'payment_status', 'updated_at'])

    OrderStatusHistory.objects.create(
        order=order, status=order.status, note=f'Refunded for {order_item.product_name}', changed_by=processed_by,
    )
    return return_request


@transaction.atomic
def cancel_return_request(return_request, cancelled_by=None):
    """Customer backs out of their own return request before pickup/refund."""
    if not return_request.is_cancellable_by_customer:
        raise ValidationError('This return request can no longer be cancelled.')

    return_request.status = ReturnRequest.Status.CANCELLED
    return_request.resolved_at = timezone.now()
    return_request.save(update_fields=['status', 'resolved_at'])

    order_item = return_request.order_item
    order_item.status = OrderItem.ItemStatus.ACTIVE
    order_item.save(update_fields=['status'])

    OrderStatusHistory.objects.create(
        order=order_item.order, status=order_item.order.status,
        note=f'Return request cancelled by customer for {order_item.product_name}', changed_by=cancelled_by,
    )
    return return_request
