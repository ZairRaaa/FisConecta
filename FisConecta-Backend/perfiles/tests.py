import shutil
import tempfile
from unittest.mock import patch
from urllib.error import HTTPError

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from catalogos.models import AreaInteres, Tecnologia
from cuentas.models import Usuario

from .github import PerfilPublico
from .models import PerfilEstudiante

MEDIA_TEMPORAL = tempfile.mkdtemp()
URL = "/api/v1/estudiantes/me/perfil/"


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class PerfilTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.estudiante = Usuario.objects.create_user("valentina@fis.edu.pe", "Clave-segura-123",
                                                      first_name="Valentina", last_name="Rojas")
        self.areas = [AreaInteres.objects.create(nombre=n) for n in ["Backend", "Datos", "Cloud", "Frontend"]]
        self.tecs = [Tecnologia.objects.create(nombre=n, categoria="lenguaje") for n in ["Java", "Python", "SQL"]]
        self.cliente = APIClient()
        self.cliente.force_authenticate(self.estudiante)

    def completar_perfil(self):
        return self.cliente.patch(URL, {
            "codigo_estudiante": "2021100457", "ciclo": 9, "promedio": "15.60",
            "areas_interes_ids": [a.id for a in self.areas[:3]],
            "tecnologias_ids": [t.id for t in self.tecs],
            "github_url": "https://github.com/valerojas-dev",
            "disponible_desde": "2027-01-04", "horas_semanales": 30, "modalidades": ["hibrido", "remoto"],
        }, format="json")

    def test_el_perfil_se_crea_solo_al_crear_el_estudiante(self):
        self.assertTrue(PerfilEstudiante.objects.filter(usuario=self.estudiante).exists())

    def test_completitud_llega_a_80_sin_cv(self):
        self.assertEqual(self.cliente.get(URL).data["completitud"]["porcentaje"], 0)
        r = self.completar_perfil()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["completitud"]["porcentaje"], 80)
        self.assertEqual(r.data["completitud"]["pendientes"], ["CV en PDF"])

    def test_maximo_tres_areas_y_30_horas(self):
        r = self.cliente.patch(URL, {"areas_interes_ids": [a.id for a in self.areas],
                                     "horas_semanales": 40}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("areas_interes_ids", r.data)
        self.assertIn("horas_semanales", r.data)

    def test_subir_cv_pdf_completa_al_100(self):
        self.completar_perfil()
        pdf = SimpleUploadedFile("cv.pdf", b"%PDF-1.4 contenido de prueba", content_type="application/pdf")
        r = self.cliente.post("/api/v1/estudiantes/me/cv/", {"cv": pdf}, format="multipart")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["completitud"]["porcentaje"], 100)

    def test_rechaza_un_archivo_que_no_es_pdf(self):
        falso = SimpleUploadedFile("cv.pdf", b"esto no es un pdf", content_type="application/pdf")
        r = self.cliente.post("/api/v1/estudiantes/me/cv/", {"cv": falso}, format="multipart")
        self.assertEqual(r.status_code, 400)

    @patch("perfiles.github.consultar_usuario", return_value=PerfilPublico(12))
    def test_verificar_github(self, _mock):
        self.completar_perfil()
        r = self.cliente.post("/api/v1/estudiantes/me/github/verificar/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["github_repos_publicos"], 12)

    @override_settings(CACHES={"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "test-limite-github",
    }})
    @patch("perfiles.github._leer")
    def test_verificar_github_consulta_la_pagina_publica_si_la_api_limita(self, leer):
        self.completar_perfil()
        leer.side_effect = [
            HTTPError("https://api.github.com", 429, "Too Many Requests", {"Retry-After": "60"}, None),
            b'<meta property="og:type" content="profile"><meta property="profile:username" content="Valerojas-dev">',
        ]
        url = "/api/v1/estudiantes/me/github/verificar/"
        r = self.cliente.post(url)
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data, {"github_verificado": True, "github_repos_publicos": None})
        self.assertEqual(self.cliente.post(url).data, r.data)
        self.assertEqual(leer.call_count, 2)

    @override_settings(CACHES={"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "test-error-github",
    }})
    @patch("perfiles.github._leer")
    def test_verificar_github_no_confirma_una_pagina_que_no_es_el_perfil(self, leer):
        self.completar_perfil()
        leer.side_effect = [
            TimeoutError(),
            b'<meta property="og:type" content="profile"><meta property="profile:username" content="otro-usuario">',
        ]
        r = self.cliente.post("/api/v1/estudiantes/me/github/verificar/")
        self.assertEqual(r.status_code, 503)
        self.assertFalse(self.cliente.get(URL).data["github_verificado"])

    def test_admin_no_tiene_mi_perfil_pero_ve_el_de_un_estudiante(self):
        admin = Usuario.objects.create_user("carlos@fis.edu.pe", "x", rol=Usuario.Rol.ADMINISTRADOR)
        self.cliente.force_authenticate(admin)
        self.assertEqual(self.cliente.get(URL).status_code, 403)
        r = self.cliente.get(f"/api/v1/estudiantes/{self.estudiante.id}/perfil/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["nombre_completo"], "Valentina Rojas")
