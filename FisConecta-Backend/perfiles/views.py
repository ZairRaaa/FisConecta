from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from config.excepciones import ConflictoDeEstadoError, ReglaDeNegocioError
from cuentas.permissions import EsAdministrador, EsEstudiante

from . import github
from .models import PerfilEstudiante
from .serializers import PerfilEstudianteSerializer, SubirCVSerializer


class MiPerfilMixin:
    """Devuelve el perfil del estudiante que hace la petición (lo crea si falta)."""

    permission_classes = [EsEstudiante]

    def get_perfil(self):
        perfil, _ = PerfilEstudiante.objects.get_or_create(usuario=self.request.user)
        return perfil


class MiPerfilView(MiPerfilMixin, generics.RetrieveUpdateAPIView):
    """GET y PATCH /api/v1/estudiantes/me/perfil/"""

    serializer_class = PerfilEstudianteSerializer
    http_method_names = ["get", "patch"]

    def get_object(self):
        return self.get_perfil()


class CompletitudView(MiPerfilMixin, APIView):
    """GET /api/v1/estudiantes/me/perfil/completitud/"""

    def get(self, request):
        return Response(self.get_perfil().completitud())


class CVView(MiPerfilMixin, APIView):
    """POST (subir) y DELETE (quitar) /api/v1/estudiantes/me/cv/"""

    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = SubirCVSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        perfil = self.get_perfil()
        if perfil.cv:
            perfil.cv.delete(save=False)  # borra el archivo anterior del disco
        perfil.cv = serializer.validated_data["cv"]
        perfil.cv_subido_en = timezone.now()
        perfil.save(update_fields=["cv", "cv_subido_en", "actualizado_en"])
        data = PerfilEstudianteSerializer(perfil, context={"request": request}).data
        return Response({"cv_url": data["cv_url"], "completitud": data["completitud"]},
                        status=status.HTTP_201_CREATED)

    def delete(self, request):
        perfil = self.get_perfil()
        if perfil.cv:
            perfil.cv.delete(save=False)
        perfil.cv = None
        perfil.cv_subido_en = None
        perfil.save(update_fields=["cv", "cv_subido_en", "actualizado_en"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class VerificarGithubView(MiPerfilMixin, APIView):
    """POST /api/v1/estudiantes/me/github/verificar/"""

    def post(self, request):
        perfil = self.get_perfil()
        usuario = github.usuario_de_url(perfil.github_url)
        if not usuario:
            raise ReglaDeNegocioError("Primero guarda una URL de GitHub válida.", codigo="github_sin_url")
        try:
            perfil_publico = github.consultar_usuario(usuario)
        except ConnectionError as error:
            return Response({"codigo": "github_no_disponible", "detalle": str(error)},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        if perfil_publico is None:
            raise ReglaDeNegocioError(f"El usuario '{usuario}' no existe en GitHub.", codigo="github_no_existe")
        datos = {"github_verificado": True, "github_repos_publicos": perfil_publico.repos_publicos}
        actualizados = PerfilEstudiante.objects.filter(pk=perfil.pk, github_url=perfil.github_url).update(
            **datos, actualizado_en=timezone.now(),
        )
        if not actualizados:
            raise ConflictoDeEstadoError("El enlace cambió. Vuelve a verificar el enlace guardado.",
                                         codigo="github_url_cambiada")
        return Response(datos)


class PerfilEstudianteAdminView(generics.RetrieveAPIView):
    """GET /api/v1/estudiantes/<usuario_id>/perfil/ — 'Revisar perfil' del administrador."""

    serializer_class = PerfilEstudianteSerializer
    permission_classes = [EsAdministrador]

    def get_object(self):
        return get_object_or_404(PerfilEstudiante.objects.select_related("usuario"),
                                 usuario_id=self.kwargs["usuario_id"])