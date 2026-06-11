"""User Service — Legacy Compatibility URLs (customer)."""
from django.urls import path
from . import views_compat

urlpatterns = [
    path('login', views_compat.legacy_user_login, name='compat-user-login'),
    path('register', views_compat.legacy_user_register, name='compat-user-register'),
]
