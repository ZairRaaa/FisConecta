"""Reglas de negocio de la propuesta y del convenio de prácticas."""
from django.db import transaction
from django.utils import timezone

from config.excepciones import ConflictoDeEstadoError, ReglaDeNegocioError
from notificaciones.models import Notificacion
from notificaciones.services import notificar, notificar_administradores
from postulaciones.models import Postulacion

from . import validadores
from .fechas import sumar_meses
from .models import Convenio, DocumentoConvenio, HistorialConvenio, Propuesta

E = Convenio.Estado


# ---------------------------------------------------------------- propuesta
@transaction.atomic
def crear_propuesta(postulacion, autor, **datos):
    if postulacion.estado != Postulacion.Estado.SELECCIONADO:
        raise ConflictoDeEstadoError("Solo se envía propuesta a una postulación seleccionada.",
                                     codigo="postulacion_no_seleccionada")
    if Propuesta.objects.filter(postulacion=postulacion).exists():
        raise ConflictoDeEstadoError("Esta postulación ya tiene una propuesta.", codigo="propuesta_existente")
    hoy = timezone.localdate()
    errores = validadores.errores_condiciones(datos["horas_semanales"], datos["subvencion"])
    if datos["fecha_inicio"] <= hoy:
        errores.append("La fecha de inicio debe ser futura.")
    if not hoy <= datos["responder_antes_de"] <= datos["fecha_inicio"]:
        errores.append("La fecha para responder debe estar entre hoy y el inicio de la práctica.")
    if errores:
        raise ReglaDeNegocioError(errores, codigo="propuesta_invalida")

    propuesta = Propuesta.objects.create(postulacion=postulacion, creada_por=autor, **datos)
    notificar(postulacion.estudiante, "Recibiste una propuesta de prácticas",
              f"{postulacion.oferta.empresa.nombre_comercial} te ofrece S/ {propuesta.subvencion} mensuales "
              f"desde el {propuesta.fecha_inicio:%d/%m/%Y}. Responde antes del {propuesta.responder_antes_de:%d/%m/%Y}.",
              tipo=Notificacion.Tipo.CONVENIO, enlace=f"/postulaciones/{postulacion.pk}")
    return propuesta


def _exigir_pendiente(propuesta):
    if propuesta.estado != Propuesta.Estado.PENDIENTE:
        raise ConflictoDeEstadoError("Esta propuesta ya fue respondida.", codigo="propuesta_respondida")
    if propuesta.responder_antes_de < timezone.localdate():
        raise ReglaDeNegocioError("El plazo para responder la propuesta ya venció.", codigo="propuesta_vencida")


@transaction.atomic
def aceptar_propuesta(propuesta, estudiante):
    """El estudiante acepta: la propuesta pasa a 'aceptada' y nace el convenio en borrador."""
    propuesta = Propuesta.objects.select_for_update().get(pk=propuesta.pk)
    _exigir_pendiente(propuesta)
    propuesta.estado = Propuesta.Estado.ACEPTADA
    propuesta.respondida_en = timezone.now()
    propuesta.save(update_fields=["estado", "respondida_en"])

    dias_por_semana = 5
    convenio = Convenio.objects.create(
        postulacion=propuesta.postulacion,
        fecha_inicio=propuesta.fecha_inicio,
        fecha_fin=sumar_meses(propuesta.fecha_inicio, propuesta.duracion_meses),
        horas_semanales=propuesta.horas_semanales,
        horas_diarias=-(-propuesta.horas_semanales // dias_por_semana),  # redondeo hacia arriba
        horario=propuesta.horario,
        subvencion=propuesta.subvencion,
    )
    _historial(convenio, "", E.BORRADOR, estudiante, "Propuesta aceptada")
    notificar_administradores("Propuesta aceptada",
                              f"{estudiante.get_full_name()} aceptó la propuesta. Ya puede completar su convenio.",
                              tipo=Notificacion.Tipo.CONVENIO, enlace=f"/admin/convenios/{convenio.pk}")
    return convenio


@transaction.atomic
def rechazar_propuesta(propuesta, estudiante, motivo=""):
    propuesta = Propuesta.objects.select_for_update().get(pk=propuesta.pk)
    _exigir_pendiente(propuesta)
    propuesta.estado = Propuesta.Estado.RECHAZADA
    propuesta.motivo_rechazo = motivo
    propuesta.respondida_en = timezone.now()
    propuesta.save(update_fields=["estado", "motivo_rechazo", "respondida_en"])
    notificar_administradores("Propuesta rechazada", f"{estudiante.get_full_name()} rechazó la propuesta. {motivo}",
                              tipo=Notificacion.Tipo.CONVENIO)
    return propuesta


# ---------------------------------------------------------------- convenio
def _historial(convenio, anterior, nuevo, autor, comentario=""):
    HistorialConvenio.objects.create(convenio=convenio, estado_anterior=anterior, estado_nuevo=nuevo,
                                     autor=autor, comentario=comentario)


def _cambiar(convenio, permitidos, nuevo, autor, comentario="", **campos):
    """Cambia el estado del convenio si el estado actual lo permite y deja historial."""
    convenio = Convenio.objects.select_for_update().get(pk=convenio.pk)
    if convenio.estado not in permitidos:
        raise ConflictoDeEstadoError(f"No se puede pasar a '{nuevo}': el convenio está '{convenio.get_estado_display()}'.",
                                     codigo="estado_convenio_invalido")
    anterior = convenio.estado
    convenio.estado = nuevo
    for nombre, valor in campos.items():
        setattr(convenio, nombre, valor)
    convenio.save()
    _historial(convenio, anterior, nuevo, autor, comentario)
    return convenio


def _avisar_estudiante(convenio, titulo, cuerpo):
    notificar(convenio.estudiante, titulo, cuerpo, tipo=Notificacion.Tipo.CONVENIO,
              enlace=f"/convenios/{convenio.pk}")


@transaction.atomic
def subir_documento(convenio, tipo, archivo, usuario):
    if not convenio.es_editable:
        raise ConflictoDeEstadoError("Solo se suben documentos con el convenio en borrador u observado.",
                                     codigo="convenio_no_editable")
    documento = DocumentoConvenio.objects.filter(convenio=convenio, tipo=tipo).first()
    if documento:
        documento.archivo.delete(save=False)  # reemplaza el archivo anterior
    else:
        documento = DocumentoConvenio(convenio=convenio, tipo=tipo)
    documento.archivo = archivo
    documento.estado = DocumentoConvenio.Estado.PENDIENTE
    documento.comentario = ""
    documento.subido_por = usuario
    documento.revisado_por = None
    documento.revisado_en = None
    documento.save()
    return documento


@transaction.atomic
def enviar_a_validacion(convenio, estudiante):
    subidos = dict(convenio.documentos.values_list("tipo", "estado"))
    faltan = [t.label for t in DocumentoConvenio.Tipo if t.value not in subidos]
    observados = [DocumentoConvenio.Tipo(t).label for t, e in subidos.items() if e == DocumentoConvenio.Estado.OBSERVADO]
    if faltan or observados:
        raise ReglaDeNegocioError({"faltan": faltan, "observados_sin_corregir": observados},
                                  codigo="documentos_incompletos")
    convenio = _cambiar(convenio, Convenio.EDITABLES, E.EN_VALIDACION, estudiante, enviado_en=timezone.now())
    notificar_administradores("Convenio por validar",
                              f"{estudiante.get_full_name()} envió su convenio a validación.",
                              tipo=Notificacion.Tipo.CONVENIO, enlace=f"/admin/convenios/{convenio.pk}")
    return convenio


@transaction.atomic
def revisar_documento(documento, admin, estado, comentario=""):
    if documento.convenio.estado != E.EN_VALIDACION:
        raise ConflictoDeEstadoError("Los documentos se revisan con el convenio en validación.",
                                     codigo="estado_convenio_invalido")
    if estado == DocumentoConvenio.Estado.OBSERVADO and not comentario.strip():
        raise ReglaDeNegocioError("Explica qué hay que corregir en el documento.", codigo="comentario_obligatorio")
    documento.estado = estado
    documento.comentario = comentario
    documento.revisado_por = admin
    documento.revisado_en = timezone.now()
    documento.save(update_fields=["estado", "comentario", "revisado_por", "revisado_en"])
    return documento


@transaction.atomic
def observar(convenio, admin, observaciones):
    convenio = _cambiar(convenio, {E.EN_VALIDACION}, E.OBSERVADO, admin, "; ".join(observaciones),
                        observaciones=observaciones)
    _avisar_estudiante(convenio, "Tu convenio tiene observaciones",
                       "Corrige lo siguiente y vuelve a enviarlo: " + "; ".join(observaciones))
    return convenio


@transaction.atomic
def aprobar(convenio, admin):
    fallas = [r for r in validadores.checklist(convenio) if not r["ok"]]
    if fallas:
        raise ReglaDeNegocioError({"mensaje": "El convenio no cumple todas las reglas.", "reglas": fallas},
                                  codigo="checklist_incompleto")
    convenio = _cambiar(convenio, {E.EN_VALIDACION}, E.APROBADO, admin, "Aprobado por la coordinación FIS",
                        aprobado_por=admin, aprobado_en=timezone.now(), observaciones=[])
    _avisar_estudiante(convenio, "¡Tu convenio fue aprobado!",
                       f"Tus prácticas empiezan el {convenio.fecha_inicio:%d/%m/%Y}. ¡Éxitos!")
    return convenio


@transaction.atomic
def rechazar(convenio, admin, motivo):
    convenio = _cambiar(convenio, {E.EN_VALIDACION, E.OBSERVADO}, E.RECHAZADO, admin, motivo, motivo_rechazo=motivo)
    _avisar_estudiante(convenio, "Tu convenio fue rechazado", motivo)
    return convenio


@transaction.atomic
def finalizar(convenio, admin):
    if convenio.fecha_fin > timezone.localdate():
        raise ReglaDeNegocioError("El convenio todavía no termina.", codigo="convenio_vigente")
    return _cambiar(convenio, {E.APROBADO}, E.FINALIZADO, admin, "Prácticas concluidas")