"""Reglas de la Ley 28518 y de la FIS para las prácticas preprofesionales.

Los valores vienen de settings.py (RMV_VIGENTE, JORNADA_MAX_SEMANAL, etc.),
así se actualizan sin tocar el código.
"""
from decimal import ROUND_UP, Decimal

from django.conf import settings
from django.utils import timezone

from .models import Convenio, DocumentoConvenio


def subvencion_minima(horas_semanales):
    """1 RMV con jornada completa (30 h); proporcional si la jornada es menor."""
    horas = min(horas_semanales, settings.JORNADA_MAX_SEMANAL)
    minimo = Decimal(settings.RMV_VIGENTE) * horas / settings.JORNADA_MAX_SEMANAL
    return minimo.quantize(Decimal("0.01"), rounding=ROUND_UP)


def errores_condiciones(horas_semanales, subvencion, horas_diarias=None):
    """Errores de jornada y subvención. Se usa al crear la propuesta y al validar el convenio."""
    errores = []
    if horas_semanales > settings.JORNADA_MAX_SEMANAL:
        errores.append(f"La jornada semanal no puede pasar de {settings.JORNADA_MAX_SEMANAL} horas.")
    if horas_diarias is not None and horas_diarias > settings.JORNADA_MAX_DIARIA:
        errores.append(f"La jornada diaria no puede pasar de {settings.JORNADA_MAX_DIARIA} horas.")
    minimo = subvencion_minima(horas_semanales)
    if Decimal(subvencion) < minimo:
        errores.append(f"Con {horas_semanales} h semanales la subvención mínima es S/ {minimo}.")
    return errores


def _regla(clave, nombre, ok, detalle):
    return {"regla": clave, "nombre": nombre, "ok": ok, "detalle": detalle}


def checklist(convenio):
    """Lista de chequeo que ve la coordinación FIS antes de aprobar."""
    hoy = timezone.localdate()
    reglas = []

    reglas.append(_regla(
        "jornada", "Jornada máxima",
        convenio.horas_semanales <= settings.JORNADA_MAX_SEMANAL and convenio.horas_diarias <= settings.JORNADA_MAX_DIARIA,
        f"{convenio.horas_diarias} h diarias y {convenio.horas_semanales} h semanales "
        f"(máximo {settings.JORNADA_MAX_DIARIA} y {settings.JORNADA_MAX_SEMANAL}).",
    ))

    minimo = subvencion_minima(convenio.horas_semanales)
    reglas.append(_regla(
        "subvencion", "Subvención mínima", convenio.subvencion >= minimo,
        f"S/ {convenio.subvencion} (mínimo S/ {minimo} con RMV de S/ {settings.RMV_VIGENTE}).",
    ))

    reglas.append(_regla(
        "horas_minimas", "Horas mínimas de práctica", convenio.horas_totales >= settings.HORAS_MINIMAS_PRACTICA,
        f"{convenio.horas_totales} h en total (mínimo {settings.HORAS_MINIMAS_PRACTICA} h).",
    ))

    cruce = Convenio.objects.filter(
        postulacion__estudiante=convenio.estudiante, estado=Convenio.Estado.APROBADO,
        fecha_inicio__lte=convenio.fecha_fin, fecha_fin__gte=convenio.fecha_inicio,
    ).exclude(pk=convenio.pk).exists()
    fechas_ok = convenio.fecha_inicio < convenio.fecha_fin and not cruce
    reglas.append(_regla(
        "fechas", "Fechas válidas", fechas_ok,
        "Se cruza con otro convenio aprobado." if cruce else
        f"Del {convenio.fecha_inicio:%d/%m/%Y} al {convenio.fecha_fin:%d/%m/%Y}.",
    ))

    seguro_ok = bool(convenio.poliza_aseguradora and convenio.poliza_numero and convenio.poliza_vigente_hasta
                     and convenio.poliza_vigente_hasta >= convenio.fecha_fin)
    reglas.append(_regla(
        "seguro", "Seguro vigente", seguro_ok,
        "La póliza cubre todo el convenio." if seguro_ok else
        "Falta la póliza o no cubre hasta la fecha de fin del convenio.",
    ))

    tutores_ok = bool(convenio.tutor_empresa_nombre and convenio.tutor_empresa_email
                      and convenio.tutor_academico_nombre and convenio.tutor_academico_email)
    reglas.append(_regla("tutores", "Tutores asignados", tutores_ok,
                         "Tutor de la empresa y tutor académico con correo." if tutores_ok else
                         "Falta el nombre o correo de algún tutor."))

    aprobados = set(convenio.documentos.filter(estado=DocumentoConvenio.Estado.APROBADO).values_list("tipo", flat=True))
    faltan = [t.label for t in DocumentoConvenio.Tipo if t.value not in aprobados]
    reglas.append(_regla("documentos", "Documentos aprobados", not faltan,
                         "Los 5 documentos están aprobados." if not faltan else "Faltan: " + "; ".join(faltan) + "."))

    reglas.append(_regla("inicio", "Inicio no vencido", convenio.fecha_inicio >= hoy,
                         "El convenio aún no empieza." if convenio.fecha_inicio >= hoy else
                         "La fecha de inicio ya pasó: corrígela antes de aprobar."))
    return reglas