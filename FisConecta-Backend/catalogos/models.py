from django.db import models
from django.utils.text import slugify

class AreaInteres(models.Model):
    # Área profesional

    nombre = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    activo = models.BooleanField(default=True)

    class Meta: 
        verbose_name = "aréa de interés"
        verbose_name_plural = "áreas de interés"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)


class Tecnologia(models.Model):
    # Tecnología del stack 

    class Categoria(models.TextChoices):
        LENGUAJE = "lenguajes", "Lenguaje"
        FRAMEWORK = "frameworks", "Framework o librería"
        BASE_DATOS = "base_datos", "Base de datos"
        HERRAMIENTA = "herramienta", "Herramienta"

    nombre = models.CharField(max_length=60, unique=True)
    categoria = models.CharField(
        max_length=20,
        choices=Categoria.choices
    )
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name= "tecnología"
        verbose_name_plural = "tecnologías"
        ordering = ["categoria", "nombre"]


    def __str__(self):
        return self.nombre