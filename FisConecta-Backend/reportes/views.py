from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from config.excepciones import ReglaDeNegocioError
from cuentas.permissions import EsAdministrador

from . import services
from .serializers import ImportarEgresadosSerializer

AVISO_DEMO = "Datos de demostración: no corresponden a egresados reales de la FIS."


def con_aviso(datos, es_demo):
    """Agrega 'es_demo' y el texto del aviso para que el frontend muestre la etiqueta."""
    return {"es_demo": es_demo, "aviso": AVISO_DEMO if es_demo else "", **datos}


class IndicadoresPanelView(APIView):
    """GET /api/v1/panel/indicadores/ — tarjetas del panel del administrador."""

    permission_classes = [EsAdministrador]

    def get(self, request):
        return Response(services.indicadores_panel())


class EmpleabilidadBaseView(APIView):
    permission_classes = [EsAdministrador]

    def egresados(self):
        return services.filtrar_egresados(self.request.query_params.get("periodo"),
                                          self.request.query_params.get("especialidad"))


class IndicadoresEmpleabilidadView(EmpleabilidadBaseView):
    """GET /api/v1/empleabilidad/indicadores/?periodo=2024-II&especialidad=..."""

    def get(self, request):
        datos = services.indicadores_empleabilidad(self.egresados())
        return Response(con_aviso(datos, datos.pop("es_demo")))


class AgrupadoView(EmpleabilidadBaseView):
    campo = None  # "especialidad" o "periodo_egreso" (se define en urls.py)

    def get(self, request):
        qs = self.egresados()
        grupos = services.agrupar(qs, self.campo)
        return Response(con_aviso({"resultados": grupos}, qs.filter(es_demo=True).exists()))


class ImportarEgresadosView(EmpleabilidadBaseView):
    """POST /api/v1/empleabilidad/importar/ (multipart: archivo + es_demo)."""

    def post(self, request):
        datos = ImportarEgresadosSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        try:
            resultado = services.importar_csv(datos.validated_data["archivo"], datos.validated_data["es_demo"])
        except UnicodeDecodeError:
            raise ReglaDeNegocioError("Guarda el archivo como CSV UTF-8.", codigo="csv_invalido")
        if not resultado["ok"]:
            # Se responde directo (sin la excepción) para que "fila" llegue como número y no como texto
            return Response({"codigo": "csv_con_errores", "detalle": resultado["errores"]},
                            status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response(resultado, status=status.HTTP_201_CREATED)