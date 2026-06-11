"""
Product Service — Models.
Phân loại sản phẩm: Book, Electronics, Fashion (kế thừa Product qua OneToOneField).
Database: PostgreSQL — hỗ trợ JSON tốt, phù hợp dữ liệu phức tạp.
"""
from django.db import models


class Category(models.Model):
    """Danh mục sản phẩm."""
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=10, default='📦')
    color = models.CharField(max_length=10, default='#6366f1')
    description = models.TextField(blank=True)

    class Meta:
        db_table = 'category'
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Product(models.Model):
    """Sản phẩm tổng quát."""
    name = models.CharField(max_length=255)
    price = models.FloatField()
    stock = models.IntegerField(default=0)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    rating = models.FloatField(default=0.0)
    review_count = models.IntegerField(default=0)
    tags = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'product'

    def __str__(self):
        return f"{self.name} - {self.price:,.0f} VND"


class Book(models.Model):
    """Chi tiết sản phẩm Sách."""
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='book_detail')
    author = models.CharField(max_length=255)
    publisher = models.CharField(max_length=255, blank=True)
    isbn = models.CharField(max_length=20, blank=True)
    pages = models.IntegerField(default=0)

    class Meta:
        db_table = 'book'

    def __str__(self):
        return f"Book: {self.product.name}"


class Electronics(models.Model):
    """Chi tiết sản phẩm Điện tử."""
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='electronics_detail')
    brand = models.CharField(max_length=100)
    warranty = models.IntegerField(default=12, help_text='Warranty in months')
    specifications = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'electronics'

    def __str__(self):
        return f"Electronics: {self.product.name}"


class Fashion(models.Model):
    """Chi tiết sản phẩm Thời trang."""
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='fashion_detail')
    size = models.CharField(max_length=10)
    color = models.CharField(max_length=50)
    material = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'fashion'

    def __str__(self):
        return f"Fashion: {self.product.name}"


class Review(models.Model):
    """Đánh giá sản phẩm."""
    customer_id = models.CharField(max_length=50)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews', null=True, blank=True)
    product_name = models.CharField(max_length=255)
    rating = models.IntegerField(default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'review'

    def __str__(self):
        return f"Review by {self.customer_id} - {self.rating}★"
