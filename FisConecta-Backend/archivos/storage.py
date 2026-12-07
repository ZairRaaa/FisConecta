from io import BytesIO
from pathlib import PurePosixPath
from uuid import uuid4

from django.core.files import File
from django.core.files.storage import Storage
from django.urls import reverse

from .models import Archivo


class DatabaseStorage(Storage):
    def _open(self, name, mode="rb"):
        try:
            archivo = Archivo.objects.get(nombre=name)
        except Archivo.DoesNotExist as error:
            raise FileNotFoundError(name) from error
        return File(BytesIO(archivo.contenido), name=archivo.nombre_original)

    def _save(self, name, content):
        archivo = Archivo.objects.create(
            nombre=f"{uuid4().hex}.pdf",
            nombre_original=PurePosixPath(name).name,
            contenido=content.read(),
        )
        return archivo.nombre

    def exists(self, name):
        return Archivo.objects.filter(nombre=name).exists()

    def delete(self, name):
        Archivo.objects.filter(nombre=name).delete()

    def url(self, name):
        return reverse("private-upload", kwargs={"name": name})
