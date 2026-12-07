from django.test import TestCase

# Create your tests here.
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from catalogos.models import AreaInteres
from cuentas.models import Usuario
from empresas.models import Empresa

from .models import Oferta

URL = "/api/v1/ofertas/"


class OfertaTests(TestCase):
    def setUp(self):
        self.estudiante = Usuario.objects.create_user("valentina@fis.edu.pe", "Clave-segura-123")
        self.admin = Usuario.objects.create_user("carlos@fis.edu.pe", "Clave-segura-123",
                                                 rol=Usuario.Rol.ADMINISTRADOR)
        self.empresa = Empresa.objects.create(razon_social="Andina Soft S.A.C.",
                                              nombre_comercial="Andina Soft", ruc="20123456789")
        self.area = AreaInteres.objects.create(nombre="Desarrollo de software")
        self.hoy = timezone.localdate()
        self.cliente = APIClient()

    def datos(self, **cambios):
        base = {
            "empresa": self.empresa.id, "area": self.area.id,
            "titulo": "Practicante de desarrollo backend", "modalidad": "hibrido",
            "ubicacion": "Lima · Miraflores", "horas_semanales": 30, "subvencion": "1400.00",
            "descripcion": "Construir APIs.", "funciones": "Desarrollar APIs REST\nEscribir pruebas",
            "requisitos": "Java\nSQL", "fecha_limite": str(self.hoy + timedelta(days=14)),
        }
        base.update(cambios)
        return base

    def crear_como_admin(self, **cambios):
        self.cliente.force_authenticate(self.admin)
        r = self.cliente.post(URL, self.datos(**cambios), format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def test_flujo_crear_publicar_y_ver_como_estudiante(self):
        oferta_id = self.crear_como_admin()
        self.assertEqual(Oferta.objects.get(pk=oferta_id).estado, "borrador")

        # El estudiante todavía no la ve
        self.cliente.force_authenticate(self.estudiante)
        self.assertEqual(self.cliente.get(URL).data["count"], 0)

        # El administrador la publica
        self.cliente.force_authenticate(self.admin)
        r = self.cliente.post(f"{URL}{oferta_id}/publicar/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["estado"], "activa")

        # Ahora el estudiante sí la ve, con sus datos de tarjeta
        self.cliente.force_authenticate(self.estudiante)
        lista = self.cliente.get(URL).data
        self.assertEqual(lista["count"], 1)
        self.assertEqual(lista["results"][0]["empresa"], "Andina Soft")
        detalle = self.cliente.get(f"{URL}{oferta_id}/").data
        self.assertEqual(detalle["funciones_lista"], ["Desarrollar APIs REST", "Escribir pruebas"])

    def test_estudiante_no_puede_crear_ni_publicar(self):
        self.cliente.force_authenticate(self.estudiante)
        self.assertEqual(self.cliente.post(URL, self.datos(), format="json").status_code, 403)

    def test_no_publica_con_fecha_vencida_ni_mas_de_30_horas(self):
        oferta_id = self.crear_como_admin(fecha_limite=str(self.hoy - timedelta(days=1)), horas_semanales=40)
        r = self.cliente.post(f"{URL}{oferta_id}/publicar/")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.data["codigo"], "oferta_incompleta")
        self.assertEqual(len(r.data["detalle"]), 2)

    def test_no_se_borra_una_oferta_activa(self):
        oferta_id = self.crear_como_admin()
        self.cliente.post(f"{URL}{oferta_id}/publicar/")
        self.assertEqual(self.cliente.delete(f"{URL}{oferta_id}/").status_code, 409)

    def test_activa_solo_permite_editar_algunos_campos(self):
        oferta_id = self.crear_como_admin()
        self.cliente.post(f"{URL}{oferta_id}/publicar/")
        mal = self.cliente.patch(f"{URL}{oferta_id}/", {"titulo": "Otro"}, format="json")
        self.assertEqual(mal.status_code, 400)
        ok = self.cliente.patch(f"{URL}{oferta_id}/", {"descripcion": "Nueva"}, format="json")
        self.assertEqual(ok.status_code, 200)

    def test_filtros_y_busqueda(self):
        a = self.crear_como_admin(modalidad="remoto")
        b = self.crear_como_admin(titulo="Analista de datos", modalidad="presencial")
        for i in (a, b):
            self.cliente.post(f"{URL}{i}/publicar/")
        self.cliente.force_authenticate(self.estudiante)
        self.assertEqual(self.cliente.get(URL, {"modalidad": "remoto"}).data["count"], 1)
        self.assertEqual(self.cliente.get(URL, {"search": "datos"}).data["count"], 1)
        self.assertEqual(self.cliente.get(URL, {"area": "desarrollo-de-software"}).data["count"], 2)

    def test_comando_cierra_ofertas_vencidas(self):
        oferta_id = self.crear_como_admin()
        self.cliente.post(f"{URL}{oferta_id}/publicar/")
        Oferta.objects.filter(pk=oferta_id).update(fecha_limite=self.hoy - timedelta(days=1))
        call_command("cerrar_ofertas_vencidas", stdout=StringIO())
        self.assertEqual(Oferta.objects.get(pk=oferta_id).estado, "cerrada")
