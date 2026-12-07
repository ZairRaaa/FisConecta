import random
from decimal import Decimal

from django.core.management.base import BaseCommand

from reportes.models import RegistroEgresado

ESPECIALIDADES = ["Desarrollo de software", "Ciencia de datos", "Redes e infraestructura", "Ciberseguridad"]
PERIODOS = ["2022-I", "2022-II", "2023-I", "2023-II", "2024-I", "2024-II"]
SECTORES = ["ti", "ti", "ti", "finanzas", "estado", "educacion", "otro"]


class Command(BaseCommand):
    help = "Crea egresados ficticios (es_demo=True) para la pantalla de Empleabilidad."

    def add_arguments(self, parser):
        parser.add_argument("--cantidad", type=int, default=240)
        parser.add_argument("--borrar", action="store_true", help="Borra antes los datos de demostración.")

    def handle(self, *args, **opciones):
        if opciones["borrar"]:
            borrados, _ = RegistroEgresado.objects.filter(es_demo=True).delete()
            self.stdout.write(f"Borrados: {borrados}")

        azar = random.Random(42)  # semilla fija: siempre genera los mismos datos
        creados = 0
        for i in range(1, opciones["cantidad"] + 1):
            empleado = azar.random() < 0.82
            _, creado = RegistroEgresado.objects.update_or_create(
                codigo=f"DEMO-{i:04d}",
                defaults={
                    "periodo_egreso": azar.choice(PERIODOS),
                    "especialidad": azar.choice(ESPECIALIDADES),
                    "empleado": empleado,
                    "trabaja_en_su_area": empleado and azar.random() < 0.85,
                    "sector": azar.choice(SECTORES) if empleado else "",
                    "meses_hasta_empleo": azar.randint(0, 9) if empleado else None,
                    "sueldo_inicial": Decimal(azar.randrange(1800, 4600, 50)) if empleado else None,
                    "es_demo": True,
                },
            )
            creados += creado
        self.stdout.write(self.style.SUCCESS(f"Listo: {creados} egresados de demostración creados."))