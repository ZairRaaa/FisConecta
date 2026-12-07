"""Reglas de negocio de las postulaciones.

Toda creación o cambio de estado pasa por aquí. Así las reglas viven en un solo
lugar y funcionan igual desde la API, el admin de Django o un comando.
"""
from django.db import IntegrityError, transaction
from django.utils import timezone

from config.excepciones import ConflictoDeEstadoError, ReglaDeNegocioError
from notificaciones.models import Notificacion
from notificaciones.services import notificar, notificar_administradores
from ofertas.models import Oferta
from perfiles.models import PerfilEstudiante

from .models import HistorialEstado, Postulacion

Estado = Postulacion.Estado


# Lo que lee el estudiante cuando el administrador cambia su postulación
MENSAJES_ESTUDIANTE = {
    Estado.EN_REVISION: ("Tu postulación está en revisión", "{empresa} está evaluando tu perfil para «{oferta}»."),
    Estado.ENTREVISTA: ("Te invitaron a una entrevista", "{empresa} quiere conversar contigo sobre «{oferta}»."),
    Estado.SELECCIONADO: ("¡Buenas noticias! Fuiste seleccionado",
                          "{empresa} te seleccionó para «{oferta}». Revisa la propuesta."),
    Estado.NO_SELECCIONADO: ("Actualización de tu postulación",
                             "Esta vez {empresa} no continuará con tu postulación a «{oferta}». ¡Sigue postulando!"),
}


def _registrar(postulacion, anterior, nuevo, autor, comentario="", notificar_estudiante=True):
    HistorialEstado.objects.create(postulacion=postulacion, estado_anterior=anterior or "",
                                   estado_nuevo=nuevo, autor=autor, comentario=comentario)
    if notificar_estudiante and nuevo in MENSAJES_ESTUDIANTE:
        titulo, cuerpo = MENSAJES_ESTUDIANTE[nuevo]
        datos = {"empresa": postulacion.oferta.empresa.nombre_comercial, "oferta": postulacion.oferta.titulo}
        notificar(postulacion.estudiante, titulo, cuerpo.format(**datos),
                  tipo=Notificacion.Tipo.CAMBIO_ESTADO, enlace=f"/postulaciones/{postulacion.pk}")


@transaction.atomic
def postular(estudiante, oferta):
    """Crea la postulación en 'enviada' y guarda una copia del perfil técnico."""
    perfil, _ = PerfilEstudiante.objects.get_or_create(usuario=estudiante)

    faltantes = perfil.faltantes_para_postular()
    if faltantes:
        raise ReglaDeNegocioError(
            {"mensaje": "Completa tu perfil antes de postular.", "faltan": faltantes},
            codigo="perfil_incompleto",
        )
    if not Oferta.objects.visibles_para_estudiantes().filter(pk=oferta.pk).exists():
        raise ReglaDeNegocioError("Esta oferta ya no recibe postulaciones.", codigo="oferta_no_disponible")

    try:
        postulacion = Postulacion.objects.create(estudiante=estudiante, oferta=oferta,
                                                 snapshot_perfil=perfil.snapshot())
    except IntegrityError:
        raise ConflictoDeEstadoError("Ya postulaste a esta oferta.", codigo="ya_postulaste")

    _registrar(postulacion, None, Estado.ENVIADA, estudiante)
    notificar_administradores(
        "Nueva postulación",
        f"{estudiante.get_full_name() or estudiante.email} postuló a «{oferta.titulo}».",
        tipo=Notificacion.Tipo.NUEVA_POSTULACION, enlace=f"/admin/ofertas/{oferta.pk}/candidatos",
    )
    return postulacion


@transaction.atomic
def cambiar_estado(postulacion, nuevo_estado, autor, comentario="", notificar_estudiante=True):
    """El administrador mueve la postulación de etapa.

    Reglas:
    - Solo se cambian postulaciones abiertas (enviada, en revisión, entrevista).
    - Avanzar está permitido, incluso saltando etapas (enviada → seleccionado).
    - Retroceder (entrevista → en revisión) exige un comentario.
    - 'retirada' solo la puede hacer el estudiante con retirar().
    - notificar_estudiante=False cuando quien llama ya envía su propio aviso
      (por ejemplo, al programar una entrevista).
    """
    postulacion = Postulacion.objects.select_for_update().get(pk=postulacion.pk)
    actual = postulacion.estado

    if nuevo_estado == Estado.RETIRADA:
        raise ReglaDeNegocioError("Solo el estudiante puede retirar su postulación.", codigo="transicion_no_permitida")
    if not postulacion.esta_abierta:
        raise ConflictoDeEstadoError(f"La postulación ya está cerrada ('{postulacion.get_estado_display()}').",
                                     codigo="postulacion_cerrada")
    if nuevo_estado == actual:
        raise ConflictoDeEstadoError("La postulación ya está en ese estado.", codigo="mismo_estado")
    if nuevo_estado in Postulacion.ORDEN:
        retrocede = Postulacion.ORDEN.index(nuevo_estado) < Postulacion.ORDEN.index(actual)
        if retrocede and not comentario.strip():
            raise ReglaDeNegocioError("Para retroceder una etapa escribe un comentario.",
                                      codigo="comentario_obligatorio")

    postulacion.estado = nuevo_estado
    campos = ["estado", "actualizada_en"]
    # Si el administrador cambia el estado, es porque revisó el perfil
    if not postulacion.vista_por_empresa:
        postulacion.vista_por_empresa = True
        postulacion.vista_en = timezone.now()
        campos += ["vista_por_empresa", "vista_en"]
    postulacion.save(update_fields=campos)
    _registrar(postulacion, actual, nuevo_estado, autor, comentario, notificar_estudiante)
    return postulacion


@transaction.atomic
def retirar(postulacion, estudiante, motivo=""):
    """El estudiante retira su postulación mientras siga abierta."""
    postulacion = Postulacion.objects.select_for_update().get(pk=postulacion.pk)
    if not postulacion.esta_abierta:
        raise ConflictoDeEstadoError("Ya no puedes retirar esta postulación.", codigo="postulacion_cerrada")
    anterior = postulacion.estado
    postulacion.estado = Estado.RETIRADA
    postulacion.save(update_fields=["estado", "actualizada_en"])
    _registrar(postulacion, anterior, Estado.RETIRADA, estudiante, motivo)
    return postulacion


def marcar_vista(postulacion):
    """El administrador abrió el perfil del candidato ('Tu perfil fue visto')."""
    if not postulacion.vista_por_empresa:
        postulacion.vista_por_empresa = True
        postulacion.vista_en = timezone.now()
        postulacion.save(update_fields=["vista_por_empresa", "vista_en", "actualizada_en"])
    return postulacion