from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Notificacion
from .serializers import NotificacionSerializer


class NotificacionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/v1/notificaciones/?leida=false
    GET  /api/v1/notificaciones/no-leidas/
    POST /api/v1/notificaciones/{id}/leer/
    POST /api/v1/notificaciones/leer-todas/
    """

    serializer_class = NotificacionSerializer
    filterset_fields = ["leida", "tipo"]

    def get_queryset(self):
        # Cada usuario ve solo sus notificaciones (estudiante o administrador)
        return Notificacion.objects.filter(usuario=self.request.user)

    @action(detail=False, methods=["get"], url_path="no-leidas")
    def no_leidas(self, request):
        return Response({"cantidad": self.get_queryset().filter(leida=False).count()})

    @action(detail=True, methods=["post"])
    def leer(self, request, pk=None):
        notificacion = self.get_object()
        if not notificacion.leida:
            notificacion.leida = True
            notificacion.leida_en = timezone.now()
            notificacion.save(update_fields=["leida", "leida_en"])
        return Response(self.get_serializer(notificacion).data)

    @action(detail=False, methods=["post"], url_path="leer-todas")
    def leer_todas(self, request):
        cantidad = self.get_queryset().filter(leida=False).update(leida=True, leida_en=timezone.now())
        return Response({"marcadas": cantidad})