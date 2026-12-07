from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import PerfilEstudiante


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def crear_perfil_estudiante(sender, instance, created, **kwargs):
    # Cada vez que se crea un estudiante, se le crea su perfil vacío
    if created and instance.es_estudiante:
        PerfilEstudiante.objects.get_or_create(usuario=instance)