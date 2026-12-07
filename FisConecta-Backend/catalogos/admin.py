from django.contrib import admin

from .models import AreaInteres, Tecnologia


@admin.register(AreaInteres)
class AreaInteresAdmin(admin.ModelAdmin):
    list_display = ["nombre", "slug", "activo"]
    list_filter = ["activo"]
    search_fields = ["nombre"]


@admin.register(Tecnologia)
class TecnologiaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "categoria", "activo"]
    list_filter = ["categoria", "activo"]
    search_fields = ["nombre"]