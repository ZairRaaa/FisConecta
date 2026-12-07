from io import BytesIO

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework.decorators import api_view

from convenios.models import DocumentoConvenio
from perfiles.models import PerfilEstudiante

from .models import Archivo


@never_cache
@api_view(["GET"])
def download(request, name):
    perfiles = PerfilEstudiante.objects.filter(cv=name)
    documentos = DocumentoConvenio.objects.filter(archivo=name)
    if not request.user.es_administrador:
        perfiles = perfiles.filter(usuario=request.user)
        documentos = documentos.filter(convenio__postulacion__estudiante=request.user)
    if not (perfiles.exists() or documentos.exists()):
        raise Http404

    archivo = get_object_or_404(Archivo, nombre=name)
    return FileResponse(
        BytesIO(archivo.contenido),
        content_type="application/pdf",
        as_attachment=True,
        filename=archivo.nombre_original,
    )
