"""User Service — Serializers."""
from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer cho đăng ký user mới."""
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'phone', 'role']
        read_only_fields = ['id']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            phone=validated_data.get('phone', ''),
            role=validated_data.get('role', 'customer'),
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    """Serializer cho hiển thị thông tin user."""

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role', 'phone', 'address',
                  'segment', 'total_spent', 'order_count', 'date_joined',
                  'last_login', 'is_active']
        read_only_fields = ['id', 'date_joined', 'last_login']


class LoginSerializer(serializers.Serializer):
    """Serializer cho đăng nhập."""
    username = serializers.CharField()
    password = serializers.CharField()
