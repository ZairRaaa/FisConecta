from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Entrevista(models.Model):
    """Entrevista de una postulación (tarjeta 'Tu entrevista' del prototipo)."""

    class Estado(models.TextChoices):
        PROGRAMADA = "programada", "Programada"
        CONFIRMADA = "confirmada", "Confirmada"
        REPROGRAMACION_SOLICITADA = "reprogramacion_solicitada", "Reprogramación solicitada"
        REALIZADA = "realizada", "Realizada"
        NO_ASISTIO = "no_asistio", "No asistió"
        CANCELADA = "cancelada", "Cancelada"

    class Tipo(models.TextChoices):
        TECNICA = "tecnica", "Técnica"
        RRHH = "rrhh", "Recursos humanos"
        GENERAL = "general", "General"

    class Modalidad(models.TextChoices):
        VIRTUAL = "virtual", "Videollamada"
        PRESENCIAL = "presencial", "Presencial"

    class Resultado(models.TextChoices):
        APROBADO = "aprobado", "Aprobado"
        NO_APROBADO = "no_aprobado", "No aprobado"

    # Mientras esté en uno de estos estados, la entrevista sigue pendiente
    ABIERTAS = {Estado.PROGRAMADA, Estado.CONFIRMADA, Estado.REPROGRAMACION_SOLICITADA}

    postulacion = models.ForeignKey("postulaciones.Postulacion", on_delete=models.CASCADE, related_name="entrevistas")
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.TECNICA)
    inicio = models.DateTimeField()
    duracion_min = models.PositiveSmallIntegerField("duración (minutos)", default=45)
    modalidad = models.CharField(max_length=20, choices=Modalidad.choices, default=Modalidad.VIRTUAL)
    enlace_o_lugar = models.CharField(max_length=255, blank=True,
                                      help_text="Enlace de la videollamada o dirección.")
    entrevistador = models.CharField(max_length=120, blank=True, help_text="Ej.: Lucía Paredes, líder de Infraestructura")
    estado = models.CharField(max_length=30, choices=Estado.choices, default=Estado.PROGRAMADA, db_index=True)

    # Reprogramación pedida por el estudiante
    motivo_reprogramacion = models.TextField(blank=True)
    horarios_propuestos = models.JSONField(default=list, blank=True)

    # Resultado
    resultado = models.CharField(max_length=20, choices=Resultado.choices, blank=True)
    puntaje = models.PositiveSmallIntegerField(null=True, blank=True)
    comentarios = models.TextField(blank=True)
    motivo_cancelacion = models.TextField(blank=True)

    # Recordatorios ya enviados (para no repetirlos)
    recordatorio_24h_enviado = models.BooleanField(default=False)
    recordatorio_1h_enviado = models.BooleanField(default=False)

    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   related_name="entrevistas_creadas")
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["inicio"]

    def __str__(self):
        return f"Entrevista {self.get_tipo_display()} · {self.postulacion} · {self.inicio:%d/%m %H:%M}"

    @property
    def fin(self):
        return self.inicio + timedelta(minutes=self.duracion_min)

    @property
    def esta_abierta(self):
        return self.estado in self.ABIERTAS

    @property
    def ya_empezo(self):
        return timezone.now() >= self.inicio