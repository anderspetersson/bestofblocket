from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import path

from bestofblocket.core.views import (
    AdSitemap,
    AdView,
    HomePageView,
    RandomAdView,
    RandomGen3AdView,
    SearchPageView,
    TextTemplateView,
)

from ..core.api import api
from ..core.management_views import create_admin_view, run_migrations_view

sitemaps = {
    "ads": AdSitemap,
}

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", HomePageView.as_view(), name="index"),
    path("slumpa/gen3/", RandomGen3AdView.as_view(), name="randomgen3"),
    path("slumpa/", RandomAdView.as_view(), name="random"),
    path("search/", SearchPageView.as_view(), name="search"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}),
    path("robots.txt", TextTemplateView.as_view(template_name="robots.txt")),
    path("ads.txt", TextTemplateView.as_view(template_name="ads.txt")),
    path("<slug:slug>/", AdView.as_view(), name="ad"),
    path("api/", api.urls),
    # Workers-only management endpoints (see core/management_views.py).
    path("__run_migrations__/", run_migrations_view, name="run_migrations"),
    path("__create_admin__/", create_admin_view, name="create_admin"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += staticfiles_urlpatterns()
