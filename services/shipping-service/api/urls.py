"""Shipping Service — URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('create', views.create_shipment, name='shipping-create'),
    path('status', views.shipment_status, name='shipping-status'),
    path('<int:shipment_id>/update', views.update_shipment, name='shipping-update'),
]
