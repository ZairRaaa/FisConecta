from django.contrib import admin

from .models import HistorialEstado, Postulacion


class HistorialEstadoInline(admin.TabularInline):
    model = HistorialEstado
    extra = 0
    readonly_fields = ["estado_anterior", "estado_nuevo", "autor", "comentario", "creado_en"]
    can_delete = False


@admin.register(Postulacion)
class PostulacionAdmin(admin.ModelAdmin):
    list_display = ["estudiante", "oferta", "estado", "vista_por_empresa", "creada_en"]
    list_filter = ["estado", "oferta"]
    search_fields = ["estudiante__email", "estudiante__first_name", "oferta__titulo"]
    readonly_fields = ["snapshot_perfil", "creada_en", "actualizada_en"]
    inlines = [HistorialEstadoInline]