from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework import permissions

schema_view = get_schema_view(
    openapi.Info(
        title="API hujjatlar",
        default_version='v1',
        description="Bizning API hujjatlarimiz",
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('apps.accounts.urls')),
    # Authentication uchun alohida yo‘l
    path('api/auth/', include("authentication.urls")),
    
    # Har bir app uchun alohida api/ilova_nomi/ prefiksi
    path('api/accounts/', include('apps.accounts.urls')),
    path('api/courses/', include('apps.courses.urls')),
    path('api/rooms/', include('apps.rooms.urls')),
    path('api/schedules/', include('apps.schedules.urls')),
    path('api/groups/', include('apps.groups.urls')),
    path('api/students/', include('apps.students.urls')),
    path('api/payments/', include('apps.payments.urls')),
    
    # Qo‘shimcha yo‘llar (agar kerak bo‘lsa):
    # path('api/attendance/', include('apps.attendance.urls')),
    # path('api/exams/', include('apps.exams.urls')),
    # path('api/messaging/', include('apps.messaging.urls')),
    # path('api/tasks/', include('apps.tasks.urls')),
    # path('api/settingshub/', include('apps.settingshub.urls')),
    
    path('api/stats/', include('apps.stats.urls')),
    
    # API hujjatlar uchun yo‘llar
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
