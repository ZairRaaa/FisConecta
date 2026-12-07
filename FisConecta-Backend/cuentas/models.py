from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

class UsuarioManager(BaseUserManager):
    # Usamos correo como identificador 

    use_in_migrations= True

    # Función inicializar usuario
    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("El correo es obligatorio")
        email = self.normalize_email(email).lower()
        user = self.model(email = email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    # Función para crear usuario 
    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("rol", Usuario.Rol.ESTUDIANTE)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("rol", Usuario.Rol.ADMINISTRADOR)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("El superusuario debe tener is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("El superusuario debe tener is_superuser=True.")
        return self._create_user(email, password, **extra_fields)

    def estudiantes(self):
        return self.filter(rol=Usuario.Rol.ESTUDIANTE)

    def administradores(self):
        return self.filter(rol=Usuario.Rol.ADMINISTRADOR)
    
class Usuario(AbstractUser):
    #Usuario FIS
    class Rol(models.TextChoices):
        ESTUDIANTE = "estudiante", "Estudiante"
        ADMINISTRADOR = "administrador", "Administrador (coordinación FIS)"

    username = None  # se reemplaza por el correo
    
    # Validar proximamente correo microsoft
    email = models.EmailField(
        "Correo electrónico",
        unique=True
    )
    
    rol = models.CharField(
        max_length=20,
        choices=Rol.choices,
        default=Rol.ESTUDIANTE,
        db_index=True,
    )


    telefono = models.CharField("teléfono", max_length=20, blank=True)
    fecha_nacimiento = models.DateField("fecha de nacimiento", null=True, blank=True)
    correo_verificado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.get_full_name() or self.email} ({self.get_rol_display()})"

    @property
    def es_estudiante(self):
        return self.rol == self.Rol.ESTUDIANTE

    @property
    def es_administrador(self):
        return self.rol == self.Rol.ADMINISTRADOR
