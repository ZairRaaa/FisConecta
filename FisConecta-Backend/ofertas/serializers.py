from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from empresas.serializers import EmpresaPublicaSerializer

from .models import Oferta


class OfertaListaSerializer(serializers.ModelSerializer):
    """Datos de la tarjeta del listado (pantalla Ofertas)."""

    empresa = serializers.CharField(source="empresa.nombre_comercial", read_only=True)
    empresa_iniciales = serializers.CharField(source="empresa.iniciales", read_only=True)
    area = serializers.CharField(source="area.nombre", read_only=True)
    modalidad_nombre = serializers.CharField(source="get_modalidad_display", read_only=True)
    dias_restantes = serializers.IntegerField(read_only=True)
    cierra_pronto = serializers.BooleanField(read_only=True)

    class Meta:
        model = Oferta
        fields = ["id", "titulo", "empresa", "empresa_iniciales", "area", "tipo", "modalidad",
                  "modalidad_nombre", "ubicacion", "fecha_limite", "dias_restantes",
                  "cierra_pronto", "estado"]


class OfertaDetalleSerializer(OfertaListaSerializer):
    """Pantalla Detalle de oferta: todo lo anterior + textos, empresa y listas."""

    empresa = EmpresaPublicaSerializer(read_only=True)
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    funciones_lista = serializers.SerializerMethodField()
    requisitos_lista = serializers.SerializerMethodField()

    class Meta(OfertaListaSerializer.Meta):
        fields = OfertaListaSerializer.Meta.fields + [
            "tipo_nombre", "duracion_meses", "horas_semanales", "subvencion", "descripcion",
            "funciones", "funciones_lista", "requisitos", "requisitos_lista", "deseable",
            "publicada_en", "cerrada_en",
        ]

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_funciones_lista(self, obj):
        return Oferta.a_lista(obj.funciones)

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_requisitos_lista(self, obj):
        return Oferta.a_lista(obj.requisitos)


class OfertaEscrituraSerializer(serializers.ModelSerializer):
    """Formulario 'Publicar oferta' (crear y editar). Siempre nace como borrador."""

    class Meta:
        model = Oferta
        fields = ["id", "empresa", "area", "titulo", "tipo", "modalidad", "ubicacion",
                  "duracion_meses", "horas_semanales", "subvencion", "descripcion",
                  "funciones", "requisitos", "deseable", "fecha_limite", "estado"]
        read_only_fields = ["id", "estado"]

    def validate(self, attrs):
        oferta = self.instance
        if oferta and oferta.estado != Oferta.Estado.BORRADOR:
            no_permitidos = set(attrs) - Oferta.CAMPOS_EDITABLES_SI_ACTIVA
            if no_permitidos:
                raise serializers.ValidationError(
                    f"La oferta ya fue publicada. Solo puedes cambiar: "
                    f"{', '.join(sorted(Oferta.CAMPOS_EDITABLES_SI_ACTIVA))}."
                )
        return attrs
