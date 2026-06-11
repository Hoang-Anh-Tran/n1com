"""Cart Service — URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('add', views.add_to_cart, name='cart-add'),
    path('', views.get_cart, name='cart-get'),
    path('update', views.update_cart_item, name='cart-update'),
    path('remove', views.remove_from_cart, name='cart-remove'),
]
