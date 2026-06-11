"""Cart Service URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

urlpatterns = [
    path('admin/', admin.site.urls),
    path('cart/', include('api.urls')),
    path('health', lambda req: JsonResponse({'status': 'ok', 'service': 'cart-service'})),
]
