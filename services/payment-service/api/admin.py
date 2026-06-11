"""Payment Service — Admin."""
from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order_id', 'amount', 'status', 'method', 'transaction_id', 'created_at']
    list_filter = ['status', 'method']
