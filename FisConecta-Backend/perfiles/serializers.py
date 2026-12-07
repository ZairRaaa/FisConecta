from django.conf import settings
from rest_framework import serializers

from catalogos.models import AreaInteres, Tecnologia
from catalogos.serializers import AreaInteresSerializer, TecnologiaSerializer

from .github import usuario_de_url
from .models import PerfilEstudiante

MAX_AREAS = 3
MAX_TAMANO_CV = 5 * 1024 * 1024  # 5 MB


class PerfilEstudianteSerializer(serializers.ModelSerializer):
    # Lectura: datos del usuario y listas completas para mostrar chips
    nombre_completo = serializers.CharField(source="usuario.get_full_name", read_only=True)
    email = serializers.EmailField(source="usuario.email", read_only=True)
    areas_interes = AreaInteresSerializer(many=True, read_only=True)
    tecnologias = TecnologiaSerializer(many=True, read_only=True)
    completitud = serializers.SerializerMethodField()
    cv_url = serializers.SerializerMethodField()

    # Escritura: el frontend envía solo los ids
    areas_interes_ids = serializers.PrimaryKeyRelatedField(
        source="areas_interes", many=True, write_only=True, required=False,
        queryset=AreaInteres.objects.filter(activo=True),
    )
    tecnologias_ids = serializers.PrimaryKeyRelatedField(
        source="tecnologias", many=True, write_only=True, required=False,
        queryset=Tecnologia.objects.filter(activo=True),
    )

    class Meta:
        model = PerfilEstudiante
        fields = [
            "id", "nombre_completo", "email",
            "codigo_estudiante", "ciclo", "promedio", "egreso_estimado",
            "areas_interes", "areas_interes_ids", "tecnologias", "tecnologias_ids",
            "github_url", "github_verificado", "github_repos_publicos",
            "cv_url", "cv_subido_en",
            "disponible_desde", "horas_semanales", "turno", "modalidades", "estado_busqueda",
            "completitud", "actualizado_en",
        ]
        read_only_fields = ["github_verificado", "github_repos_publicos", "cv_subido_en", "actualizado_en"]

    def get_completitud(self, obj):
        return obj.completitud()

    def get_cv_url(self, obj):
        if not obj.cv:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.cv.url) if request else obj.cv.url

    def validate_areas_interes_ids(self, value):
        if len(value) > MAX_AREAS:
            raise serializers.ValidationError(f"Elige como máximo {MAX_AREAS} áreas de interés.")
        return value

    def validate_modalidades(self, value):
        invalidas = set(value) - PerfilEstudiante.MODALIDADES_VALIDAS
        if invalidas:
            raise serializers.ValidationError(f"Modalidades no válidas: {', '.join(sorted(invalidas))}.")
        return sorted(set(value))

    def validate_horas_semanales(self, value):
        if value and value > settings.JORNADA_MAX_SEMANAL:
            raise serializers.ValidationError(f"Máximo {settings.JORNADA_MAX_SEMANAL} horas semanales.")
        return value

    def validate_github_url(self, value):
        if value and not usuario_de_url(value):
            raise serializers.ValidationError("Usa el formato https://github.com/tu-usuario")
        return value

    def update(self, instance, validated_data):
        # Si cambia la URL de GitHub, hay que volver a verificarla
        if "github_url" in validated_data and validated_data["github_url"] != instance.github_url:
            instance.github_verificado = False
            instance.github_repos_publicos = None
        return super().update(instance, validated_data)


class SubirCVSerializer(serializers.Serializer):
    cv = serializers.FileField()

    def validate_cv(self, archivo):
        if not archivo.name.lower().endswith(".pdf"):
            raise serializers.ValidationError("El CV debe ser un archivo PDF.")
        if archivo.size > MAX_TAMANO_CV:
            raise serializers.ValidationError("El CV no puede pesar más de 5 MB.")
        if archivo.read(5) != b"%PDF-":
            raise serializers.ValidationError("El archivo no es un PDF válido.")
        archivo.seek(0)
        return archivo