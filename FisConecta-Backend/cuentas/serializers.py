from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers

from .models import Usuario

# Cambia este dominio por el correo institucional real de la FIS
DOMINIO_INSTITUCIONAL = "@uncp.edu.pe"


def validar_fecha_nacimiento(value):
    if value and value > timezone.localdate():
        raise serializers.ValidationError("La fecha de nacimiento no puede ser futura.")
    return value


class UsuarioSerializer(serializers.ModelSerializer):
    """Datos del usuario actual (GET /auth/me/)."""

    nombre_completo = serializers.CharField(source="get_full_name", read_only=True)

    class Meta:
        model = Usuario
        fields = ["id", "email", "first_name", "last_name", "nombre_completo",
                  "telefono", "fecha_nacimiento", "rol", "correo_verificado"]
        read_only_fields = ["id", "email", "rol", "correo_verificado"]

    def validate_fecha_nacimiento(self, value):
        return validar_fecha_nacimiento(value)


class RegistroEstudianteSerializer(serializers.ModelSerializer):
    """Registro público: siempre crea un estudiante (POST /auth/registro/)."""

    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = Usuario
        fields = ["email", "first_name", "last_name", "fecha_nacimiento", "password"]

    def validate_fecha_nacimiento(self, value):
        return validar_fecha_nacimiento(value)

    def validate_email(self, value):
        value = value.lower()
        if not value.endswith(DOMINIO_INSTITUCIONAL):
            raise serializers.ValidationError(f"Usa tu correo institucional ({DOMINIO_INSTITUCIONAL}).")
        return value

    def create(self, validated_data):
        return Usuario.objects.create_user(rol=Usuario.Rol.ESTUDIANTE, **validated_data)
