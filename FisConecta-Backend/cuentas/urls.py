from django.urls import path
from rest_framework_simplejwt.views import (
    TokenBlacklistView,
    TokenObtainPairView,
    TokenRefreshView,
)
from drf_spectacular.utils import OpenApiExample, extend_schema, extend_schema_view

from .serializers import IngresoSerializer
from .views import MeView, RegistroView

TokenObtainPairView = extend_schema_view(
    post=extend_schema(
        operation_id="auth_obtener_token",
        summary="Iniciar sesión",
        description="Valida las credenciales y devuelve un token JWT de acceso y uno de refresco.",
        tags=["Autenticación"],
        examples=[
            OpenApiExample(
                "Credenciales",
                value={"email": "estudiante@uncp.edu.pe", "password": "UnaClaveSegura123!"},
                request_only=True,
            ),
        ],
    )
)(TokenObtainPairView)
TokenRefreshView = extend_schema_view(
    post=extend_schema(
        operation_id="auth_refrescar_token",
        summary="Refrescar token de acceso",
        description="Intercambia un token de refresco válido por un nuevo token de acceso.",
        tags=["Autenticación"],
        examples=[
            OpenApiExample(
                "Token de refresco",
                value={"refresh": "<token_de_refresco>"},
                request_only=True,
            ),
        ],
    )
)(TokenRefreshView)
TokenBlacklistView = extend_schema_view(
    post=extend_schema(
        operation_id="auth_cerrar_sesion",
        summary="Cerrar sesión",
        description="Invalida el token de refresco. Requiere enviar el token JWT de acceso.",
        tags=["Autenticación"],
        examples=[
            OpenApiExample(
                "Token de refresco",
                value={"refresh": "<token_de_refresco>"},
                request_only=True,
            ),
        ],
    )
)(TokenBlacklistView)

urlpatterns = [
    path("registro/", RegistroView.as_view(), name="registro"),
    path("token/", TokenObtainPairView.as_view(serializer_class=IngresoSerializer), name="token"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", TokenBlacklistView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
]
