from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from entrevistas.models import Entrevista
from entrevistas.services import _texto_fecha
from notificaciones.models import Notificacion
from notificaciones.services import notificar


class Command(BaseCommand):
    help = "Envía recordatorios 24 h y 1 h antes de cada entrevista. Prográmalo cada 10–15 minutos."

    def handle(self, *args, **options):
        ahora = timezone.now()
        pendientes = Entrevista.objects.filter(
            estado__in=[Entrevista.Estado.PROGRAMADA, Entrevista.Estado.CONFIRMADA], inicio__gt=ahora,
        ).select_related("postulacion__estudiante", "postulacion__oferta")

        enviados = 0
        for entrevista in pendientes.filter(inicio__lte=ahora + timedelta(hours=1), recordatorio_1h_enviado=False):
            self._recordar(entrevista, "Tu entrevista empieza en 1 hora")
            entrevista.recordatorio_1h_enviado = True
            entrevista.recordatorio_24h_enviado = True  # ya no tiene sentido el de 24 h
            entrevista.save(update_fields=["recordatorio_1h_enviado", "recordatorio_24h_enviado"])
            enviados += 1

        for entrevista in pendientes.filter(inicio__lte=ahora + timedelta(hours=24), recordatorio_24h_enviado=False):
            self._recordar(entrevista, "Mañana tienes una entrevista")
            entrevista.recordatorio_24h_enviado = True
            entrevista.save(update_fields=["recordatorio_24h_enviado"])
            enviados += 1

        self.stdout.write(self.style.SUCCESS(f"Recordatorios enviados: {enviados}"))

    def _recordar(self, entrevista, titulo):
        notificar(
            entrevista.postulacion.estudiante, titulo,
            f"«{entrevista.postulacion.oferta.titulo}» el {_texto_fecha(entrevista)}. "
            f"{entrevista.get_modalidad_display()}: {entrevista.enlace_o_lugar}",
            tipo=Notificacion.Tipo.RECORDATORIO, enlace=f"/postulaciones/{entrevista.postulacion_id}",
        )