from rest_framework import serializers

from .models import AreaInteres, Tecnologia


class AreaInteresSerializer(serializers.ModelSerializer):
    class Meta:
        model = AreaInteres
        fields = ["id", "nombre", "slug", "activo"]
        read_only_fields = ["slug"]


class TecnologiaSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source="get_categoria_display", read_only=True)

    class Meta:
        model = Tecnologia
        fields = ["id", "nombre", "categoria", "categoria_nombre", "activo"]