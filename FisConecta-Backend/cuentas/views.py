from rest_framework import generics, permissions
from drf_spectacular.utils import OpenApiExample, extend_schema, extend_schema_view

from .serializers import RegistroEstudianteSerializer, UsuarioSerializer


@extend_schema_view(
    post=extend_schema(
        operation_id="auth_registro",
        summary="Registrar estudiante",
        description=(
            "Crea una cuenta de estudiante. El correo debe pertenecer al dominio "
            "institucional `@uncp.edu.pe`; la fecha de nacimiento no puede ser futura. "
            "No requiere autenticación."
        ),
        tags=["Autenticación"],
        request=RegistroEstudianteSerializer,
        responses={201: UsuarioSerializer},
        examples=[
            OpenApiExample(
                "Registro de estudiante",
                value={
                    "email": "estudiante@uncp.edu.pe",
                    "first_name": "Ana",
                    "last_name": "Pérez",
                    "fecha_nacimiento": "2003-05-20",
                    "password": "UnaClaveSegura123!",
                },
                request_only=True,
            ),
        ],
    )
)
class RegistroView(generics.CreateAPIView):
    serializer_class = RegistroEstudianteSerializer
    permission_classes = [permissions.AllowAny]


@extend_schema_view(
    get=extend_schema(
        operation_id="auth_perfil_actual",
        summary="Consultar mi perfil",
        description="Devuelve el perfil del usuario autenticado.",
        tags=["Autenticación"],
        responses={200: UsuarioSerializer},
    ),
    patch=extend_schema(
        operation_id="auth_actualizar_perfil",
        summary="Actualizar mi perfil",
        description=(
            "Actualiza parcialmente el perfil del usuario autenticado. "
            "`email`, `rol` e `id` son de solo lectura."
        ),
        tags=["Autenticación"],
        request=UsuarioSerializer,
        responses={200: UsuarioSerializer},
        examples=[
            OpenApiExample(
                "Actualizar teléfono",
                value={"telefono": "+51987654321"},
                request_only=True,
            ),
        ],
    ),
)
class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UsuarioSerializer
    http_method_names = ["get", "patch"]

    def get_object(self):
        return self.request.user
