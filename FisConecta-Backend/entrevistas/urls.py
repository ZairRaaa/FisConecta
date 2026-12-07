from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import EntrevistaViewSet, ProgramarEntrevistaView

router = DefaultRouter()
router.register("entrevistas", EntrevistaViewSet, basename="entrevista")

urlpatterns = [
    path("postulaciones/<int:postulacion_id>/entrevistas/", ProgramarEntrevistaView.as_view(),
         name="programar-entrevista"),
] + router.urls