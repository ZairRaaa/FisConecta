from rest_framework import serializers

from .models import Empresa


class EmpresaSerializer(serializers.ModelSerializer):
    iniciales = serializers.CharField(read_only=True)

    class Meta:
        model = Empresa
        fields = [
            "id", "razon_social", "nombre_comercial", "iniciales", "ruc", "sector",
            "colaboradores", "descripcion", "sitio_web", "ubicacion",
            "contacto_nombre", "contacto_email", "activo",
        ]


class EmpresaPublicaSerializer(serializers.ModelSerializer):
    """Lo que ve el estudiante en 'Sobre la empresa' (sin RUC ni contacto)."""

    iniciales = serializers.CharField(read_only=True)

    class Meta:
        model = Empresa
        fields = ["id", "nombre_comercial", "iniciales", "sector", "colaboradores",
                  "descripcion", "sitio_web", "ubicacion"]