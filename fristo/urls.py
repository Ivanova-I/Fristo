from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

from contracts.views import DashboardView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("accounts/", include("accounts.urls")),
    path("how-it-works/", TemplateView.as_view(template_name="pages/how_it_works.html"), name="how_it_works"),
    path("privacy/", TemplateView.as_view(template_name="pages/privacy.html"), name="privacy"),
    path("contracts/",include("contracts.urls")),
    path("letters/", include("letters.urls")),
    path("providers/", include("providers.urls")),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("i18n/", include("django.conf.urls.i18n")),
   path("api/", include("api.urls"))
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
