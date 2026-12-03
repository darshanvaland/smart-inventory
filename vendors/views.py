from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import permissions, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from vendors import services
from vendors.models import Shop
from vendors.serializers import ShopPublicSerializer, ShopRegistrationSerializer, ShopSerializer


class ShopPublicViewSet(viewsets.ReadOnlyModelViewSet):
    """Public storefront listing of approved shops."""
    queryset = Shop.objects.filter(status=Shop.Status.APPROVED, is_active=True)
    serializer_class = ShopPublicSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'
    filterset_fields = ['city', 'state']
    search_fields = ['name', 'city']


class MyShopView(APIView):
    """Shop owner's self-service dashboard: register a shop, then view/update it."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not hasattr(request.user, 'shop'):
            return Response({'detail': 'You have not registered a shop yet.'}, status=404)
        return Response(ShopSerializer(request.user.shop).data)

    def post(self, request):
        serializer = ShopRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shop = services.register_shop(request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise ValidationError(exc.message)
        return Response(ShopSerializer(shop).data, status=201)

    def patch(self, request):
        if not hasattr(request.user, 'shop'):
            return Response({'detail': 'You have not registered a shop yet.'}, status=404)
        serializer = ShopRegistrationSerializer(request.user.shop, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ShopSerializer(request.user.shop).data)
