from datetime import timedelta

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from cuentas.permissions import EsAdministrador, EsEstudiante
from ofertas.models import Oferta

from . import services
from .models import Postulacion
from .serializers import (
    CambiarEstadoSerializer, CandidatoSerializer, PostulacionDetalleSerializer,
    PostulacionSerializer, RetirarSerializer,
)


def contar_por_estado(queryset):
    """{'total': 6, 'enviada': 1, 'en_revision': 3, ...} para las tarjetas de resumen."""
    conteo = {estado: 0 for estado in Postulacion.Estado.values}
    for fila in queryset.values("estado").annotate(n=Count("id")):
        conteo[fila["estado"]] = fila["n"]
    conteo["total"] = sum(conteo.values())
    return conteo


class PostularView(APIView):
    """POST /api/v1/ofertas/<oferta_id>/postular/ — botón 'Postular'."""

    permission_classes = [EsEstudiante]

    def post(self, request, oferta_id):
        oferta = get_object_or_404(Oferta, pk=oferta_id)
        postulacion = services.postular(request.user, oferta)
        #return Response(PostulacionDetalleSerializer(postulacion).data, status=status.HTTP_201_CREATED)
        return Response(PostulacionDetalleSerializer(postulacion, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


class PostulacionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/v1/postulaciones/                      estudiante: las suyas · admin: todas
    GET  /api/v1/postulaciones/resumen/              conteo por estado
    GET  /api/v1/postulaciones/{id}/                 detalle con historial
    POST /api/v1/postulaciones/{id}/retirar/         estudiante
    POST /api/v1/postulaciones/{id}/cambiar-estado/  administrador
    POST /api/v1/postulaciones/{id}/marcar-vista/    administrador
    GET  /api/v1/postulaciones/{id}/perfil-enviado/  administrador
    """

    filterset_fields = ["estado", "oferta"]
    ordering_fields = ["creada_en", "actualizada_en"]

    def get_queryset(self):
        qs = Postulacion.objects.select_related("oferta__empresa", "oferta__area")
        if self.action == "retrieve":
            #qs = qs.prefetch_related("historial__autor")

            # Nueva modificación 
            qs = qs.prefetch_related("historial__autor", "entrevistas")
        if self.request.user.es_administrador:
            return qs
        return qs.filter(estudiante=self.request.user)

    def get_serializer_class(self):
        return PostulacionDetalleSerializer if self.action == "retrieve" else PostulacionSerializer

    @action(detail=False, methods=["get"])
    def resumen(self, request):
        return Response(contar_por_estado(self.filter_queryset(self.get_queryset())))

    @action(detail=True, methods=["post"], permission_classes=[EsEstudiante])
    def retirar(self, request, pk=None):
        datos = RetirarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        postulacion = services.retirar(self.get_object(), request.user, datos.validated_data["motivo"])
        return Response(PostulacionDetalleSerializer(postulacion, context={"request": request}).data)


    @action(detail=True, methods=["post"], url_path="cambiar-estado", permission_classes=[EsAdministrador])
    def cambiar_estado(self, request, pk=None):
        datos = CambiarEstadoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        postulacion = services.cambiar_estado(self.get_object(), datos.validated_data["estado"],
                                              request.user, datos.validated_data["comentario"])
        
        return Response(PostulacionDetalleSerializer(postulacion, context={"request": request}).data)


    @action(detail=True, methods=["post"], url_path="marcar-vista", permission_classes=[EsAdministrador])
    def marcar_vista(self, request, pk=None):
        postulacion = services.marcar_vista(self.get_object())
        return Response(CandidatoSerializer(postulacion).data)

    @action(detail=True, methods=["get"], url_path="perfil-enviado", permission_classes=[EsAdministrador])
    def perfil_enviado(self, request, pk=None):
        return Response(self.get_object().snapshot_perfil)


class CandidatosView(generics.ListAPIView):
    """GET /api/v1/ofertas/<oferta_id>/postulaciones/?estado=&search= — pantalla Candidatos."""

    serializer_class = CandidatoSerializer
    permission_classes = [EsAdministrador]
    filterset_fields = ["estado"]
    search_fields = ["estudiante__first_name", "estudiante__last_name", "estudiante__email",
                     "estudiante__perfil__tecnologias__nombre"]
    ordering_fields = ["creada_en"]

    def get_queryset(self):
        get_object_or_404(Oferta, pk=self.kwargs["oferta_id"])
        return Postulacion.objects.filter(oferta_id=self.kwargs["oferta_id"]).distinct()


class ResumenOfertaView(APIView):
    """GET /api/v1/ofertas/<oferta_id>/postulaciones/resumen/ — 'Proceso de selección' y '+6 nuevos'."""

    permission_classes = [EsAdministrador]

    def get(self, request, oferta_id):
        oferta = get_object_or_404(Oferta, pk=oferta_id)
        postulaciones = oferta.postulaciones.all()
        hace_7_dias = timezone.now() - timedelta(days=7)
        datos = contar_por_estado(postulaciones)
        datos["nuevas_7_dias"] = postulaciones.filter(creada_en__gte=hace_7_dias).count()
        return Response(datos)