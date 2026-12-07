from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import ConvenioViewSet, PropuestaView, ResponderPropuestaView

router = DefaultRouter()
router.register("convenios", ConvenioViewSet, basename="convenio")

urlpatterns = [
    path("postulaciones/<int:postulacion_id>/propuesta/", PropuestaView.as_view(), name="propuesta"),
    path("postulaciones/<int:postulacion_id>/propuesta/aceptar/",
         ResponderPropuestaView.as_view(accion="aceptar"), name="aceptar-propuesta"),
    path("postulaciones/<int:postulacion_id>/propuesta/rechazar/",
         ResponderPropuestaView.as_view(accion="rechazar"), name="rechazar-propuesta"),
] + router.urls