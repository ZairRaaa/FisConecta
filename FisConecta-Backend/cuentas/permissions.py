from rest_framework.permissions import SAFE_METHODS, BasePermission


class EsEstudiante(BasePermission):
    """Solo usuarios autenticados con rol estudiante."""

    message = "Esta acción es solo para estudiantes."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.es_estudiante)


class EsAdministrador(BasePermission):
    """Solo usuarios autenticados con rol administrador (coordinación FIS)."""

    message = "Esta acción es solo para la coordinación de prácticas."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.es_administrador)


class EsAdministradorOSoloLectura(BasePermission):
    """Cualquier usuario autenticado puede leer; solo el administrador escribe.

    Útil para ofertas y catálogos: el estudiante lista y ve el detalle,
    el administrador crea, edita, publica y cierra.
    """

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.es_administrador


class EsDuenoOAdministrador(BasePermission):
    """Permiso a nivel de objeto: el dueño del recurso o un administrador.

    El objeto debe tener un atributo `estudiante` o `usuario` que apunte al
    Usuario dueño (por ejemplo Postulacion.estudiante o Notificacion.usuario).
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.es_administrador:
            return True
        dueno = getattr(obj, "estudiante", None) or getattr(obj, "usuario", None)
        dueno_id = getattr(dueno, "pk", dueno)
        return dueno_id == user.pk