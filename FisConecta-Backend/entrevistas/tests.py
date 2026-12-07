from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from cuentas.models import Usuario
from notificaciones.models import Notificacion
from notificaciones.tests import preparar_escenario
from postulaciones.models import Postulacion

from .models import Entrevista


class EntrevistaTests(TestCase):
    def setUp(self):
        preparar_escenario(self)
        self.cliente.force_authenticate(self.valentina)
        self.pid = self.cliente.post(f"/api/v1/ofertas/{self.oferta.id}/postular/").data["id"]
        self.manana = timezone.now() + timedelta(days=1)

    def programar(self, inicio=None):
        self.cliente.force_authenticate(self.admin)
        return self.cliente.post(f"/api/v1/postulaciones/{self.pid}/entrevistas/", {
            "inicio": (inicio or self.manana).isoformat(), "duracion_min": 45, "modalidad": "virtual",
            "enlace_o_lugar": "https://meet.example.com/abc", "entrevistador": "Lucía Paredes",
        }, format="json")

    def test_programar_mueve_la_postulacion_y_avisa_una_sola_vez(self):
        r = self.programar()
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Postulacion.objects.get(pk=self.pid).estado, "entrevista")
        avisos = Notificacion.objects.filter(usuario=self.valentina)
        self.assertEqual(avisos.count(), 1)
        self.assertEqual(avisos.first().titulo, "Te invitaron a una entrevista")

    def test_no_se_programan_dos_pendientes_ni_en_el_pasado(self):
        self.assertEqual(self.programar(timezone.now() - timedelta(hours=1)).status_code, 400)
        self.programar()
        r = self.programar()
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data["codigo"], "entrevista_pendiente")

    def test_estudiante_confirma_y_otro_no_puede(self):
        eid = self.programar().data["id"]
        intruso = Usuario.objects.create_user("diego@fis.edu.pe", "x")
        self.cliente.force_authenticate(intruso)
        self.assertEqual(self.cliente.post(f"/api/v1/entrevistas/{eid}/confirmar/").status_code, 404)
        self.cliente.force_authenticate(self.valentina)
        r = self.cliente.post(f"/api/v1/entrevistas/{eid}/confirmar/")
        self.assertEqual(r.data["estado"], "confirmada")
        self.assertNotIn("comentarios", r.data)  # la evaluación interna no se muestra al estudiante
        self.assertEqual(self.cliente.post(f"/api/v1/entrevistas/{eid}/confirmar/").status_code, 409)

    def test_reprogramacion_pedida_por_el_estudiante(self):
        eid = self.programar().data["id"]
        self.cliente.force_authenticate(self.valentina)
        r = self.cliente.post(f"/api/v1/entrevistas/{eid}/solicitar-reprogramacion/",
                              {"motivo": "Tengo examen final"}, format="json")
        self.assertEqual(r.data["estado"], "reprogramacion_solicitada")
        self.cliente.force_authenticate(self.admin)
        nueva = (self.manana + timedelta(days=2)).isoformat()
        r = self.cliente.post(f"/api/v1/entrevistas/{eid}/reprogramar/", {"inicio": nueva}, format="json")
        self.assertEqual(r.data["estado"], "programada")

    def test_resultado_solo_despues_de_la_entrevista_y_selecciona(self):
        eid = self.programar().data["id"]
        datos = {"resultado": "aprobado", "puntaje": 90, "comentarios": "Muy buena", "avanzar": True}
        r = self.cliente.post(f"/api/v1/entrevistas/{eid}/resultado/", datos, format="json")
        self.assertEqual(r.status_code, 422)
        Entrevista.objects.filter(pk=eid).update(inicio=timezone.now() - timedelta(minutes=50))
        r = self.cliente.post(f"/api/v1/entrevistas/{eid}/resultado/", datos, format="json")
        self.assertEqual(r.data["estado"], "realizada")
        self.assertEqual(Postulacion.objects.get(pk=self.pid).estado, "seleccionado")

    def test_detalle_de_postulacion_incluye_la_entrevista_y_proximas(self):
        self.programar()
        self.cliente.force_authenticate(self.valentina)
        detalle = self.cliente.get(f"/api/v1/postulaciones/{self.pid}/").data
        self.assertEqual(len(detalle["entrevistas"]), 1)
        self.assertEqual(self.cliente.get("/api/v1/entrevistas/", {"proximas": "true"}).data["count"], 1)

    def test_calendario_ics(self):
        eid = self.programar().data["id"]
        self.cliente.force_authenticate(self.valentina)
        r = self.cliente.get(f"/api/v1/entrevistas/{eid}/calendario/")
        self.assertEqual(r["Content-Type"], "text/calendar; charset=utf-8")
        self.assertIn(b"BEGIN:VEVENT", r.content)

    def test_recordatorios_se_envian_una_sola_vez(self):
        self.programar(timezone.now() + timedelta(minutes=40))
        call_command("enviar_recordatorios_entrevistas", stdout=StringIO())
        call_command("enviar_recordatorios_entrevistas", stdout=StringIO())
        recordatorios = Notificacion.objects.filter(usuario=self.valentina, tipo="recordatorio")
        self.assertEqual(recordatorios.count(), 1)
        self.assertEqual(recordatorios.first().titulo, "Tu entrevista empieza en 1 hora")