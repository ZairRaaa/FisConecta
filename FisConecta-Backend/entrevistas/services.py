"""Reglas de negocio de las entrevistas."""
from django.db import transaction
from django.utils import timezone

from config.excepciones import ConflictoDeEstadoError, ReglaDeNegocioError
from notificaciones.models import Notificacion
from notificaciones.services import notificar
from postulaciones import services as postulaciones_services
from postulaciones.models import Postulacion

from .models import Entrevista

Estado = Entrevista.Estado


def _texto_fecha(entrevista):
    local = timezone.localtime(entrevista.inicio)
    return f"{local:%d/%m/%Y} a las {local:%H:%M}"


def _avisar_estudiante(entrevista, titulo, cuerpo, tipo=Notificacion.Tipo.ENTREVISTA):
    notificar(entrevista.postulacion.estudiante, titulo, cuerpo, tipo=tipo,
              enlace=f"/postulaciones/{entrevista.postulacion_id}")


def _avisar_admin(entrevista, titulo, cuerpo):
    if entrevista.creada_por:
        notificar(entrevista.creada_por, titulo, cuerpo, tipo=Notificacion.Tipo.ENTREVISTA,
                  enlace=f"/admin/entrevistas/{entrevista.pk}", correo=False)


def _exigir_estado(entrevista, permitidos, accion):
    if entrevista.estado not in permitidos:
        raise ConflictoDeEstadoError(
            f"No se puede {accion}: la entrevista está '{entrevista.get_estado_display()}'.",
            codigo="estado_entrevista_invalido",
        )


@transaction.atomic
def programar(postulacion, autor, **datos):
    """Crea la entrevista y pasa la postulación a 'entrevista' si aún no lo estaba."""
    postulacion = Postulacion.objects.select_for_update().get(pk=postulacion.pk)
    if not postulacion.esta_abierta:
        raise ConflictoDeEstadoError("La postulación ya está cerrada.", codigo="postulacion_cerrada")
    if postulacion.entrevistas.filter(estado__in=Entrevista.ABIERTAS).exists():
        raise ConflictoDeEstadoError("Esta postulación ya tiene una entrevista pendiente. Reprográmala.",
                                     codigo="entrevista_pendiente")
    if datos["inicio"] <= timezone.now():
        raise ReglaDeNegocioError("La entrevista debe ser en el futuro.", codigo="fecha_pasada")

    entrevista = Entrevista.objects.create(postulacion=postulacion, creada_por=autor, **datos)

    if postulacion.estado != Postulacion.Estado.ENTREVISTA:
        postulaciones_services.cambiar_estado(postulacion, Postulacion.Estado.ENTREVISTA, autor,
                                              comentario="Entrevista programada", notificar_estudiante=False)

    oferta = postulacion.oferta
    _avisar_estudiante(
        entrevista, "Te invitaron a una entrevista",
        f"{oferta.empresa.nombre_comercial} te espera el {_texto_fecha(entrevista)} "
        f"({entrevista.get_modalidad_display()}) para «{oferta.titulo}». Confirma tu asistencia.",
    )
    return entrevista


@transaction.atomic
def confirmar(entrevista):
    entrevista = Entrevista.objects.select_for_update().get(pk=entrevista.pk)
    _exigir_estado(entrevista, {Estado.PROGRAMADA}, "confirmar")
    entrevista.estado = Estado.CONFIRMADA
    entrevista.save(update_fields=["estado", "actualizada_en"])
    _avisar_admin(entrevista, "Asistencia confirmada",
                  f"{entrevista.postulacion.estudiante.get_full_name()} confirmó la entrevista del "
                  f"{_texto_fecha(entrevista)}.")
    return entrevista


@transaction.atomic
def solicitar_reprogramacion(entrevista, motivo, horarios_propuestos):
    entrevista = Entrevista.objects.select_for_update().get(pk=entrevista.pk)
    _exigir_estado(entrevista, {Estado.PROGRAMADA, Estado.CONFIRMADA}, "pedir reprogramación")
    if entrevista.ya_empezo:
        raise ReglaDeNegocioError("La entrevista ya empezó.", codigo="entrevista_iniciada")
    entrevista.estado = Estado.REPROGRAMACION_SOLICITADA
    entrevista.motivo_reprogramacion = motivo
    entrevista.horarios_propuestos = horarios_propuestos
    entrevista.save(update_fields=["estado", "motivo_reprogramacion", "horarios_propuestos", "actualizada_en"])
    _avisar_admin(entrevista, "Piden reprogramar una entrevista",
                  f"{entrevista.postulacion.estudiante.get_full_name()}: {motivo}")
    return entrevista


@transaction.atomic
def reprogramar(entrevista, nuevo_inicio, enlace_o_lugar=None):
    entrevista = Entrevista.objects.select_for_update().get(pk=entrevista.pk)
    _exigir_estado(entrevista, Entrevista.ABIERTAS, "reprogramar")
    if nuevo_inicio <= timezone.now():
        raise ReglaDeNegocioError("La nueva fecha debe ser en el futuro.", codigo="fecha_pasada")
    entrevista.inicio = nuevo_inicio
    if enlace_o_lugar is not None:
        entrevista.enlace_o_lugar = enlace_o_lugar
    entrevista.estado = Estado.PROGRAMADA  # el estudiante debe confirmar otra vez
    entrevista.recordatorio_24h_enviado = False
    entrevista.recordatorio_1h_enviado = False
    entrevista.save()
    _avisar_estudiante(entrevista, "Tu entrevista cambió de fecha",
                       f"Nueva fecha: {_texto_fecha(entrevista)}. Confirma tu asistencia.")
    return entrevista


@transaction.atomic
def cancelar(entrevista, motivo=""):
    entrevista = Entrevista.objects.select_for_update().get(pk=entrevista.pk)
    _exigir_estado(entrevista, Entrevista.ABIERTAS, "cancelar")
    entrevista.estado = Estado.CANCELADA
    entrevista.motivo_cancelacion = motivo
    entrevista.save(update_fields=["estado", "motivo_cancelacion", "actualizada_en"])
    _avisar_estudiante(entrevista, "Tu entrevista fue cancelada", motivo or "La empresa canceló la entrevista.")
    return entrevista


@transaction.atomic
def marcar_no_asistio(entrevista):
    entrevista = Entrevista.objects.select_for_update().get(pk=entrevista.pk)
    _exigir_estado(entrevista, {Estado.PROGRAMADA, Estado.CONFIRMADA}, "marcar inasistencia")
    if not entrevista.ya_empezo:
        raise ReglaDeNegocioError("La entrevista todavía no empieza.", codigo="entrevista_no_iniciada")
    entrevista.estado = Estado.NO_ASISTIO
    entrevista.save(update_fields=["estado", "actualizada_en"])
    return entrevista


@transaction.atomic
def registrar_resultado(entrevista, autor, resultado, puntaje=None, comentarios="", avanzar=False):
    """Marca la entrevista como realizada. Con avanzar=True, mueve la postulación:
    aprobado → seleccionado, no aprobado → no seleccionado."""
    entrevista = Entrevista.objects.select_for_update().get(pk=entrevista.pk)
    _exigir_estado(entrevista, {Estado.PROGRAMADA, Estado.CONFIRMADA}, "registrar el resultado")
    if not entrevista.ya_empezo:
        raise ReglaDeNegocioError("No puedes registrar el resultado antes de la entrevista.",
                                  codigo="entrevista_no_iniciada")
    entrevista.estado = Estado.REALIZADA
    entrevista.resultado = resultado
    entrevista.puntaje = puntaje
    entrevista.comentarios = comentarios
    entrevista.save(update_fields=["estado", "resultado", "puntaje", "comentarios", "actualizada_en"])

    if avanzar:
        nuevo = (Postulacion.Estado.SELECCIONADO if resultado == Entrevista.Resultado.APROBADO
                 else Postulacion.Estado.NO_SELECCIONADO)
        postulaciones_services.cambiar_estado(entrevista.postulacion, nuevo, autor,
                                              comentario=f"Resultado de entrevista: {entrevista.get_resultado_display()}")
    return entrevista