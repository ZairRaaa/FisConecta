from django.conf import settings
from django.db import models


class Postulacion(models.Model):
    """Un estudiante postula a una oferta. El centro del flujo de FIS Conecta."""

    class Estado(models.TextChoices):
        ENVIADA = "enviada", "Enviada"
        EN_REVISION = "en_revision", "En revisión"
        ENTREVISTA = "entrevista", "Entrevista"
        SELECCIONADO = "seleccionado", "Seleccionado"
        NO_SELECCIONADO = "no_seleccionado", "No seleccionado"
        RETIRADA = "retirada", "Retirada"

    # Etapas en orden: sirven para saber si un cambio avanza o retrocede
    ORDEN = [Estado.ENVIADA, Estado.EN_REVISION, Estado.ENTREVISTA, Estado.SELECCIONADO]
    # Estados en los que la postulación sigue abierta (se puede cambiar)
    ABIERTOS = {Estado.ENVIADA, Estado.EN_REVISION, Estado.ENTREVISTA}

    PROXIMO_PASO = {
        Estado.ENVIADA: "La empresa aún no revisa tu perfil.",
        Estado.EN_REVISION: "La empresa está evaluando tu perfil.",
        Estado.ENTREVISTA: "Tienes una entrevista: revisa la fecha y confirma tu asistencia.",
        Estado.SELECCIONADO: "¡Fuiste seleccionado! Revisa la propuesta.",
        Estado.NO_SELECCIONADO: "Esta vez no fuiste seleccionado. Sigue postulando.",
        Estado.RETIRADA: "Retiraste esta postulación.",
    }

    estudiante = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                   related_name="postulaciones")
    oferta = models.ForeignKey("ofertas.Oferta", on_delete=models.PROTECT, related_name="postulaciones")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.ENVIADA, db_index=True)
    snapshot_perfil = models.JSONField(default=dict, help_text="Perfil técnico tal como estaba al postular.")
    vista_por_empresa = models.BooleanField(default=False)
    vista_en = models.DateTimeField(null=True, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "postulación"
        verbose_name_plural = "postulaciones"
        ordering = ["-creada_en"]
        constraints = [
            models.UniqueConstraint(fields=["estudiante", "oferta"], name="una_postulacion_por_oferta"),
        ]

    def __str__(self):
        return f"{self.estudiante} → {self.oferta.titulo} ({self.get_estado_display()})"

    @property
    def esta_abierta(self):
        return self.estado in self.ABIERTOS

    @property
    def proximo_paso(self):
        return self.PROXIMO_PASO.get(self.estado, "")


class HistorialEstado(models.Model):
    """Cada cambio de estado queda registrado: quién, cuándo, de qué a qué y por qué."""

    postulacion = models.ForeignKey(Postulacion, on_delete=models.CASCADE, related_name="historial")
    estado_anterior = models.CharField(max_length=20, choices=Postulacion.Estado.choices, blank=True)
    estado_nuevo = models.CharField(max_length=20, choices=Postulacion.Estado.choices)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    comentario = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "cambio de estado"
        verbose_name_plural = "historial de estados"
        ordering = ["creado_en"]

    def __str__(self):
        return f"{self.estado_anterior or '—'} → {self.estado_nuevo}"