from django.urls import path

from .views import CompletitudView, CVView, MiPerfilView, PerfilEstudianteAdminView, VerificarGithubView

urlpatterns = [
    path("me/perfil/", MiPerfilView.as_view(), name="mi-perfil"),
    path("me/perfil/completitud/", CompletitudView.as_view(), name="mi-completitud"),
    path("me/cv/", CVView.as_view(), name="mi-cv"),
    path("me/github/verificar/", VerificarGithubView.as_view(), name="verificar-github"),
    path("<int:usuario_id>/perfil/", PerfilEstudianteAdminView.as_view(), name="perfil-estudiante"),
]