"""Product Service URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

urlpatterns = [
    path('admin/', admin.site.urls),
    path('products/', include('api.urls')),
    # Compatibility routes for old frontend (FastAPI paths)
    path('api/products/', include('api.urls_compat')),
    path('health', lambda req: JsonResponse({'status': 'ok', 'service': 'product-service'})),
]
