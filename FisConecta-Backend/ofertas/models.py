from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from config.excepciones import ConflictoDeEstadoError, ReglaDeNegocioError


class OfertaQuerySet(models.QuerySet):
    def visibles_para_estudiantes(self):
        return self.filter(estado=Oferta.Estado.ACTIVA, fecha_limite__gte=timezone.localdate())

    def vencidas(self):
        return self.filter(estado=Oferta.Estado.ACTIVA, fecha_limite__lt=timezone.localdate())


class Oferta(models.Model):
    """Oferta de práctica o empleo publicada por la coordinación FIS."""

    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        ACTIVA = "activa", "Activa"
        CERRADA = "cerrada", "Cerrada"

    class Tipo(models.TextChoices):
        PREPROFESIONAL = "practica_preprofesional", "Práctica preprofesional"
        PROFESIONAL = "practica_profesional", "Práctica profesional"
        EMPLEO = "empleo", "Empleo"

    class Modalidad(models.TextChoices):
        PRESENCIAL = "presencial", "Presencial"
        HIBRIDO = "hibrido", "Híbrido"
        REMOTO = "remoto", "Remoto"

    # Campos que se pueden editar aunque la oferta ya esté publicada
    CAMPOS_EDITABLES_SI_ACTIVA = {"fecha_limite", "descripcion", "funciones", "requisitos", "deseable"}

    empresa = models.ForeignKey("empresas.Empresa", on_delete=models.PROTECT, related_name="ofertas")
    area = models.ForeignKey("catalogos.AreaInteres", on_delete=models.PROTECT, related_name="ofertas")
    titulo = models.CharField("título", max_length=120)
    tipo = models.CharField(max_length=30, choices=Tipo.choices, default=Tipo.PREPROFESIONAL)
    modalidad = models.CharField(max_length=20, choices=Modalidad.choices)
    ubicacion = models.CharField("ubicación", max_length=100, help_text="Ej.: Lima · Miraflores")
    duracion_meses = models.PositiveSmallIntegerField("duración (meses)", default=6)
    horas_semanales = models.PositiveSmallIntegerField(default=30)
    subvencion = models.DecimalField("subvención mensual (S/)", max_digits=8, decimal_places=2,
                                     null=True, blank=True)
    descripcion = models.TextField("descripción")
    funciones = models.TextField(help_text="Una función por línea.")
    requisitos = models.TextField(help_text="Un requisito por línea.")
    deseable = models.TextField(blank=True)
    fecha_limite = models.DateField("fecha límite")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.BORRADOR, db_index=True)
    publicada_en = models.DateTimeField(null=True, blank=True)
    cerrada_en = models.DateTimeField(null=True, blank=True)
    creada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, related_name="ofertas_creadas")
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    objects = OfertaQuerySet.as_manager()

    class Meta:
        ordering = ["fecha_limite"]
        indexes = [models.Index(fields=["estado", "fecha_limite"])]

    def __str__(self):
        return f"{self.titulo} · {self.empresa}"

    # ---------- datos calculados para las tarjetas ----------
    @property
    def dias_restantes(self):
        return (self.fecha_limite - timezone.localdate()).days

    @property
    def cierra_pronto(self):
        """True si quedan 7 días o menos (etiqueta 'Cierra pronto')."""
        return self.estado == self.Estado.ACTIVA and 0 <= self.dias_restantes <= 7

    @staticmethod
    def a_lista(texto):
        """'línea 1\nlínea 2' → ['línea 1', 'línea 2'] para mostrar viñetas."""
        return [linea.strip(" •-\t") for linea in texto.splitlines() if linea.strip(" •-\t")]

    # reglas de negocio 
    def validar_para_publicar(self):
        errores = []
        if self.fecha_limite <= timezone.localdate():
            errores.append("La fecha límite debe ser posterior a hoy.")
        if self.tipo == self.Tipo.PREPROFESIONAL and self.horas_semanales > settings.JORNADA_MAX_SEMANAL:
            errores.append(f"Una práctica preprofesional no puede pasar de "
                           f"{settings.JORNADA_MAX_SEMANAL} horas semanales.")
        if not self.a_lista(self.funciones):
            errores.append("Agrega al menos una función.")
        if not self.a_lista(self.requisitos):
            errores.append("Agrega al menos un requisito.")
        if not self.empresa.activo:
            errores.append("La empresa está inactiva.")
        if errores:
            raise ReglaDeNegocioError(errores, codigo="oferta_incompleta")

    def publicar(self):
        if self.estado != self.Estado.BORRADOR:
            raise ConflictoDeEstadoError(f"Solo se publica un borrador; esta oferta está '{self.estado}'.")
        self.validar_para_publicar()
        self.estado = self.Estado.ACTIVA
        self.publicada_en = timezone.now()
        self.save(update_fields=["estado", "publicada_en", "actualizada_en"])

    def cerrar(self):
        if self.estado != self.Estado.ACTIVA:
            raise ConflictoDeEstadoError(f"Solo se cierra una oferta activa; esta está '{self.estado}'.")
        self.estado = self.Estado.CERRADA
        self.cerrada_en = timezone.now()
        self.save(update_fields=["estado", "cerrada_en", "actualizada_en"])

    def duplicar(self, usuario):
        """Copia la oferta como un borrador nuevo, con fecha límite a 30 días."""
        copia = Oferta.objects.get(pk=self.pk)
        copia.pk = None
        copia.titulo = f"{self.titulo} (copia)"
        copia.estado = self.Estado.BORRADOR
        copia.publicada_en = None
        copia.cerrada_en = None
        copia.fecha_limite = timezone.localdate() + timedelta(days=30)
        copia.creada_por = usuario
        copia.save()
        return copia