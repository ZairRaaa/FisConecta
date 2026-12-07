from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from .models import Usuario
from .permissions import EsAdministrador, EsEstudiante


class SoloEstudiante(APIView):
    permission_classes = [EsEstudiante]

    def get(self, request):
        return Response({"ok": True})


class SoloAdministrador(APIView):
    permission_classes = [EsAdministrador]

    def get(self, request):
        return Response({"ok": True})


class UsuarioModelTests(TestCase):
    def test_create_user_es_estudiante_por_defecto(self):
        u = Usuario.objects.create_user("Valentina@uncp.edu.pe", "Clave-segura-123", first_name="Valentina")
        self.assertEqual(u.email, "valentina@uncp.edu.pe")
        self.assertTrue(u.es_estudiante)
        self.assertFalse(u.is_staff)

    def test_create_superuser_es_administrador(self):
        u = Usuario.objects.create_superuser("carlos@uncp.edu.pe", "Clave-segura-123")
        self.assertTrue(u.es_administrador)
        self.assertTrue(u.is_superuser)


class AuthYPermisosTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.estudiante = Usuario.objects.create_user("valentina@uncp.edu.pe", "Clave-segura-123")
        self.admin = Usuario.objects.create_user(
            "carlos@uncp.edu.pe", "Clave-segura-123", rol=Usuario.Rol.ADMINISTRADOR
        )
        self.factory = APIRequestFactory()

    def _token(self, email):
        r = self.client.post("/api/v1/auth/token/", {"email": email, "password": "Clave-segura-123"})
        self.assertEqual(r.status_code, 200, r.data)
        return r.data["access"]

    def test_login_con_email_y_me(self):
        token = self._token("valentina@uncp.edu.pe")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        r = self.client.get("/api/v1/auth/me/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["rol"], "estudiante")

    def test_inicio_de_sesion_normaliza_correo(self):
        token = self._token("  VALENTINA@UNCP.EDU.PE  ")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        r = self.client.get("/api/v1/auth/me/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["email"], self.estudiante.email)

    def test_inicio_de_sesion_con_credenciales_incorrectas_responde_en_espanol(self):
        r = self.client.post("/api/v1/auth/token/", {
            "email": self.estudiante.email,
            "password": "Clave-incorrecta-123",
        })
        self.assertEqual(r.status_code, 401)
        self.assertIn("El correo o la contraseña son incorrectos", r.data["detail"])

    def test_registro_crea_estudiante_y_exige_dominio(self):
        ok = self.client.post("/api/v1/auth/registro/", {
            "email": "Diego@UNCP.EDU.PE", "first_name": "Diego", "last_name": "Quispe",
            "password": "Otra-clave-456",
        })
        self.assertEqual(ok.status_code, 201, ok.data)
        self.assertTrue(Usuario.objects.get(email="diego@uncp.edu.pe").es_estudiante)
        duplicado = self.client.post("/api/v1/auth/registro/", {
            "email": "DIEGO@uncp.edu.pe", "first_name": "Diego", "last_name": "Quispe",
            "password": "Otra-clave-456",
        })
        self.assertEqual(duplicado.status_code, 400)
        self.assertIn("Ya existe una cuenta con este correo", duplicado.data["email"][0])
        self.assertEqual(Usuario.objects.filter(email__iexact="diego@uncp.edu.pe").count(), 1)
        mal = self.client.post("/api/v1/auth/registro/", {
            "email": "diego@gmail.com", "first_name": "D", "last_name": "Q", "password": "Otra-clave-456",
        })
        self.assertEqual(mal.status_code, 400)

    def test_rol_no_se_puede_cambiar_desde_me(self):
        self.client.force_authenticate(self.estudiante)
        self.client.patch("/api/v1/auth/me/", {"rol": "administrador"})
        self.estudiante.refresh_from_db()
        self.assertTrue(self.estudiante.es_estudiante)

    def test_permisos_por_rol(self):
        casos = [
            (SoloEstudiante, self.estudiante, 200), (SoloEstudiante, self.admin, 403),
            (SoloAdministrador, self.admin, 200), (SoloAdministrador, self.estudiante, 403),
        ]
        for vista, user, esperado in casos:
            req = self.factory.get("/")
            force_authenticate(req, user=user)
            resp = vista.as_view()(req)
            self.assertEqual(resp.status_code, esperado, f"{vista.__name__} con {user.rol}")
