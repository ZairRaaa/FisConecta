from django.contrib import admin

from .models import Convenio, DocumentoConvenio, HistorialConvenio, Propuesta


@admin.register(Propuesta)
class PropuestaAdmin(admin.ModelAdmin):
    list_display = ["postulacion", "fecha_inicio", "subvencion", "responder_antes_de", "estado"]
    list_filter = ["estado"]


class DocumentoInline(admin.TabularInline):
    model = DocumentoConvenio
    extra = 0
    fields = ["tipo", "archivo", "estado", "comentario"]


class HistorialInline(admin.TabularInline):
    model = HistorialConvenio
    extra = 0
    can_delete = False
    readonly_fields = ["estado_anterior", "estado_nuevo", "autor", "comentario", "creado_en"]


@admin.register(Convenio)
class ConvenioAdmin(admin.ModelAdmin):
    list_display = ["postulacion", "estado", "fecha_inicio", "fecha_fin", "horas_semanales", "subvencion"]
    list_filter = ["estado"]
    search_fields = ["postulacion__estudiante__email", "postulacion__oferta__empresa__nombre_comercial"]
    inlines = [DocumentoInline, HistorialInline]