from os import environ

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import identify_hasher
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalogos.models import AreaInteres, Tecnologia
from perfiles.models import PerfilEstudiante


class Command(BaseCommand):
    help = "Prepara accesos de prueba para ambos roles a partir de hashes de contraseñas."

    @transaction.atomic
    def handle(self, *args, **options):
        user_model = get_user_model()
        cuentas = (
            ("FIS_PRUEBA_COORD_HASH", "coordinacion.prueba@fisconecta.test", "Coordinación", user_model.Rol.ADMINISTRADOR),
            ("FIS_PRUEBA_ESTUDIANTE_HASH", "estudiante.prueba@fisconecta.test", "Estudiante", user_model.Rol.ESTUDIANTE),
        )
        for variable, email, nombre, rol in cuentas:
            password_hash = environ.get(variable)
            if not password_hash:
                continue

            identify_hasher(password_hash)
            usuario, creado = user_model.objects.get_or_create(
                email=email,
                defaults={"password": password_hash, "first_name": nombre, "last_name": "Prueba", "rol": rol},
            )
            if creado and usuario.es_estudiante:
                perfil, _ = PerfilEstudiante.objects.get_or_create(usuario=usuario)
                perfil.codigo_estudiante = "FIS-PRUEBA"
                perfil.ciclo = 8
                perfil.promedio = "16.00"
                perfil.github_url = "https://github.com/octocat"
                perfil.disponible_desde = timezone.localdate()
                perfil.horas_semanales = 30
                perfil.turno = PerfilEstudiante.Turno.FLEXIBLE
                perfil.modalidades = ["remoto", "hibrido"]
                perfil.save()
                perfil.areas_interes.set(AreaInteres.objects.filter(nombre="Desarrollo de software"))
                perfil.tecnologias.set(Tecnologia.objects.filter(nombre__in=["Python", "JavaScript", "Git"]))
