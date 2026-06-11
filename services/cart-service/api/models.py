"""
Cart Service — Models.
Lưu trữ giỏ hàng của user. Giao tiếp với product-service qua REST API.
"""
from django.db import models


class Cart(models.Model):
    """Giỏ hàng của user (user_id tham chiếu từ user-service)."""
    user_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cart'

    def __str__(self):
        return f"Cart of user {self.user_id}"


class CartItem(models.Model):
    """Sản phẩm trong giỏ hàng (product_id tham chiếu từ product-service)."""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product_id = models.IntegerField()
    product_name = models.CharField(max_length=255, default='')
    product_price = models.FloatField(default=0)
    quantity = models.IntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cart_item'
        unique_together = ('cart', 'product_id')

    def __str__(self):
        return f"{self.product_name} x{self.quantity}"

    @property
    def subtotal(self):
        return self.product_price * self.quantity
