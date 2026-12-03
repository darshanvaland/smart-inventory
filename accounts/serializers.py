from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from accounts.models import Address, User


class UserSerializer(serializers.ModelSerializer):
    is_vendor = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'phone', 'avatar',
                  'role', 'is_vendor', 'date_joined')
        read_only_fields = ('id', 'role', 'date_joined')


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'first_name', 'last_name', 'phone')

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ('id', 'full_name', 'phone', 'address_type', 'line1', 'line2', 'landmark',
                  'city', 'state', 'postal_code', 'country', 'is_default', 'created_at')
        read_only_fields = ('id', 'created_at')
