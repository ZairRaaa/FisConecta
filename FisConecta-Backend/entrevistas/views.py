from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.permissions import EsAdministrador, EsEstudiante
from postulaciones.models import Postulacion

from . import services
from .calendario import generar_ics
from .models import Entrevista
from .serializers import (
    CancelarSerializer, EntrevistaSerializer, ProgramarEntrevistaSerializer, ReprogramarSerializer,
    ResultadoSerializer, SolicitarReprogramacionSerializer,
)


class ProgramarEntrevistaView(APIView):
    """POST /api/v1/postulaciones/<postulacion_id>/entrevistas/ — 'Invitar a entrevista'."""

    permission_classes = [EsAdministrador]

    def post(self, request, postulacion_id):
        postulacion = get_object_or_404(Postulacion, pk=postulacion_id)
        datos = ProgramarEntrevistaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        entrevista = services.programar(postulacion, request.user, **datos.validated_data)
        return Response(EntrevistaSerializer(entrevista, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


class EntrevistaViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/v1/entrevistas/?proximas=true             tarjeta 'Próxima entrevista'
    GET  /api/v1/entrevistas/{id}/
    GET  /api/v1/entrevistas/{id}/calendario/           archivo .ics
    POST /api/v1/entrevistas/{id}/confirmar/            estudiante
    POST /api/v1/entrevistas/{id}/solicitar-reprogramacion/  estudiante
    POST /api/v1/entrevistas/{id}/reprogramar/          administrador
    POST /api/v1/entrevistas/{id}/cancelar/             administrador
    POST /api/v1/entrevistas/{id}/no-asistio/           administrador
    POST /api/v1/entrevistas/{id}/resultado/            administrador
    """

    serializer_class = EntrevistaSerializer
    filterset_fields = ["estado", "postulacion", "tipo"]
    ordering_fields = ["inicio"]

    def get_queryset(self):
        qs = Entrevista.objects.select_related("postulacion__oferta__empresa", "postulacion__estudiante")
        if not self.request.user.es_administrador:
            qs = qs.filter(postulacion__estudiante=self.request.user)
        if self.request.query_params.get("proximas") == "true":
            qs = qs.filter(estado__in=Entrevista.ABIERTAS, inicio__gte=timezone.now()).order_by("inicio")
        return qs

    def _responder(self, entrevista):
        return Response(self.get_serializer(entrevista).data)

    @action(detail=True, methods=["get"])
    def calendario(self, request, pk=None):
        entrevista = self.get_object()
        respuesta = HttpResponse(generar_ics(entrevista), content_type="text/calendar; charset=utf-8")
        respuesta["Content-Disposition"] = f'attachment; filename="entrevista-{entrevista.pk}.ics"'
        return respuesta

    @action(detail=True, methods=["post"], permission_classes=[EsEstudiante])
    def confirmar(self, request, pk=None):
        return self._responder(services.confirmar(self.get_object()))

    @action(detail=True, methods=["post"], url_path="solicitar-reprogramacion", permission_classes=[EsEstudiante])
    def solicitar_reprogramacion(self, request, pk=None):
        datos = SolicitarReprogramacionSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        horarios = [h.isoformat() for h in datos.validated_data["horarios_propuestos"]]
        return self._responder(services.solicitar_reprogramacion(self.get_object(),
                                                                 datos.validated_data["motivo"], horarios))

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def reprogramar(self, request, pk=None):
        datos = ReprogramarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return self._responder(services.reprogramar(self.get_object(), datos.validated_data["inicio"],
                                                    datos.validated_data.get("enlace_o_lugar")))

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def cancelar(self, request, pk=None):
        datos = CancelarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return self._responder(services.cancelar(self.get_object(), datos.validated_data["motivo"]))

    @action(detail=True, methods=["post"], url_path="no-asistio", permission_classes=[EsAdministrador])
    def no_asistio(self, request, pk=None):
        return self._responder(services.marcar_no_asistio(self.get_object()))

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def resultado(self, request, pk=None):
        datos = ResultadoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return self._responder(services.registrar_resultado(self.get_object(), request.user, **datos.validated_data))