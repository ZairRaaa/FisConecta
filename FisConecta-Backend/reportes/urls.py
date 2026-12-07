from django.urls import path

from .views import AgrupadoView, ImportarEgresadosView, IndicadoresEmpleabilidadView, IndicadoresPanelView

urlpatterns = [
    path("panel/indicadores/", IndicadoresPanelView.as_view(), name="panel-indicadores"),
    path("empleabilidad/indicadores/", IndicadoresEmpleabilidadView.as_view(), name="empleabilidad-indicadores"),
    path("empleabilidad/por-especialidad/", AgrupadoView.as_view(campo="especialidad"),
         name="empleabilidad-por-especialidad"),
    path("empleabilidad/por-periodo/", AgrupadoView.as_view(campo="periodo_egreso"),
         name="empleabilidad-por-periodo"),
    path("empleabilidad/importar/", ImportarEgresadosView.as_view(), name="empleabilidad-importar"),
]