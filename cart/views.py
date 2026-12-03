from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from cart import services
from cart.serializers import AddToCartSerializer, CartSerializer, UpdateCartItemSerializer


class CartView(APIView):
    """GET view cart, POST add item, DELETE clear cart. Works for guests (session) and logged-in users."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        cart = services.get_or_create_cart(request)
        return Response(CartSerializer(cart).data)

    def post(self, request):
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = services.get_or_create_cart(request)
        services.add_item(cart, **serializer.validated_data)
        return Response(CartSerializer(cart).data, status=201)

    def delete(self, request):
        cart = services.get_or_create_cart(request)
        services.clear_cart(cart)
        return Response(CartSerializer(cart).data)


class CartItemView(APIView):
    """PATCH update quantity, DELETE remove a single line item."""
    permission_classes = [permissions.AllowAny]

    def patch(self, request, item_id):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = services.get_or_create_cart(request)
        services.set_quantity(cart, item_id, serializer.validated_data['quantity'])
        return Response(CartSerializer(cart).data)

    def delete(self, request, item_id):
        cart = services.get_or_create_cart(request)
        services.remove_item(cart, item_id)
        return Response(CartSerializer(cart).data)
