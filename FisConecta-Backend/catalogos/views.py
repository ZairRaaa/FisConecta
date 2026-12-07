from rest_framework import viewsets
from drf_spectacular.utils import OpenApiExample, extend_schema, extend_schema_view

from cuentas.permissions import EsAdministradorOSoloLectura

from .models import AreaInteres, Tecnologia
from .serializers import AreaInteresSerializer, TecnologiaSerializer


@extend_schema_view(
    list=extend_schema(
        summary="Listar áreas de interés",
        description="Devuelve las áreas activas. El administrador también puede consultar las inactivas.",
        tags=["Catálogos"],
    ),
    retrieve=extend_schema(summary="Consultar área de interés", tags=["Catálogos"]),
    create=extend_schema(
        summary="Crear área de interés",
        description="Solo administradores. El slug se genera automáticamente a partir del nombre.",
        tags=["Catálogos"],
        examples=[
            OpenApiExample("Nueva área", value={"nombre": "Ciencia de datos", "activo": True}, request_only=True)
        ],
    ),
    update=extend_schema(summary="Reemplazar área de interés", tags=["Catálogos"]),
    partial_update=extend_schema(summary="Actualizar área de interés", tags=["Catálogos"]),
    destroy=extend_schema(summary="Eliminar área de interés", tags=["Catálogos"]),
)
class AreaInteresViewSet(viewsets.ModelViewSet):
    """/api/v1/catalogos/areas/ — todos leen, solo el administrador escribe."""

    serializer_class = AreaInteresSerializer
    queryset = AreaInteres.objects.none()
    permission_classes = [EsAdministradorOSoloLectura]
    search_fields = ["nombre"]
    pagination_class = None  # son pocas: se devuelven todas

    def get_queryset(self):
        qs = AreaInteres.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        if not self.request.user.es_administrador:
            qs = qs.filter(activo=True)
        return qs


@extend_schema_view(
    list=extend_schema(
        summary="Listar tecnologías",
        description="Permite buscar por nombre con `?search=` y filtrar por categoría con `?categoria=`.",
        tags=["Catálogos"],
    ),
    retrieve=extend_schema(summary="Consultar tecnología", tags=["Catálogos"]),
    create=extend_schema(
        summary="Crear tecnología",
        description="Solo administradores.",
        tags=["Catálogos"],
        examples=[
            OpenApiExample(
                "Nueva tecnología",
                value={"nombre": "Python", "categoria": "lenguajes", "activo": True},
                request_only=True,
            )
        ],
    ),
    update=extend_schema(summary="Reemplazar tecnología", tags=["Catálogos"]),
    partial_update=extend_schema(summary="Actualizar tecnología", tags=["Catálogos"]),
    destroy=extend_schema(summary="Eliminar tecnología", tags=["Catálogos"]),
)
class TecnologiaViewSet(viewsets.ModelViewSet):
    """/api/v1/catalogos/tecnologias/?search=spr — autocompletar del perfil."""

    serializer_class = TecnologiaSerializer
    queryset = Tecnologia.objects.none()
    permission_classes = [EsAdministradorOSoloLectura]
    search_fields = ["nombre"]
    filterset_fields = ["categoria"]
    pagination_class = None

    def get_queryset(self):
        qs = Tecnologia.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        if not self.request.user.es_administrador:
            qs = qs.filter(activo=True)
        return qs
