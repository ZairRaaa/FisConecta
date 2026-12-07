"""Crear notificaciones desde cualquier parte del sistema.

Uso:  notificar(usuario, "Título", "Texto", tipo=Notificacion.Tipo.ENTREVISTA, enlace="/postulaciones/5")
"""
import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction

from .models import Notificacion

logger = logging.getLogger(__name__)


def _enviar_correo(email, titulo, cuerpo):
    try:
        send_mail(subject=f"FIS Conecta · {titulo}", message=cuerpo,
                  from_email=settings.DEFAULT_FROM_EMAIL, recipient_list=[email])
    except Exception:  # un correo fallido nunca debe romper la operación principal
        logger.exception("No se pudo enviar el correo a %s", email)


def notificar(usuario, titulo, cuerpo="", tipo=Notificacion.Tipo.GENERAL, enlace="", correo=True):
    """Guarda la notificación y, cuando la operación termine bien, envía el correo."""
    notificacion = Notificacion.objects.create(usuario=usuario, tipo=tipo, titulo=titulo,
                                               cuerpo=cuerpo, enlace=enlace)
    if correo and usuario.email:
        transaction.on_commit(lambda: _enviar_correo(usuario.email, titulo, cuerpo))
    return notificacion


def notificar_administradores(titulo, cuerpo="", tipo=Notificacion.Tipo.GENERAL, enlace="", correo=False):
    Usuario = get_user_model()
    for admin in Usuario.objects.administradores().filter(is_active=True):
        notificar(admin, titulo, cuerpo, tipo=tipo, enlace=enlace, correo=correo)