from django.contrib import admin

from .models import RegistroEgresado


@admin.register(RegistroEgresado)
class RegistroEgresadoAdmin(admin.ModelAdmin):
    list_display = ["codigo", "periodo_egreso", "especialidad", "empleado", "sector", "sueldo_inicial", "es_demo"]
    list_filter = ["periodo_egreso", "especialidad", "empleado", "es_demo"]
    search_fields = ["codigo"]