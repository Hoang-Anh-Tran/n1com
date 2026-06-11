"""
Shipping Service — Models.
Trạng thái giao hàng: Processing → Shipping → Delivered.
"""
import uuid
from django.db import models


class Shipment(models.Model):
    """Thông tin giao hàng."""
    STATUS_CHOICES = (
        ('processing', 'Processing'),
        ('shipping', 'Shipping'),
        ('delivered', 'Delivered'),
        ('returned', 'Returned'),
    )

    order_id = models.IntegerField(unique=True)
    address = models.TextField()
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='processing')
    tracking_number = models.CharField(max_length=50, unique=True, blank=True)
    carrier = models.CharField(max_length=100, default='Giao Hàng Nhanh')
    estimated_delivery = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'shipment'

    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = f"SHIP-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Shipment #{self.tracking_number} - {self.status}"
