from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("cats.urls")),
    # Django serves uploaded photos itself: fine for a small site. For heavy traffic,
    # move them to object storage.
    path("media/<path:path>", serve, {"document_root": settings.MEDIA_ROOT}),
]
