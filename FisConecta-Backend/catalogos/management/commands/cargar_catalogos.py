from django.core.management.base import BaseCommand

from catalogos.models import AreaInteres, Tecnologia

AREAS = [
    "Desarrollo de software", "Datos e IA", "Ciberseguridad", "Redes y nube",
    "Calidad de software", "Soporte e infraestructura", "Desarrollo frontend",
    "Desarrollo móvil", "Cloud y DevOps",
]

TECNOLOGIAS = {
    Tecnologia.Categoria.LENGUAJE: ["Java", "Python", "JavaScript", "TypeScript", "SQL", "C#"],
    Tecnologia.Categoria.FRAMEWORK: ["Spring Boot", "Django", "React", "Node.js", ".NET", "Pandas"],
    Tecnologia.Categoria.BASE_DATOS: ["PostgreSQL", "MySQL", "MongoDB", "SQL Server"],
    Tecnologia.Categoria.HERRAMIENTA: ["Git", "Docker", "Postman", "Kubernetes", "Terraform", "AWS", "Azure", "GCP"],
}


class Command(BaseCommand):
    help = "Carga las áreas de interés y tecnologías del prototipo (se puede correr varias veces)."

    def handle(self, *args, **options):
        nuevas_areas = 0
        for nombre in AREAS:
            _, creada = AreaInteres.objects.get_or_create(nombre=nombre)
            nuevas_areas += creada

        nuevas_tecs = 0
        for categoria, nombres in TECNOLOGIAS.items():
            for nombre in nombres:
                _, creada = Tecnologia.objects.get_or_create(nombre=nombre, defaults={"categoria": categoria})
                nuevas_tecs += creada

        self.stdout.write(self.style.SUCCESS(
            f"Listo: {nuevas_areas} áreas y {nuevas_tecs} tecnologías nuevas."
        ))