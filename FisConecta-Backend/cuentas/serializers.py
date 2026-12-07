from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Usuario

# Cambia este dominio por el correo institucional real de la FIS
DOMINIO_INSTITUCIONAL = "@uncp.edu.pe"
CORREO_YA_REGISTRADO = "Ya existe una cuenta con este correo. Ve a Inicia sesión para entrar."


class IngresoSerializer(TokenObtainPairSerializer):
    default_error_messages = {
        "no_active_account": "El correo o la contraseña son incorrectos. Si aún no tienes cuenta, regístrate.",
    }

    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()
        return super().validate(attrs)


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

    email = serializers.EmailField(
        max_length=254,
        validators=[
            UniqueValidator(queryset=Usuario.objects.all(), lookup="iexact", message=CORREO_YA_REGISTRADO)
        ],
    )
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
        try:
            with transaction.atomic():
                return Usuario.objects.create_user(rol=Usuario.Rol.ESTUDIANTE, **validated_data)
        except IntegrityError:
            if Usuario.objects.filter(email__iexact=validated_data["email"]).exists():
                raise serializers.ValidationError({"email": CORREO_YA_REGISTRADO}) from None
            raise
