"""User Service — Legacy Compatibility URLs (staff)."""
from django.urls import path
from . import views_compat

urlpatterns = [
    path('login', views_compat.legacy_staff_login, name='compat-staff-login'),
]
