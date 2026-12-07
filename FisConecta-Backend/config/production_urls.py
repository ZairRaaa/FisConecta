from django.conf import settings
from django.db import DatabaseError, connection
from django.http import FileResponse, JsonResponse
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from archivos.views import download

from .urls import urlpatterns as api_urls


@require_safe
@never_cache
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


@require_safe
@never_cache
def frontend(request):
    return FileResponse((settings.FRONTEND_ROOT / "index.html").open("rb"), content_type="text/html; charset=utf-8")


urlpatterns = [
    path("", frontend),
    path("health/", health),
    path("api/v1/archivos/<str:name>/", download, name="private-upload"),
    *api_urls,
]
