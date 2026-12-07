from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from config.excepciones import ConflictoDeEstadoError
from cuentas.permissions import EsAdministrador, EsEstudiante
from postulaciones.models import Postulacion

from . import services, validadores
from .models import Convenio, DocumentoConvenio, Propuesta
from .serializers import (
    ConvenioSerializer, CrearPropuestaSerializer, DocumentoConvenioSerializer, EditarConvenioSerializer,
    HistorialConvenioSerializer, MotivoSerializer, ObservarSerializer, PropuestaSerializer, RechazarSerializer,
    RevisarDocumentoSerializer, SubirDocumentoSerializer,
)


def postulacion_visible(request, postulacion_id):
    """El administrador ve cualquier postulación; el estudiante, solo las suyas (si no, 404)."""
    qs = Postulacion.objects.all()
    if not request.user.es_administrador:
        qs = qs.filter(estudiante=request.user)
    return get_object_or_404(qs, pk=postulacion_id)


class PropuestaView(APIView):
    """GET y POST /api/v1/postulaciones/<id>/propuesta/"""

    def get_permissions(self):
        return [EsAdministrador()] if self.request.method == "POST" else super().get_permissions()

    def get(self, request, postulacion_id):
        postulacion = postulacion_visible(request, postulacion_id)
        propuesta = get_object_or_404(Propuesta, postulacion=postulacion)
        return Response(PropuestaSerializer(propuesta).data)

    def post(self, request, postulacion_id):
        postulacion = get_object_or_404(Postulacion, pk=postulacion_id)
        datos = CrearPropuestaSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        propuesta = services.crear_propuesta(postulacion, request.user, **datos.validated_data)
        return Response(PropuestaSerializer(propuesta).data, status=status.HTTP_201_CREATED)


class ResponderPropuestaView(APIView):
    """POST /api/v1/postulaciones/<id>/propuesta/aceptar/  y  .../rechazar/"""

    permission_classes = [EsEstudiante]
    accion = None  # "aceptar" o "rechazar" (se define en urls.py)

    def post(self, request, postulacion_id):
        postulacion = postulacion_visible(request, postulacion_id)
        propuesta = get_object_or_404(Propuesta, postulacion=postulacion)
        if self.accion == "aceptar":
            convenio = services.aceptar_propuesta(propuesta, request.user)
            return Response(ConvenioSerializer(convenio, context={"request": request}).data,
                            status=status.HTTP_201_CREATED)
        datos = RechazarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        propuesta = services.rechazar_propuesta(propuesta, request.user, datos.validated_data["motivo"])
        return Response(PropuestaSerializer(propuesta).data)


class ConvenioViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                      viewsets.GenericViewSet):
    """
    GET   /api/v1/convenios/?estado=en_validacion      bandeja (admin) o mis convenios (estudiante)
    GET   /api/v1/convenios/{id}/
    PATCH /api/v1/convenios/{id}/                      completar datos
    GET   /api/v1/convenios/{id}/documentos/           lista
    POST  /api/v1/convenios/{id}/documentos/           subir (multipart: tipo + archivo)
    DELETE /api/v1/convenios/{id}/documentos/{doc_id}/
    POST  /api/v1/convenios/{id}/documentos/{doc_id}/revisar/   admin
    POST  /api/v1/convenios/{id}/enviar-a-validacion/  estudiante
    GET   /api/v1/convenios/{id}/validacion/           checklist
    POST  /api/v1/convenios/{id}/observar/ · aprobar/ · rechazar/ · finalizar/   admin
    GET   /api/v1/convenios/{id}/historial/
    """

    filterset_fields = ["estado"]
    search_fields = ["postulacion__estudiante__first_name", "postulacion__estudiante__last_name",
                     "postulacion__oferta__empresa__nombre_comercial"]
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        qs = Convenio.objects.select_related("postulacion__estudiante", "postulacion__oferta__empresa")
        if self.action in ("retrieve", "documentos"):
            qs = qs.prefetch_related("documentos")
        if self.request.user.es_administrador:
            return qs
        return qs.filter(postulacion__estudiante=self.request.user)

    def get_serializer_class(self):
        return EditarConvenioSerializer if self.action == "partial_update" else ConvenioSerializer

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return Response(ConvenioSerializer(self.get_object(), context={"request": request}).data)

    def _ok(self, convenio):
        return Response(ConvenioSerializer(convenio, context={"request": self.request}).data)

    # ---------------- documentos
    @action(detail=True, methods=["get", "post"])
    def documentos(self, request, pk=None):
        convenio = self.get_object()
        if request.method == "GET":
            return Response(DocumentoConvenioSerializer(convenio.documentos.all(), many=True,
                                                        context={"request": request}).data)
        datos = SubirDocumentoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        documento = services.subir_documento(convenio, datos.validated_data["tipo"],
                                             datos.validated_data["archivo"], request.user)
        return Response(DocumentoConvenioSerializer(documento, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"documentos/(?P<doc_id>\d+)")
    def borrar_documento(self, request, pk=None, doc_id=None):
        convenio = self.get_object()
        if not convenio.es_editable:
            raise ConflictoDeEstadoError("No se pueden borrar documentos de un convenio enviado.",
                                         codigo="convenio_no_editable")
        documento = get_object_or_404(DocumentoConvenio, pk=doc_id, convenio=convenio)
        documento.archivo.delete(save=False)
        documento.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path=r"documentos/(?P<doc_id>\d+)/revisar",
            permission_classes=[EsAdministrador])
    def revisar_documento(self, request, pk=None, doc_id=None):
        documento = get_object_or_404(DocumentoConvenio, pk=doc_id, convenio=self.get_object())
        datos = RevisarDocumentoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        documento = services.revisar_documento(documento, request.user, **datos.validated_data)
        return Response(DocumentoConvenioSerializer(documento, context={"request": request}).data)

    # ---------------- flujo de validación
    @action(detail=True, methods=["post"], url_path="enviar-a-validacion", permission_classes=[EsEstudiante])
    def enviar_a_validacion(self, request, pk=None):
        return self._ok(services.enviar_a_validacion(self.get_object(), request.user))

    @action(detail=True, methods=["get"])
    def validacion(self, request, pk=None):
        reglas = validadores.checklist(self.get_object())
        return Response({"cumple_todo": all(r["ok"] for r in reglas), "reglas": reglas})

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def observar(self, request, pk=None):
        datos = ObservarSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return self._ok(services.observar(self.get_object(), request.user, datos.validated_data["observaciones"]))

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def aprobar(self, request, pk=None):
        return self._ok(services.aprobar(self.get_object(), request.user))

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def rechazar(self, request, pk=None):
        datos = MotivoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        return self._ok(services.rechazar(self.get_object(), request.user, datos.validated_data["motivo"]))

    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def finalizar(self, request, pk=None):
        return self._ok(services.finalizar(self.get_object(), request.user))

    @action(detail=True, methods=["get"])
    def historial(self, request, pk=None):
        return Response(HistorialConvenioSerializer(self.get_object().historial.all(), many=True).data)