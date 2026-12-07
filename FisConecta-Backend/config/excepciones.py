from rest_framework import status
from rest_framework.exceptions import APIException

class ReglaDeNegocioError(APIException):
    # Publicar una oferta laboral con la fecha límite vencida

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_code = "regla_de_negocio"

    def __init__(self, detalle, codigo="regla_de_negocio"):
        super().__init__(detail={"codigo": codigo, "detalle": detalle})


class ConflictoDeEstadoError(APIException):
    # Publicar una oferta que ya esta cerrada
    
    status_code = status.HTTP_409_CONFLICT
    default_code = "conflicto_de_estado"

    def __init__(self, detalle, codigo="conflicto_de_estado"):
        super().__init__(detail={"codigo": codigo, "detalle": detalle})