from rest_framework import viewsets
from drf_spectacular.utils import OpenApiExample, extend_schema, extend_schema_view

from cuentas.permissions import EsAdministradorOSoloLectura

from .models import Empresa
from .serializers import EmpresaPublicaSerializer, EmpresaSerializer


@extend_schema_view(
    list=extend_schema(
        summary="Listar empresas",
        description="Estudiantes ven datos públicos de empresas activas; administradores gestionan todos los registros.",
        tags=["Empresas"],
    ),
    retrieve=extend_schema(summary="Consultar empresa", tags=["Empresas"]),
    create=extend_schema(
        summary="Registrar empresa",
        description="Solo administradores. El RUC debe tener 11 dígitos y comenzar con 10 o 20.",
        tags=["Empresas"],
        request=EmpresaSerializer,
        examples=[
            OpenApiExample(
                "Nueva empresa",
                value={
                    "razon_social": "Andina Software S.A.C.",
                    "nombre_comercial": "Andina Soft",
                    "ruc": "20123456789",
                    "sector": "Tecnología",
                    "colaboradores": 25,
                    "descripcion": "Desarrollo de soluciones digitales.",
                    "sitio_web": "https://andina.example",
                    "ubicacion": "Huancayo",
                    "contacto_nombre": "María Pérez",
                    "contacto_email": "contacto@andina.example",
                    "activo": True,
                },
                request_only=True,
            )
        ],
    ),
    update=extend_schema(summary="Reemplazar empresa", tags=["Empresas"], request=EmpresaSerializer),
    partial_update=extend_schema(summary="Actualizar empresa", tags=["Empresas"], request=EmpresaSerializer),
    destroy=extend_schema(summary="Eliminar empresa", tags=["Empresas"]),
)
class EmpresaViewSet(viewsets.ModelViewSet):
    # /api/v1/empresas/ - el administrador gestiona; el estudiante solo ve datos públicos

    permission_classes = [EsAdministradorOSoloLectura]
    queryset = Empresa.objects.none()
    search_fields = ["nombre_comercial", "razon_social", "ruc"]

    def get_queryset(self):
        qs = Empresa.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        if not self.request.user.es_administrador:
            qs = qs.filter(activo=True)
        return qs

    def get_serializer_class(self):
        if getattr(self, "swagger_fake_view", False):
            return EmpresaPublicaSerializer
        if self.request.user.es_administrador:
            return EmpresaSerializer
        return EmpresaPublicaSerializer
