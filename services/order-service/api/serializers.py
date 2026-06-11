"""Order Service — Serializers."""
from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.FloatField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product_id', 'product_name', 'price', 'quantity', 'subtotal']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'user_id', 'total_price', 'status', 'shipping_address',
                  'items', 'created_at', 'updated_at']


class CreateOrderSerializer(serializers.Serializer):
    """Tạo order từ cart data."""
    user_id = serializers.IntegerField()
    shipping_address = serializers.CharField()
    items = serializers.ListField(child=serializers.DictField())
