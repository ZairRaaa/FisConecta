from rest_framework import serializers

MAX_TAMANO_CSV = 2 * 1024 * 1024


def validar_csv(archivo):
    if not archivo.name.lower().endswith(".csv"):
        raise serializers.ValidationError("Sube un archivo .csv.")
    if archivo.size > MAX_TAMANO_CSV:
        raise serializers.ValidationError("El archivo no puede pesar más de 2 MB.")
    return archivo


class ImportarEgresadosSerializer(serializers.Serializer):
    archivo = serializers.FileField(validators=[validar_csv])
    es_demo = serializers.BooleanField(default=False)