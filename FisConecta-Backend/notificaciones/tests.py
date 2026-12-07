from datetime import timedelta

from django.core import mail
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from catalogos.models import AreaInteres, Tecnologia
from cuentas.models import Usuario
from empresas.models import Empresa
from ofertas.models import Oferta

from .models import Notificacion
from .services import notificar

URL = "/api/v1/notificaciones/"


def preparar_escenario(test):
    """Crea un admin, una estudiante con perfil completo y una oferta activa."""
    test.cliente = APIClient()
    test.admin = Usuario.objects.create_user("carlos@fis.edu.pe", "x", rol=Usuario.Rol.ADMINISTRADOR)
    test.valentina = Usuario.objects.create_user("valentina@fis.edu.pe", "x", first_name="Valentina",
                                                 last_name="Rojas")
    perfil = test.valentina.perfil
    perfil.codigo_estudiante, perfil.ciclo, perfil.promedio = "2021", 9, 15
    perfil.github_url = "https://github.com/valentina"
    perfil.save()
    perfil.tecnologias.set([Tecnologia.objects.create(nombre=n, categoria="lenguaje") for n in ["Java", "SQL", "Git"]])
    empresa = Empresa.objects.create(razon_social="Andina Soft S.A.C.", nombre_comercial="Andina Soft",
                                     ruc="20123456789")
    test.oferta = Oferta.objects.create(
        empresa=empresa, area=AreaInteres.objects.create(nombre="Desarrollo de software"),
        titulo="Practicante de desarrollo backend", modalidad="hibrido", ubicacion="Lima",
        descripcion="APIs", funciones="APIs", requisitos="Java",
        fecha_limite=timezone.localdate() + timedelta(days=14), estado="activa",
    )


class NotificacionTests(TestCase):
    def setUp(self):
        preparar_escenario(self)

    def postular_y_seleccionar(self):
        self.cliente.force_authenticate(self.valentina)
        pid = self.cliente.post(f"/api/v1/ofertas/{self.oferta.id}/postular/").data["id"]
        self.cliente.force_authenticate(self.admin)
        with self.captureOnCommitCallbacks(execute=True):
            self.cliente.post(f"/api/v1/postulaciones/{pid}/cambiar-estado/", {"estado": "seleccionado"})
        return pid

    def test_postular_avisa_a_los_administradores(self):
        self.cliente.force_authenticate(self.valentina)
        self.cliente.post(f"/api/v1/ofertas/{self.oferta.id}/postular/")
        aviso = Notificacion.objects.get(usuario=self.admin)
        self.assertEqual(aviso.tipo, "nueva_postulacion")
        self.assertIn("Valentina Rojas", aviso.cuerpo)

    def test_seleccionar_avisa_a_la_estudiante_y_le_envia_correo(self):
        pid = self.postular_y_seleccionar()
        aviso = Notificacion.objects.get(usuario=self.valentina)
        self.assertEqual(aviso.titulo, "¡Buenas noticias! Fuiste seleccionado")
        self.assertEqual(aviso.enlace, f"/postulaciones/{pid}")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["valentina@fis.edu.pe"])

    def test_conteo_leer_y_leer_todas(self):
        notificar(self.valentina, "Uno", correo=False)
        notificar(self.valentina, "Dos", correo=False)
        self.cliente.force_authenticate(self.valentina)
        self.assertEqual(self.cliente.get(f"{URL}no-leidas/").data["cantidad"], 2)
        primera = self.cliente.get(URL).data["results"][0]["id"]
        self.assertTrue(self.cliente.post(f"{URL}{primera}/leer/").data["leida"])
        self.assertEqual(self.cliente.post(f"{URL}leer-todas/").data["marcadas"], 1)
        self.assertEqual(self.cliente.get(f"{URL}no-leidas/").data["cantidad"], 0)

    def test_cada_uno_ve_solo_las_suyas(self):
        aviso = notificar(self.admin, "Solo para el admin", correo=False)
        self.cliente.force_authenticate(self.valentina)
        self.assertEqual(self.cliente.get(URL).data["count"], 0)
        self.assertEqual(self.cliente.post(f"{URL}{aviso.id}/leer/").status_code, 404)