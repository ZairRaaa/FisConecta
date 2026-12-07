from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema, extend_schema_view

from config.excepciones import ConflictoDeEstadoError
from cuentas.permissions import EsAdministrador, EsAdministradorOSoloLectura

from .filters import OfertaFilter
from .models import Oferta
from .serializers import OfertaDetalleSerializer, OfertaEscrituraSerializer, OfertaListaSerializer


@extend_schema_view(
    list=extend_schema(
        summary="Listar ofertas",
        description=(
            "Los estudiantes solo ven ofertas activas y vigentes. Admite filtros por "
            "`area`, `modalidad`, `tipo`, `ubicacion`, `empresa`, `estado` y `cierra_antes_de`; "
            "búsqueda con `?search=` y orden con `?ordering=`."
        ),
        tags=["Ofertas"],
    ),
    retrieve=extend_schema(summary="Consultar detalle de oferta", tags=["Ofertas"]),
    create=extend_schema(
        summary="Crear borrador de oferta",
        description="Solo administradores. Las ofertas nuevas siempre se crean como borrador.",
        tags=["Ofertas"],
        request=OfertaEscrituraSerializer,
        examples=[
            OpenApiExample(
                "Nueva oferta",
                value={
                    "empresa": 1,
                    "area": 1,
                    "titulo": "Practicante de desarrollo backend",
                    "tipo": "practica_preprofesional",
                    "modalidad": "hibrido",
                    "ubicacion": "Huancayo",
                    "duracion_meses": 6,
                    "horas_semanales": 30,
                    "subvencion": "1230.00",
                    "descripcion": "Apoyo en el desarrollo de servicios web.",
                    "funciones": "Desarrollar APIs\nEscribir pruebas",
                    "requisitos": "Conocimientos de Python\nConocimientos de SQL",
                    "deseable": "Conocimiento de Django REST Framework",
                    "fecha_limite": "2027-12-31",
                },
                request_only=True,
            )
        ],
    ),
    update=extend_schema(summary="Reemplazar oferta", tags=["Ofertas"], request=OfertaEscrituraSerializer),
    partial_update=extend_schema(
        summary="Actualizar oferta",
        description="Solo administradores. En ofertas publicadas solo se permiten cambios en los campos autorizados.",
        tags=["Ofertas"],
        request=OfertaEscrituraSerializer,
    ),
    destroy=extend_schema(
        summary="Eliminar borrador de oferta",
        description="Solo administradores. Solo se pueden eliminar ofertas en estado borrador.",
        tags=["Ofertas"],
        responses={409: OpenApiResponse(description="La oferta no está en estado borrador.")},
    ),
)
class OfertaViewSet(viewsets.ModelViewSet):
    """

    Endpoints que iran en la documentación

    GET    /api/v1/ofertas/                 listado (estudiante: solo activas y vigentes)
    GET    /api/v1/ofertas/{id}/            detalle
    POST   /api/v1/ofertas/                 crear borrador        (administrador)
    PATCH  /api/v1/ofertas/{id}/            editar                (administrador)
    DELETE /api/v1/ofertas/{id}/            borrar, solo borrador (administrador)
    POST   /api/v1/ofertas/{id}/publicar/   borrador → activa     (administrador)
    POST   /api/v1/ofertas/{id}/cerrar/     activa → cerrada      (administrador)
    POST   /api/v1/ofertas/{id}/duplicar/   copia como borrador   (administrador)
    """

    permission_classes = [EsAdministradorOSoloLectura]
    queryset = Oferta.objects.none()
    filterset_class = OfertaFilter
    search_fields = ["titulo", "empresa__nombre_comercial", "descripcion", "requisitos"]
    ordering_fields = ["fecha_limite", "publicada_en", "titulo"]
    ordering = ["fecha_limite"]
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        qs = Oferta.objects.select_related("empresa", "area")
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        if self.request.user.es_administrador:
            return qs
        return qs.visibles_para_estudiantes()

    def get_serializer_class(self):
        if self.action == "list":
            return OfertaListaSerializer
        if self.action in ("create", "partial_update"):
            return OfertaEscrituraSerializer
        return OfertaDetalleSerializer

    def perform_create(self, serializer):
        serializer.save(creada_por=self.request.user)

    def perform_destroy(self, instance):
        if instance.estado != Oferta.Estado.BORRADOR:
            raise ConflictoDeEstadoError("Solo se pueden borrar borradores. Para retirar una oferta, ciérrala.")
        instance.delete()

    @extend_schema(
        summary="Publicar oferta",
        description=(
            "Cambia un borrador a activa. Requiere administrador; la oferta debe tener "
            "fecha límite futura, funciones y requisitos, y la empresa debe estar activa."
        ),
        tags=["Ofertas"],
        request=OpenApiTypes.NONE,
        responses={
            200: OfertaDetalleSerializer,
            409: OpenApiResponse(description="La oferta no está en estado borrador."),
            422: OpenApiResponse(description="La oferta no cumple las reglas para publicarse."),
        },
    )
    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def publicar(self, request, pk=None):
        oferta = self.get_object()
        oferta.publicar()
        return Response(OfertaDetalleSerializer(oferta).data)

    @extend_schema(
        summary="Cerrar oferta",
        description="Cambia una oferta activa a cerrada. Requiere administrador.",
        tags=["Ofertas"],
        request=OpenApiTypes.NONE,
        responses={
            200: OfertaDetalleSerializer,
            409: OpenApiResponse(description="La oferta no está activa."),
        },
    )
    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def cerrar(self, request, pk=None):
        oferta = self.get_object()
        oferta.cerrar()
        return Response(OfertaDetalleSerializer(oferta).data)

    @extend_schema(
        summary="Duplicar oferta",
        description="Crea una copia como borrador con fecha límite a 30 días. Requiere administrador.",
        tags=["Ofertas"],
        request=OpenApiTypes.NONE,
        responses={201: OfertaDetalleSerializer},
    )
    @action(detail=True, methods=["post"], permission_classes=[EsAdministrador])
    def duplicar(self, request, pk=None):
        copia = self.get_object().duplicar(request.user)
        return Response(OfertaDetalleSerializer(copia).data, status=status.HTTP_201_CREATED)
