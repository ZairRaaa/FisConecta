from django.conf import settings
from django.db import models


class Notificacion(models.Model):
    """Aviso para un usuario: campana de Inicio y aviso '¡Buenas noticias!'."""

    class Tipo(models.TextChoices):
        NUEVA_POSTULACION = "nueva_postulacion", "Nueva postulación"
        CAMBIO_ESTADO = "cambio_estado", "Cambio de estado"
        ENTREVISTA = "entrevista", "Entrevista"
        RECORDATORIO = "recordatorio", "Recordatorio"
        GENERAL = "general", "General"

        # Feature: Convenios
        CONVENIO = "convenio", "Convenio de prácticas"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notificaciones")
    tipo = models.CharField(max_length=30, choices=Tipo.choices, default=Tipo.GENERAL)
    titulo = models.CharField(max_length=120)
    cuerpo = models.TextField(blank=True)
    enlace = models.CharField(max_length=200, blank=True, help_text="Ruta del frontend, ej.: /postulaciones/5")
    leida = models.BooleanField(default=False, db_index=True)
    leida_en = models.DateTimeField(null=True, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "notificación"
        verbose_name_plural = "notificaciones"
        ordering = ["-creada_en"]
        indexes = [models.Index(fields=["usuario", "leida"])]

    def __str__(self):
        return f"{self.usuario} · {self.titulo}"