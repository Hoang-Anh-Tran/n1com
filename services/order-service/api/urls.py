"""Order Service — URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.list_orders, name='order-list'),
    path('create', views.create_order, name='order-create'),
    path('<int:order_id>/', views.order_detail, name='order-detail'),
    path('<int:order_id>/status', views.update_order_status, name='order-status'),
]
