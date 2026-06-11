"""Product Service — Legacy Compatibility URL patterns (FastAPI-style paths)."""
from django.urls import path
from . import views_compat

urlpatterns = [
    # GET /api/products/?limit=200  — List products (old format)
    path('', views_compat.legacy_list_products, name='compat-product-list'),
    # POST /api/products/ — Create product
    # Note: handled by same '' path with POST method
    
    # POST /api/products/checkout — Checkout
    path('checkout', views_compat.legacy_checkout, name='compat-checkout'),
    
    # PUT/DELETE /api/products/<product_id> — Update/Delete  
    path('<str:product_id>', views_compat.legacy_update_product, name='compat-product-update'),
]
