from rest_framework import serializers

from .models import Notificacion


class NotificacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notificacion
        fields = ["id", "tipo", "titulo", "cuerpo", "enlace", "leida", "leida_en", "creada_en"]
        read_only_fields = fields