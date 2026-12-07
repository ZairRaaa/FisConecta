from django.conf import settings
from django.db import models

from .fechas import semanas_entre


class Propuesta(models.Model):
    """Lo que la empresa le ofrece a la candidata seleccionada ('¡Fuiste seleccionada!')."""

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente de respuesta"
        ACEPTADA = "aceptada", "Aceptada"
        RECHAZADA = "rechazada", "Rechazada"

    postulacion = models.OneToOneField("postulaciones.Postulacion", on_delete=models.CASCADE, related_name="propuesta")
    fecha_inicio = models.DateField()
    duracion_meses = models.PositiveSmallIntegerField()
    horas_semanales = models.PositiveSmallIntegerField()
    horario = models.CharField(max_length=120, help_text="Ej.: Lunes a viernes, 8:00 a 14:00")
    subvencion = models.DecimalField("subvención mensual (S/)", max_digits=8, decimal_places=2)
    responder_antes_de = models.DateField()
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    motivo_rechazo = models.TextField(blank=True)
    respondida_en = models.DateTimeField(null=True, blank=True)
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   related_name="propuestas_creadas")
    creada_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Propuesta · {self.postulacion}"


class Convenio(models.Model):
    """Convenio de prácticas preprofesionales (Ley 28518): estudiante, empresa y FIS."""

    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        EN_VALIDACION = "en_validacion", "En validación"
        OBSERVADO = "observado", "Observado"
        APROBADO = "aprobado", "Aprobado"
        RECHAZADO = "rechazado", "Rechazado"
        FINALIZADO = "finalizado", "Finalizado"

    # Estados en los que se pueden editar datos y subir documentos
    EDITABLES = {Estado.BORRADOR, Estado.OBSERVADO}

    postulacion = models.OneToOneField("postulaciones.Postulacion", on_delete=models.PROTECT, related_name="convenio")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.BORRADOR, db_index=True)

    # Condiciones (vienen de la propuesta)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    horas_semanales = models.PositiveSmallIntegerField()
    horas_diarias = models.PositiveSmallIntegerField()
    horario = models.CharField(max_length=120)
    subvencion = models.DecimalField("subvención mensual (S/)", max_digits=8, decimal_places=2)

    # Tutores
    tutor_empresa_nombre = models.CharField(max_length=120, blank=True)
    tutor_empresa_cargo = models.CharField(max_length=120, blank=True)
    tutor_empresa_email = models.EmailField(blank=True)
    tutor_academico_nombre = models.CharField(max_length=120, blank=True)
    tutor_academico_email = models.EmailField(blank=True)

    # Seguro contra enfermedades y accidentes
    poliza_aseguradora = models.CharField(max_length=120, blank=True)
    poliza_numero = models.CharField(max_length=60, blank=True)
    poliza_vigente_hasta = models.DateField(null=True, blank=True)

    # Revisión de la coordinación FIS
    observaciones = models.JSONField(default=list, blank=True)
    motivo_rechazo = models.TextField(blank=True)
    enviado_en = models.DateTimeField(null=True, blank=True)
    aprobado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="convenios_aprobados")
    aprobado_en = models.DateTimeField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"Convenio · {self.postulacion.estudiante} · {self.postulacion.oferta.empresa}"

    @property
    def estudiante(self):
        return self.postulacion.estudiante

    @property
    def horas_totales(self):
        """Horas de práctica de todo el convenio (horas por semana × semanas)."""
        return round(self.horas_semanales * semanas_entre(self.fecha_inicio, self.fecha_fin))

    @property
    def es_editable(self):
        return self.estado in self.EDITABLES


def ruta_documento(instance, filename):
    return f"convenios/{instance.convenio_id}/{instance.tipo}.pdf"


class DocumentoConvenio(models.Model):
    class Tipo(models.TextChoices):
        CONVENIO_FIRMADO = "convenio_firmado", "Convenio firmado por el estudiante y la empresa"
        PLAN_APRENDIZAJE = "plan_aprendizaje", "Plan de aprendizaje"
        CONSTANCIA_MATRICULA = "constancia_matricula", "Constancia de matrícula"
        POLIZA_SEGURO = "poliza_seguro", "Póliza de seguro"
        FICHA_RUC = "ficha_ruc", "Ficha RUC de la empresa"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente de revisión"
        APROBADO = "aprobado", "Aprobado"
        OBSERVADO = "observado", "Observado"

    convenio = models.ForeignKey(Convenio, on_delete=models.CASCADE, related_name="documentos")
    tipo = models.CharField(max_length=30, choices=Tipo.choices)
    archivo = models.FileField(upload_to=ruta_documento)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    comentario = models.TextField(blank=True)
    subido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                   related_name="documentos_subidos")
    subido_en = models.DateTimeField(auto_now=True)
    revisado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name="documentos_revisados")
    revisado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["tipo"]
        constraints = [models.UniqueConstraint(fields=["convenio", "tipo"], name="un_documento_por_tipo")]

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.get_estado_display()}"


class HistorialConvenio(models.Model):
    convenio = models.ForeignKey(Convenio, on_delete=models.CASCADE, related_name="historial")
    estado_anterior = models.CharField(max_length=20, choices=Convenio.Estado.choices, blank=True)
    estado_nuevo = models.CharField(max_length=20, choices=Convenio.Estado.choices)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    comentario = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creado_en"]