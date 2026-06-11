"""Shipping Service — Serializers."""
from rest_framework import serializers
from .models import Shipment


class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = '__all__'


class CreateShipmentSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    address = serializers.CharField()
