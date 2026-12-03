from rest_framework import serializers

from vendors.models import Shop


class ShopPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ('id', 'name', 'slug', 'logo', 'banner', 'description', 'city', 'state', 'status')


class ShopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ('id', 'name', 'slug', 'logo', 'banner', 'description', 'support_email', 'support_phone',
                   'gst_number', 'pan_number', 'address_line', 'city', 'state', 'postal_code',
                   'commission_rate', 'status', 'rejection_reason', 'is_active', 'applied_at', 'approved_at')
        read_only_fields = ('id', 'slug', 'commission_rate', 'status', 'rejection_reason',
                             'is_active', 'applied_at', 'approved_at')


class ShopRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ('name', 'description', 'support_email', 'support_phone', 'gst_number',
                   'pan_number', 'address_line', 'city', 'state', 'postal_code', 'logo', 'banner')
