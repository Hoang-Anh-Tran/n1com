"""
User Service — Models.
Custom User model kế thừa AbstractUser với RBAC (admin/staff/customer).
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User model với role-based access control."""

    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('staff', 'Staff'),
        ('customer', 'Customer'),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    segment = models.CharField(max_length=50, default='Mới')
    total_spent = models.FloatField(default=0)
    order_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'user'

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_staff_role(self):
        return self.role == 'staff'

    @property
    def is_customer(self):
        return self.role == 'customer'
