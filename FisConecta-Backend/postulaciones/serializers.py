from rest_framework import serializers

from ofertas.serializers import OfertaListaSerializer

from .models import HistorialEstado, Postulacion
from entrevistas.serializers import EntrevistaSerializer

class HistorialEstadoSerializer(serializers.ModelSerializer):
    estado_nuevo_nombre = serializers.CharField(source="get_estado_nuevo_display", read_only=True)
    autor = serializers.CharField(source="autor.get_full_name", default="", read_only=True)

    class Meta:
        model = HistorialEstado
        fields = ["estado_anterior", "estado_nuevo", "estado_nuevo_nombre", "autor", "comentario", "creado_en"]


class PostulacionSerializer(serializers.ModelSerializer):
    """Tarjeta de 'Mis postulaciones' (estudiante)."""

    oferta = OfertaListaSerializer(read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    proximo_paso = serializers.CharField(read_only=True)

    class Meta:
        model = Postulacion
        fields = ["id", "oferta", "estado", "estado_nombre", "proximo_paso", "vista_por_empresa", "creada_en"]


# class PostulacionDetalleSerializer(PostulacionSerializer):
#     """Panel 'Detalle de postulación': lo anterior + la línea de avance."""

#     historial = HistorialEstadoSerializer(many=True, read_only=True)

#     class Meta(PostulacionSerializer.Meta):
#         fields = PostulacionSerializer.Meta.fields + ["historial"]


# Postulaciones Detalle Serializer
class PostulacionDetalleSerializer(PostulacionSerializer):
    """Panel 'Detalle de postulación': lo anterior + la línea de avance."""

    historial = HistorialEstadoSerializer(many=True, read_only=True)
    entrevistas = EntrevistaSerializer(many=True, read_only=True)

    class Meta(PostulacionSerializer.Meta):
        fields = PostulacionSerializer.Meta.fields + ["historial", "entrevistas"]


class CandidatoSerializer(serializers.ModelSerializer):
    """Tarjeta de candidato (administrador). Usa la copia del perfil enviada al postular."""

    estudiante_id = serializers.IntegerField(read_only=True)
    nombre = serializers.CharField(source="snapshot_perfil.nombre", default="", read_only=True)
    email = serializers.CharField(source="snapshot_perfil.email", default="", read_only=True)
    ciclo = serializers.IntegerField(source="snapshot_perfil.ciclo", default=None, read_only=True)
    areas_interes = serializers.ListField(source="snapshot_perfil.areas_interes", default=list, read_only=True)
    tecnologias = serializers.ListField(source="snapshot_perfil.tecnologias", default=list, read_only=True)
    github_url = serializers.CharField(source="snapshot_perfil.github_url", default="", read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Postulacion
        fields = ["id", "estudiante_id", "nombre", "email", "ciclo", "areas_interes", "tecnologias",
                  "github_url", "estado", "estado_nombre", "vista_por_empresa", "creada_en"]


class CambiarEstadoSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=[c for c in Postulacion.Estado.choices
                                              if c[0] != Postulacion.Estado.RETIRADA])
    comentario = serializers.CharField(required=False, allow_blank=True, default="")


class RetirarSerializer(serializers.Serializer):
    motivo = serializers.CharField(required=False, allow_blank=True, default="")