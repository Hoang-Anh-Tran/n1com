"""Shipping Service — Admin."""
from django.contrib import admin
from .models import Shipment

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ['tracking_number', 'order_id', 'status', 'carrier', 'estimated_delivery', 'created_at']
    list_filter = ['status', 'carrier']
