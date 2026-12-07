from os import environ

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crea la cuenta inicial de coordinación si todavía no existe."

    def handle(self, *args, **options):
        email = environ.get("DJANGO_SUPERUSER_EMAIL", "").strip().lower()
        password = environ.get("DJANGO_SUPERUSER_PASSWORD")
        if not email or not password:
            return

        users = get_user_model().objects
        if not users.filter(email=email).exists():
            users.create_superuser(email=email, password=password, first_name="Coordinación", last_name="FIS")
            self.stdout.write(self.style.SUCCESS("Cuenta inicial de coordinación creada."))
