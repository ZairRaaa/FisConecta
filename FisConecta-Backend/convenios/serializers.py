from rest_framework import serializers

from . import validadores
from .models import Convenio, DocumentoConvenio, HistorialConvenio, Propuesta

MAX_TAMANO_PDF = 5 * 1024 * 1024


def validar_pdf(archivo):
    if not archivo.name.lower().endswith(".pdf") or archivo.read(5) != b"%PDF-":
        raise serializers.ValidationError("Sube un archivo PDF válido.")
    archivo.seek(0)
    if archivo.size > MAX_TAMANO_PDF:
        raise serializers.ValidationError("El archivo no puede pesar más de 5 MB.")
    return archivo


#  propuesta
class PropuestaSerializer(serializers.ModelSerializer):
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    empresa = serializers.CharField(source="postulacion.oferta.empresa.nombre_comercial", read_only=True)
    oferta = serializers.CharField(source="postulacion.oferta.titulo", read_only=True)
    convenio_id = serializers.IntegerField(source="postulacion.convenio.id", default=None, read_only=True)

    class Meta:
        model = Propuesta
        fields = ["id", "postulacion", "empresa", "oferta", "fecha_inicio", "duracion_meses", "horas_semanales",
                  "horario", "subvencion", "responder_antes_de", "estado", "estado_nombre", "motivo_rechazo",
                  "respondida_en", "convenio_id", "creada_en"]
        read_only_fields = fields


class CrearPropuestaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Propuesta
        fields = ["fecha_inicio", "duracion_meses", "horas_semanales", "horario", "subvencion", "responder_antes_de"]


class RechazarSerializer(serializers.Serializer):
    motivo = serializers.CharField(required=False, allow_blank=True, default="")


#  convenio
class DocumentoConvenioSerializer(serializers.ModelSerializer):
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    archivo_url = serializers.SerializerMethodField()

    class Meta:
        model = DocumentoConvenio
        fields = ["id", "tipo", "tipo_nombre", "archivo_url", "estado", "estado_nombre", "comentario",
                  "subido_en", "revisado_en"]

    def get_archivo_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.archivo.url) if request else obj.archivo.url


class SubirDocumentoSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=DocumentoConvenio.Tipo.choices)
    archivo = serializers.FileField(validators=[validar_pdf])


class RevisarDocumentoSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=[DocumentoConvenio.Estado.APROBADO, DocumentoConvenio.Estado.OBSERVADO])
    comentario = serializers.CharField(required=False, allow_blank=True, default="")


class HistorialConvenioSerializer(serializers.ModelSerializer):
    estado_nuevo_nombre = serializers.CharField(source="get_estado_nuevo_display", read_only=True)
    autor = serializers.CharField(source="autor.get_full_name", default="", read_only=True)

    class Meta:
        model = HistorialConvenio
        fields = ["estado_anterior", "estado_nuevo", "estado_nuevo_nombre", "autor", "comentario", "creado_en"]


class ConvenioSerializer(serializers.ModelSerializer):
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    estudiante = serializers.CharField(source="postulacion.estudiante.get_full_name", read_only=True)
    empresa = serializers.CharField(source="postulacion.oferta.empresa.razon_social", read_only=True)
    oferta = serializers.CharField(source="postulacion.oferta.titulo", read_only=True)
    horas_totales = serializers.IntegerField(read_only=True)
    subvencion_minima = serializers.SerializerMethodField()
    documentos = DocumentoConvenioSerializer(many=True, read_only=True)

    class Meta:
        model = Convenio
        fields = ["id", "postulacion", "estudiante", "empresa", "oferta", "estado", "estado_nombre",
                  "fecha_inicio", "fecha_fin", "horas_semanales", "horas_diarias", "horas_totales", "horario",
                  "subvencion", "subvencion_minima",
                  "tutor_empresa_nombre", "tutor_empresa_cargo", "tutor_empresa_email",
                  "tutor_academico_nombre", "tutor_academico_email",
                  "poliza_aseguradora", "poliza_numero", "poliza_vigente_hasta",
                  "documentos", "observaciones", "motivo_rechazo", "enviado_en", "aprobado_en"]
        read_only_fields = fields

    def get_subvencion_minima(self, obj):
        return str(validadores.subvencion_minima(obj.horas_semanales))


class EditarConvenioSerializer(serializers.ModelSerializer):
    """PATCH /convenios/{id}/ — el estudiante completa su parte; el administrador, todo."""

    CAMPOS_ESTUDIANTE = {"tutor_academico_nombre", "tutor_academico_email",
                         "poliza_aseguradora", "poliza_numero", "poliza_vigente_hasta"}

    class Meta:
        model = Convenio
        fields = ["fecha_inicio", "fecha_fin", "horas_semanales", "horas_diarias", "horario", "subvencion",
                  "tutor_empresa_nombre", "tutor_empresa_cargo", "tutor_empresa_email",
                  "tutor_academico_nombre", "tutor_academico_email",
                  "poliza_aseguradora", "poliza_numero", "poliza_vigente_hasta"]

    def validate(self, attrs):
        if not self.instance.es_editable:
            raise serializers.ValidationError("Solo se edita un convenio en borrador u observado.")
        usuario = self.context["request"].user
        if not usuario.es_administrador:
            no_permitidos = set(attrs) - self.CAMPOS_ESTUDIANTE
            if no_permitidos:
                raise serializers.ValidationError(
                    f"No puedes cambiar: {', '.join(sorted(no_permitidos))}. Lo define la empresa o la FIS.")
        horas_semanales = attrs.get("horas_semanales", self.instance.horas_semanales)
        horas_diarias = attrs.get("horas_diarias", self.instance.horas_diarias)
        subvencion = attrs.get("subvencion", self.instance.subvencion)
        errores = validadores.errores_condiciones(horas_semanales, subvencion, horas_diarias)
        if errores:
            raise serializers.ValidationError(errores)
        return attrs


class ObservarSerializer(serializers.Serializer):
    observaciones = serializers.ListField(child=serializers.CharField(), min_length=1)


class MotivoSerializer(serializers.Serializer):
    motivo = serializers.CharField()