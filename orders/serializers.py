from rest_framework import serializers

from accounts.models import Address
from orders.models import Order, OrderItem, OrderStatusHistory, ReturnRequest


class ReturnRequestSerializer(serializers.ModelSerializer):
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_cancellable_by_customer = serializers.BooleanField(read_only=True)

    class Meta:
        model = ReturnRequest
        fields = ('id', 'reason', 'reason_display', 'description', 'status', 'status_display',
                   'refund_amount', 'admin_note', 'is_cancellable_by_customer', 'requested_at', 'resolved_at')
        read_only_fields = ('id', 'status', 'refund_amount', 'admin_note', 'requested_at', 'resolved_at')


class OrderItemSerializer(serializers.ModelSerializer):
    product_slug = serializers.CharField(source='product.slug', read_only=True)
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_returnable = serializers.BooleanField(read_only=True)
    return_request = ReturnRequestSerializer(read_only=True)

    class Meta:
        model = OrderItem
        fields = ('id', 'product', 'product_slug', 'shop_name', 'product_name', 'product_sku',
                   'unit_price', 'quantity', 'total_price', 'status', 'status_display',
                   'is_returnable', 'return_request')


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ('status', 'status_display', 'note', 'created_at')


class OrderListSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    item_count = serializers.IntegerField(source='items.count', read_only=True)

    class Meta:
        model = Order
        fields = ('order_number', 'status', 'status_display', 'payment_method', 'payment_status',
                   'total', 'item_count', 'placed_at')


class OrderDetailSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    is_cancellable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Order
        fields = ('order_number', 'status', 'status_display', 'payment_method', 'payment_status',
                   'subtotal', 'discount_amount', 'shipping_charge', 'tax_amount', 'total',
                   'customer_note', 'cancellation_reason', 'cancelled_at', 'delivered_at',
                   'is_cancellable', 'items', 'status_history', 'placed_at', 'updated_at')


class CheckoutSerializer(serializers.Serializer):
    shipping_address_id = serializers.PrimaryKeyRelatedField(queryset=Address.objects.all(), source='shipping_address')
    billing_address_id = serializers.PrimaryKeyRelatedField(
        queryset=Address.objects.all(), source='billing_address', required=False, allow_null=True,
    )
    payment_method = serializers.ChoiceField(choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.COD)
    customer_note = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate(self, attrs):
        user = self.context['request'].user
        if attrs['shipping_address'].user_id != user.id:
            raise serializers.ValidationError('Invalid shipping address.')
        if attrs.get('billing_address') and attrs['billing_address'].user_id != user.id:
            raise serializers.ValidationError('Invalid billing address.')
        return attrs


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)


class RequestReturnSerializer(serializers.Serializer):
    reason = serializers.ChoiceField(choices=ReturnRequest.Reason.choices)
    description = serializers.CharField(required=False, allow_blank=True)
