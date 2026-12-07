from django.contrib import admin

from .models import PerfilEstudiante


@admin.register(PerfilEstudiante)
class PerfilEstudianteAdmin(admin.ModelAdmin):
    list_display = ["usuario", "codigo_estudiante", "ciclo", "github_verificado", "estado_busqueda"]
    list_filter = ["ciclo", "github_verificado", "estado_busqueda"]
    search_fields = ["usuario__email", "usuario__first_name", "usuario__last_name", "codigo_estudiante"]
    filter_horizontal = ["areas_interes", "tecnologias"]