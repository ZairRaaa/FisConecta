from django.utils import timezone
from rest_framework import serializers

from .models import Entrevista


class EntrevistaSerializer(serializers.ModelSerializer):
    """Tarjeta 'Tu entrevista' (estudiante) y detalle para el administrador."""

    oferta = serializers.CharField(source="postulacion.oferta.titulo", read_only=True)
    empresa = serializers.CharField(source="postulacion.oferta.empresa.nombre_comercial", read_only=True)
    estudiante = serializers.CharField(source="postulacion.estudiante.get_full_name", read_only=True)
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    modalidad_nombre = serializers.CharField(source="get_modalidad_display", read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    fin = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Entrevista
        fields = ["id", "postulacion", "oferta", "empresa", "estudiante", "tipo", "tipo_nombre",
                  "inicio", "fin", "duracion_min", "modalidad", "modalidad_nombre", "enlace_o_lugar",
                  "entrevistador", "estado", "estado_nombre", "motivo_reprogramacion", "horarios_propuestos",
                  "resultado", "puntaje", "comentarios", "motivo_cancelacion"]
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if request and not request.user.es_administrador:
            # La evaluación interna no se le muestra al estudiante
            for campo in ("puntaje", "comentarios"):
                data.pop(campo, None)
        return data


def validar_futuro(valor):
    if valor <= timezone.now():
        raise serializers.ValidationError("Debe ser una fecha y hora futura.")
    return valor


class ProgramarEntrevistaSerializer(serializers.ModelSerializer):
    inicio = serializers.DateTimeField(validators=[validar_futuro])

    class Meta:
        model = Entrevista
        fields = ["tipo", "inicio", "duracion_min", "modalidad", "enlace_o_lugar", "entrevistador"]

    def validate(self, attrs):
        if not attrs.get("enlace_o_lugar"):
            raise serializers.ValidationError({"enlace_o_lugar": "Indica el enlace de la videollamada o la dirección."})
        return attrs


class SolicitarReprogramacionSerializer(serializers.Serializer):
    motivo = serializers.CharField()
    horarios_propuestos = serializers.ListField(child=serializers.DateTimeField(), required=False, default=list)


class ReprogramarSerializer(serializers.Serializer):
    inicio = serializers.DateTimeField(validators=[validar_futuro])
    enlace_o_lugar = serializers.CharField(required=False)


class CancelarSerializer(serializers.Serializer):
    motivo = serializers.CharField(required=False, allow_blank=True, default="")


class ResultadoSerializer(serializers.Serializer):
    resultado = serializers.ChoiceField(choices=Entrevista.Resultado.choices)
    puntaje = serializers.IntegerField(min_value=0, max_value=100, required=False, allow_null=True)
    comentarios = serializers.CharField(required=False, allow_blank=True, default="")
    avanzar = serializers.BooleanField(required=False, default=False,
                                       help_text="True: mueve la postulación a seleccionado o no seleccionado.")