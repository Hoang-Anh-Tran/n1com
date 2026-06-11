"""
Order Service — Models.
Quản lý đơn hàng. Workflow: Tạo order → gọi payment → gọi shipping.
"""
from django.db import models


class Order(models.Model):
    """Đơn hàng."""
    STATUS_CHOICES = (
        ('pending', 'Đang chờ'),
        ('confirmed', 'Đã xác nhận'),
        ('paid', 'Đã thanh toán'),
        ('shipping', 'Đang giao'),
        ('delivered', 'Đã giao'),
        ('cancelled', 'Đã hủy'),
    )

    user_id = models.IntegerField()
    total_price = models.FloatField()
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending')
    shipping_address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']

    def __str__(self):
        return f"Order #{self.id} - {self.status}"


class OrderItem(models.Model):
    """Chi tiết đơn hàng."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product_id = models.CharField(max_length=50)
    product_name = models.CharField(max_length=255, default='')
    price = models.FloatField()
    quantity = models.IntegerField()

    class Meta:
        db_table = 'order_item'

    def __str__(self):
        return f"{self.product_name} x{self.quantity}"

    @property
    def subtotal(self):
        return self.price * self.quantity
