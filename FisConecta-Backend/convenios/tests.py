
# Create your tests here.
import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone

from cuentas.models import Usuario
from notificaciones.models import Notificacion
from notificaciones.tests import preparar_escenario
from postulaciones.models import Postulacion

from .models import Convenio, DocumentoConvenio
from .validadores import subvencion_minima

MEDIA_TEMPORAL = tempfile.mkdtemp()


def pdf(nombre="doc.pdf"):
    return SimpleUploadedFile(nombre, b"%PDF-1.4 prueba", content_type="application/pdf")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class ConvenioTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        preparar_escenario(self)
        self.hoy = timezone.localdate()
        # Valentina postula y el administrador la selecciona
        self.cliente.force_authenticate(self.valentina)
        self.pid = self.cliente.post(f"/api/v1/ofertas/{self.oferta.id}/postular/").data["id"]
        self.como_admin()
        self.cliente.post(f"/api/v1/postulaciones/{self.pid}/cambiar-estado/", {"estado": "seleccionado"})

    def como_admin(self):
        self.cliente.force_authenticate(self.admin)

    def como_valentina(self):
        self.cliente.force_authenticate(self.valentina)

    def enviar_propuesta(self, **cambios):
        self.como_admin()
        datos = {"fecha_inicio": str(self.hoy + timedelta(days=30)), "duracion_meses": 6, "horas_semanales": 30,
                 "horario": "Lunes a viernes, 8:00 a 14:00", "subvencion": "1400.00",
                 "responder_antes_de": str(self.hoy + timedelta(days=7))}
        datos.update(cambios)
        return self.cliente.post(f"/api/v1/postulaciones/{self.pid}/propuesta/", datos, format="json")

    def aceptar(self):
        self.enviar_propuesta()
        self.como_valentina()
        r = self.cliente.post(f"/api/v1/postulaciones/{self.pid}/propuesta/aceptar/")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def completar_y_enviar(self, cid):
        """El administrador pone el tutor de la empresa; Valentina completa su parte y sube los 5 PDF."""
        self.como_admin()
        self.cliente.patch(f"/api/v1/convenios/{cid}/", {"tutor_empresa_nombre": "Rosa Medina",
                                                         "tutor_empresa_email": "rosa@andinasoft.pe"}, format="json")
        self.como_valentina()
        fin = Convenio.objects.get(pk=cid).fecha_fin
        r = self.cliente.patch(f"/api/v1/convenios/{cid}/", {
            "tutor_academico_nombre": "Mg. Jorge Salas", "tutor_academico_email": "jsalas@fis.edu.pe",
            "poliza_aseguradora": "Rímac", "poliza_numero": "POL-123", "poliza_vigente_hasta": str(fin),
        }, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        for tipo in DocumentoConvenio.Tipo.values:
            r = self.cliente.post(f"/api/v1/convenios/{cid}/documentos/", {"tipo": tipo, "archivo": pdf()},
                                  format="multipart")
            self.assertEqual(r.status_code, 201, r.data)
        return self.cliente.post(f"/api/v1/convenios/{cid}/enviar-a-validacion/")

    def aprobar_documentos(self, cid):
        self.como_admin()
        for doc in Convenio.objects.get(pk=cid).documentos.all():
            self.cliente.post(f"/api/v1/convenios/{cid}/documentos/{doc.id}/revisar/", {"estado": "aprobado"})

    # ---------------- propuesta
    def test_subvencion_minima_es_proporcional(self):
        self.assertEqual(subvencion_minima(30), Decimal("1230.00"))
        self.assertEqual(subvencion_minima(20), Decimal("820.00"))

    def test_propuesta_valida_ley_y_estado(self):
        r = self.enviar_propuesta(horas_semanales=35, subvencion="900.00")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(len(r.data["detalle"]), 2)  # más de 30 h y subvención baja
        self.assertEqual(self.enviar_propuesta().status_code, 201)
        self.assertEqual(self.enviar_propuesta().status_code, 409)  # ya tiene propuesta
        avisos = Notificacion.objects.filter(usuario=self.valentina, tipo="convenio")
        self.assertEqual(avisos.count(), 1)

    def test_solo_postulacion_seleccionada_recibe_propuesta(self):
        Postulacion.objects.filter(pk=self.pid).update(estado="en_revision")
        self.assertEqual(self.enviar_propuesta().status_code, 409)

    def test_aceptar_crea_el_convenio_con_las_condiciones(self):
        cid = self.aceptar()
        convenio = Convenio.objects.get(pk=cid)
        self.assertEqual(convenio.estado, "borrador")
        self.assertEqual(convenio.horas_diarias, 6)
        self.assertGreaterEqual(convenio.horas_totales, 360)
        self.assertEqual(self.cliente.post(f"/api/v1/postulaciones/{self.pid}/propuesta/aceptar/").status_code, 409)

    def test_rechazar_propuesta(self):
        self.enviar_propuesta()
        self.como_valentina()
        r = self.cliente.post(f"/api/v1/postulaciones/{self.pid}/propuesta/rechazar/", {"motivo": "Acepté otra"})
        self.assertEqual(r.data["estado"], "rechazada")
        self.assertFalse(Convenio.objects.exists())

    # ---------------- convenio
    def test_estudiante_solo_edita_su_parte(self):
        cid = self.aceptar()
        r = self.cliente.patch(f"/api/v1/convenios/{cid}/", {"subvencion": "5000.00"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_no_se_envia_sin_los_5_documentos(self):
        cid = self.aceptar()
        self.cliente.post(f"/api/v1/convenios/{cid}/documentos/", {"tipo": "plan_aprendizaje", "archivo": pdf()},
                          format="multipart")
        r = self.cliente.post(f"/api/v1/convenios/{cid}/enviar-a-validacion/")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(len(r.data["detalle"]["faltan"]), 4)

    def test_flujo_completo_hasta_aprobado(self):
        cid = self.aceptar()
        r = self.completar_y_enviar(cid)
        self.assertEqual(r.data["estado"], "en_validacion", r.data)
        # Sin revisar los documentos, el checklist falla y no se puede aprobar
        self.como_admin()
        r = self.cliente.post(f"/api/v1/convenios/{cid}/aprobar/")
        self.assertEqual(r.status_code, 422)
        self.assertEqual([x["regla"] for x in r.data["detalle"]["reglas"]], ["documentos"])
        # Con los documentos aprobados, sí
        self.aprobar_documentos(cid)
        self.assertTrue(self.cliente.get(f"/api/v1/convenios/{cid}/validacion/").data["cumple_todo"])
        r = self.cliente.post(f"/api/v1/convenios/{cid}/aprobar/")
        self.assertEqual(r.data["estado"], "aprobado")
        self.assertTrue(Notificacion.objects.filter(usuario=self.valentina, titulo="¡Tu convenio fue aprobado!").exists())
        historial = self.cliente.get(f"/api/v1/convenios/{cid}/historial/").data
        self.assertEqual([h["estado_nuevo"] for h in historial], ["borrador", "en_validacion", "aprobado"])

    def test_observar_y_volver_a_enviar(self):
        cid = self.aceptar()
        self.completar_y_enviar(cid)
        self.como_admin()
        doc = Convenio.objects.get(pk=cid).documentos.get(tipo="poliza_seguro")
        self.cliente.post(f"/api/v1/convenios/{cid}/documentos/{doc.id}/revisar/",
                          {"estado": "observado", "comentario": "La póliza está vencida"})
        r = self.cliente.post(f"/api/v1/convenios/{cid}/observar/",
                              {"observaciones": ["Sube una póliza vigente"]}, format="json")
        self.assertEqual(r.data["estado"], "observado")
        # Valentina no puede reenviar sin corregir el documento observado
        self.como_valentina()
        r = self.cliente.post(f"/api/v1/convenios/{cid}/enviar-a-validacion/")
        self.assertEqual(r.data["detalle"]["observados_sin_corregir"], ["Póliza de seguro"])
        self.cliente.post(f"/api/v1/convenios/{cid}/documentos/", {"tipo": "poliza_seguro", "archivo": pdf()},
                          format="multipart")
        r = self.cliente.post(f"/api/v1/convenios/{cid}/enviar-a-validacion/")
        self.assertEqual(r.data["estado"], "en_validacion")

    def test_permisos(self):
        cid = self.aceptar()
        self.assertEqual(self.cliente.post(f"/api/v1/convenios/{cid}/aprobar/").status_code, 403)
        intruso = Usuario.objects.create_user("diego@fis.edu.pe", "x")
        self.cliente.force_authenticate(intruso)
        self.assertEqual(self.cliente.get(f"/api/v1/convenios/{cid}/").status_code, 404)
        self.assertEqual(self.cliente.get(f"/api/v1/postulaciones/{self.pid}/propuesta/").status_code, 404)