from django.core.management.base import BaseCommand
from django.utils import timezone

from ofertas.models import Oferta


class Command(BaseCommand):
    help = "Cierra las ofertas activas cuya fecha límite ya pasó. Prográmalo una vez al día."

    def handle(self, *args, **options):
        cantidad = Oferta.objects.vencidas().update(
            estado=Oferta.Estado.CERRADA, cerrada_en=timezone.now()
        )
        self.stdout.write(self.style.SUCCESS(f"Ofertas cerradas: {cantidad}"))