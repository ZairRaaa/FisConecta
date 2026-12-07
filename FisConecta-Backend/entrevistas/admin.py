from django.contrib import admin

from .models import Entrevista


@admin.register(Entrevista)
class EntrevistaAdmin(admin.ModelAdmin):
    list_display = ["postulacion", "tipo", "inicio", "modalidad", "estado", "resultado"]
    list_filter = ["estado", "tipo", "modalidad", "resultado"]
    date_hierarchy = "inicio"
    search_fields = ["postulacion__estudiante__email", "postulacion__oferta__titulo", "entrevistador"]