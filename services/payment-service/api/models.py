"""
Payment Service — Models.
Trạng thái thanh toán: Pending → Success / Failed.
"""
from django.db import models


class Payment(models.Model):
    """Thanh toán cho đơn hàng."""
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
    )
    METHOD_CHOICES = (
        ('cod', 'Cash on Delivery'),
        ('bank', 'Bank Transfer'),
        ('card', 'Credit/Debit Card'),
        ('momo', 'MoMo'),
        ('zalopay', 'ZaloPay'),
    )

    order_id = models.IntegerField(unique=True)
    amount = models.FloatField()
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='cod')
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payment'

    def __str__(self):
        return f"Payment #{self.id} for Order #{self.order_id} - {self.status}"
