from django.core.validators import RegexValidator
from django.db import models

validar_ruc = RegexValidator(r"^(10|20)\d{9}$", "El RUC debe tener 11 dígitos y empezar con 10 o 20.")


class Empresa(models.Model):
    # Empresa que ofrece prácticas o empleos (Andina Soft, DataSur Analytics...)

    razon_social = models.CharField("razón social", max_length=150)
    nombre_comercial = models.CharField(max_length=100, help_text="Nombre que ven los estudiantes.")
    ruc = models.CharField("RUC", max_length=11, unique=True, validators=[validar_ruc])
    sector = models.CharField(max_length=80, blank=True)
    colaboradores = models.PositiveIntegerField(null=True, blank=True)
    descripcion = models.TextField("descripción", blank=True)
    sitio_web = models.URLField(blank=True)
    ubicacion = models.CharField("ubicación", max_length=100, blank=True)
    contacto_nombre = models.CharField(max_length=100, blank=True)
    contacto_email = models.EmailField(blank=True)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre_comercial"]

    def __str__(self):
        return self.nombre_comercial

    @property
    def iniciales(self):
        # Para el logo de las tarjetas
        palabras = self.nombre_comercial.split()
        return "".join(p[0] for p in palabras[:2]).upper()