from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def ruta_cv(instance, filename):
    """Guarda el CV en media/cvs/<id_usuario>/cv.pdf (un CV por estudiante)."""
    return f"cvs/{instance.usuario_id}/cv.pdf"


class PerfilEstudiante(models.Model):
    """Perfil técnico del estudiante (pantalla Mi perfil)."""

    class Turno(models.TextChoices):
        MANANA = "manana", "Mañanas"
        TARDE = "tarde", "Tardes"
        FLEXIBLE = "flexible", "Flexible"

    class EstadoBusqueda(models.TextChoices):
        DISPONIBLE = "disponible", "Disponible para prácticas"
        NO_DISPONIBLE = "no_disponible", "No disponible"

    MODALIDADES_VALIDAS = {"presencial", "hibrido", "remoto"}

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")

    # Datos académicos
    codigo_estudiante = models.CharField("código de estudiante", max_length=20, blank=True)
    ciclo = models.PositiveSmallIntegerField(null=True, blank=True,
                                             validators=[MinValueValidator(1), MaxValueValidator(12)])
    promedio = models.DecimalField("promedio ponderado", max_digits=4, decimal_places=2, null=True, blank=True,
                                   validators=[MinValueValidator(0), MaxValueValidator(20)])
    egreso_estimado = models.DateField(null=True, blank=True)

    # Intereses y stack
    areas_interes = models.ManyToManyField("catalogos.AreaInteres", blank=True, related_name="estudiantes")
    tecnologias = models.ManyToManyField("catalogos.Tecnologia", blank=True, related_name="estudiantes")

    # GitHub y CV
    github_url = models.URLField("GitHub", blank=True)
    github_verificado = models.BooleanField(default=False)
    github_repos_publicos = models.PositiveIntegerField(null=True, blank=True)
    cv = models.FileField(upload_to=ruta_cv, blank=True)
    cv_subido_en = models.DateTimeField(null=True, blank=True)

    # Disponibilidad
    disponible_desde = models.DateField(null=True, blank=True)
    horas_semanales = models.PositiveSmallIntegerField(null=True, blank=True)
    turno = models.CharField(max_length=10, choices=Turno.choices, blank=True)
    modalidades = models.JSONField(default=list, blank=True, help_text='Ej.: ["hibrido", "remoto"]')
    estado_busqueda = models.CharField(max_length=20, choices=EstadoBusqueda.choices,
                                       default=EstadoBusqueda.DISPONIBLE)

    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "perfil de estudiante"
        verbose_name_plural = "perfiles de estudiantes"

    def __str__(self):
        return f"Perfil de {self.usuario}"

    # ---------- completitud (barra "Perfil completo 80%") ----------
    # Cada sección vale un peso; la suma es 100.


    # Pesos de las secciones
    SECCIONES = [
        ("datos_academicos", "Datos académicos", 20),
        ("areas_interes", "Áreas de interés", 15),
        ("tecnologias", "Tecnologías", 20),
        ("github", "GitHub", 15),
        ("disponibilidad", "Disponibilidad", 10),
        ("cv", "CV en PDF", 20),
    ]

    def secciones_completas(self):
        return {
            "datos_academicos": bool(self.codigo_estudiante and self.ciclo and self.promedio is not None),
            "areas_interes": self.areas_interes.exists(),
            "tecnologias": self.tecnologias.count() >= 3,
            "github": bool(self.github_url),
            "disponibilidad": bool(self.disponible_desde and self.horas_semanales),
            "cv": bool(self.cv),
        }

    def completitud(self):
        estado = self.secciones_completas()
        porcentaje = sum(peso for clave, _, peso in self.SECCIONES if estado[clave])
        return {
            "porcentaje": porcentaje,
            "completas": [nombre for clave, nombre, _ in self.SECCIONES if estado[clave]],
            "pendientes": [nombre for clave, nombre, _ in self.SECCIONES if not estado[clave]],
        }

    #  requisito para postular 
    OBLIGATORIAS_PARA_POSTULAR = ["datos_academicos", "tecnologias", "github"]

    def faltantes_para_postular(self):
        estado = self.secciones_completas()
        nombres = dict((clave, nombre) for clave, nombre, _ in self.SECCIONES)
        return [nombres[c] for c in self.OBLIGATORIAS_PARA_POSTULAR if not estado[c]]

    def snapshot(self):
        """Copia del perfil técnico que se guarda al postular."""
        return {
            "nombre": self.usuario.get_full_name(),
            "email": self.usuario.email,
            "codigo_estudiante": self.codigo_estudiante,
            "ciclo": self.ciclo,
            "promedio": str(self.promedio) if self.promedio is not None else None,
            "areas_interes": list(self.areas_interes.values_list("nombre", flat=True)),
            "tecnologias": list(self.tecnologias.values_list("nombre", flat=True)),
            "github_url": self.github_url,
            "github_repos_publicos": self.github_repos_publicos,
            "cv_url": self.cv.url if self.cv else None,
            "disponible_desde": self.disponible_desde.isoformat() if self.disponible_desde else None,
            "horas_semanales": self.horas_semanales,
            "modalidades": self.modalidades,
        }