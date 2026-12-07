from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CandidatosView, PostulacionViewSet, PostularView, ResumenOfertaView

router = DefaultRouter()
router.register("postulaciones", PostulacionViewSet, basename="postulacion")

urlpatterns = [
    path("ofertas/<int:oferta_id>/postular/", PostularView.as_view(), name="postular"),
    path("ofertas/<int:oferta_id>/postulaciones/", CandidatosView.as_view(), name="candidatos"),
    path("ofertas/<int:oferta_id>/postulaciones/resumen/", ResumenOfertaView.as_view(), name="resumen-oferta"),
] + router.urls