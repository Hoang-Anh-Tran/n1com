"""Payment Service — URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('pay', views.pay, name='payment-pay'),
    path('status', views.payment_status, name='payment-status'),
]
