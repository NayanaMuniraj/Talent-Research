"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.common import views as common_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", common_views.HomeView.as_view(), name="home"),
    path("accounts/", include("apps.accounts.urls")),
    path("candidate/", include("apps.candidates.urls")),
    path("candidate/test/", include("apps.assessments.urls")),
    path("candidate/interview/", include("apps.interviews.urls")),
    path("interviewer/", include("apps.interviewers.urls")),
    path("client/", include("apps.clients.urls")),
    path("admin-panel/", include("apps.common.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

handler403 = "apps.common.views.permission_denied_view"
