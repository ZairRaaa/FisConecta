from django.db import models


class RegistroEgresado(models.Model):
    """Situación laboral de un egresado de la FIS (se carga por CSV, no la escribe el estudiante)."""

    class Sector(models.TextChoices):
        TI = "ti", "Tecnología"
        FINANZAS = "finanzas", "Banca y finanzas"
        ESTADO = "estado", "Sector público"
        EDUCACION = "educacion", "Educación"
        OTRO = "otro", "Otro"

    codigo = models.CharField("código del egresado", max_length=20, unique=True)
    periodo_egreso = models.CharField(max_length=7, db_index=True, help_text="Formato 2024-I o 2024-II")
    especialidad = models.CharField(max_length=80, db_index=True)
    empleado = models.BooleanField(default=False)
    trabaja_en_su_area = models.BooleanField(default=False)
    sector = models.CharField(max_length=20, choices=Sector.choices, blank=True)
    meses_hasta_empleo = models.PositiveSmallIntegerField(null=True, blank=True)
    sueldo_inicial = models.DecimalField("sueldo inicial (S/)", max_digits=8, decimal_places=2, null=True, blank=True)
    es_demo = models.BooleanField(default=False, help_text="Dato ficticio para la demostración.")
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "registro de egresado"
        verbose_name_plural = "registros de egresados"
        ordering = ["-periodo_egreso", "codigo"]

    def __str__(self):
        return f"{self.codigo} · {self.periodo_egreso} · {self.especialidad}"