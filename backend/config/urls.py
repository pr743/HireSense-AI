
from django.contrib import admin # type: ignore
from django.urls import path, include # type: ignore

from django.conf import settings # type: ignore
from django.conf.urls.static import static # type: ignore

from drf_spectacular.views import ( # type: ignore
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    # Django Admin
    path('admin/', admin.site.urls),

    # API Schema
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),

    # Swagger UI
    path(
        'api/docs/',
        SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui',
    ),

    # ReDoc
    path(
        'api/redoc/',
        SpectacularRedocView.as_view(url_name='schema'),
        name='redoc',
    ),

    # Application APIs
    path('api/accounts/', include('apps.accounts.urls')),
    path('api/candidates/', include('apps.candidates.urls')),
    path('api/recruiters/', include('apps.recruiters.urls')),
    path('api/jobs/', include('apps.jobs.urls')),
    path('api/resumes/', include('apps.resumes.urls')),
    path('api/analysis/', include('apps.analysis.urls')),
    path('api/skill-assessments/', include('apps.skill_assessments.urls')),
    path('api/matching/', include('apps.matching.urls')),
    path('api/applications/', include('apps.applications.urls')),
    path('api/notifications/', include('apps.notifications.urls')),
    path('api/audit/', include('apps.audit.urls')),
]

# Serve uploaded media files during local development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
