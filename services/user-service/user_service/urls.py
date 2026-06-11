"""User Service URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('api.urls')),
    path('users/', include('api.urls_users')),
    # Compatibility routes for old frontend (FastAPI paths)
    path('api/user/', include('api.urls_compat')),
    path('api/staff/', include('api.urls_compat_staff')),
    path('health', lambda req: JsonResponse({'status': 'ok', 'service': 'user-service'})),
]
