from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('djoser.urls')),
    path('api/auth/', include('djoser.urls.jwt')),
    path('api/users/', include('users.urls')),
    path('api/genealogy/', include('genealogy.urls')),
    path('api/permissions/', include('permissions.urls')),
    path('api/media/', include('media_files.urls')),
    path('api/search/', include('search.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/gedcom/', include('gedcom_handler.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)