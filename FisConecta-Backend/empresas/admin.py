from django.contrib import admin

from .models import Empresa

# Register your models here

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ["nombre_comercial", "ruc", "sector", "activo"]
    list_filter = ["activo", "sector"]
    search_fields = ["nombre_comercial", "razon_social", "ruc"]
