from django.contrib import admin

from .models import Oferta


@admin.register(Oferta)
class OfertaAdmin(admin.ModelAdmin):
    list_display = ["titulo", "empresa", "area", "modalidad", "fecha_limite", "estado"]
    list_filter = ["estado", "modalidad", "tipo", "area"]
    search_fields = ["titulo", "empresa__nombre_comercial"]
    date_hierarchy = "fecha_limite"
    readonly_fields = ["publicada_en", "cerrada_en", "creada_por", "creada_en", "actualizada_en"]