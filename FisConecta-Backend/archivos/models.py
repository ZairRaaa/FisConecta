from django.db import models


class Archivo(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    nombre_original = models.CharField(max_length=100)
    contenido = models.BinaryField()
