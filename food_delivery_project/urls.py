"""
URL configuration for food_delivery_project.
"""
from django.contrib import admin
from django.urls import path, include
from django.views.static import serve
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('Backend.urls')),
    
    # Serve index.html at root
    path('', serve, {'document_root': settings.BASE_DIR / 'Frontend', 'path': 'index.html'}),
    
    # Catch-all to serve any other file from Frontend/
    path('<path:path>', serve, {'document_root': settings.BASE_DIR / 'Frontend'}),
]

