from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from cart import services as cart_services
from orders import services
from orders.models import Order, OrderItem
from orders.serializers import (
    CheckoutSerializer, OrderDetailSerializer, OrderListSerializer,
    OrderStatusHistorySerializer, ReasonSerializer, RequestReturnSerializer,
)


class CheckoutView(APIView):
    """Places an order from the current user's cart."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = CheckoutSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        cart = cart_services.get_or_create_cart(request)
        try:
            order = services.place_order(request.user, cart, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message)
        return Response(OrderDetailSerializer(order).data, status=201)


class OrderListView(generics.ListAPIView):
    serializer_class = OrderListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


class OrderDetailView(generics.RetrieveAPIView):
    serializer_class = OrderDetailSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'order_number'

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


class OrderTrackingView(APIView):
    """Dedicated tracking-timeline endpoint for an order."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number, user=request.user)
        return Response({
            'order_number': order.order_number,
            'status': order.status,
            'status_display': order.get_status_display(),
            'timeline': OrderStatusHistorySerializer(order.status_history.all(), many=True).data,
        })


class CancelOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number, user=request.user)
        serializer = ReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            services.cancel_order(order, reason=serializer.validated_data.get('reason', ''), cancelled_by=request.user)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message)
        return Response(OrderDetailSerializer(order).data)


class CancelOrderItemView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_number, item_id):
        order_item = get_object_or_404(OrderItem, pk=item_id, order__order_number=order_number, order__user=request.user)
        serializer = ReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            services.cancel_order_item(order_item, reason=serializer.validated_data.get('reason', ''), cancelled_by=request.user)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message)
        return Response(OrderDetailSerializer(order_item.order).data)


class RequestReturnView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_number, item_id):
        order_item = get_object_or_404(OrderItem, pk=item_id, order__order_number=order_number, order__user=request.user)
        serializer = RequestReturnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            services.request_return(order_item, requested_by=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message)
        return Response(OrderDetailSerializer(order_item.order).data, status=201)


class CancelReturnView(APIView):
    """Customer cancels their own pending/approved return request."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, order_number, item_id):
        order_item = get_object_or_404(
            OrderItem, pk=item_id, order__order_number=order_number, order__user=request.user,
        )
        try:
            rr = order_item.return_request
        except OrderItem.return_request.RelatedObjectDoesNotExist:
            return Response({'detail': 'No return request found for this item.'}, status=404)
        try:
            services.cancel_return_request(rr, cancelled_by=request.user)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message)
        return Response(OrderDetailSerializer(order_item.order).data)
