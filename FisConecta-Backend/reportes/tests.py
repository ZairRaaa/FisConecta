from datetime import timedelta
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from notificaciones.tests import preparar_escenario
from ofertas.models import Oferta

from .models import RegistroEgresado

CABECERA = "codigo,periodo_egreso,especialidad,empleado,trabaja_en_su_area,sector,meses_hasta_empleo,sueldo_inicial\n"


def csv(filas, nombre="egresados.csv"):
    return SimpleUploadedFile(nombre, (CABECERA + filas).encode("utf-8"), content_type="text/csv")


class PanelTests(TestCase):
    def setUp(self):
        preparar_escenario(self)

    def test_indicadores_del_panel(self):
        # Una oferta que vence en 3 días y una postulación nueva
        Oferta.objects.filter(pk=self.oferta.pk).update(fecha_limite=timezone.localdate() + timedelta(days=3))
        self.cliente.force_authenticate(self.valentina)
        self.cliente.post(f"/api/v1/ofertas/{self.oferta.id}/postular/")

        self.cliente.force_authenticate(self.admin)
        r = self.cliente.get("/api/v1/panel/indicadores/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["ofertas_activas"], 1)
        self.assertEqual(r.data["ofertas_por_vencer"], 1)
        self.assertEqual(r.data["candidatos"], 1)
        self.assertEqual(r.data["postulaciones_nuevas_7_dias"], 1)
        self.assertEqual(r.data["postulaciones_sin_revisar"], 1)
        self.assertEqual(r.data["convenios_por_validar"], 0)
        self.assertEqual(r.data["detalle_ofertas_por_vencer"][0]["dias_restantes"], 3)
        enviadas = next(e for e in r.data["postulaciones_por_estado"] if e["estado"] == "enviada")
        self.assertEqual(enviadas["total"], 1)

    def test_solo_el_administrador_ve_reportes(self):
        self.cliente.force_authenticate(self.valentina)
        self.assertEqual(self.cliente.get("/api/v1/panel/indicadores/").status_code, 403)
        self.assertEqual(self.cliente.get("/api/v1/empleabilidad/indicadores/").status_code, 403)


class EmpleabilidadTests(TestCase):
    def setUp(self):
        preparar_escenario(self)
        self.cliente.force_authenticate(self.admin)

    def importar(self, filas, es_demo=False):
        return self.cliente.post("/api/v1/empleabilidad/importar/",
                                 {"archivo": csv(filas), "es_demo": es_demo}, format="multipart")

    def test_importar_y_calcular_indicadores(self):
        r = self.importar(
            "E001,2024-I,Desarrollo de software,si,si,ti,2,3000\n"
            "E002,2024-I,Desarrollo de software,si,no,finanzas,4,2000\n"
            "E003,2024-II,Ciencia de datos,no,no,,,\n"
            "E004,2024-II,Ciencia de datos,si,si,ti,3,2500\n"
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["creados"], 4)

        r = self.cliente.get("/api/v1/empleabilidad/indicadores/")
        self.assertEqual(r.data["egresados"], 4)
        self.assertEqual(r.data["tasa_empleabilidad"], 75.0)
        self.assertEqual(r.data["trabajan_en_su_area"], 66.7)
        self.assertEqual(r.data["meses_promedio_primer_empleo"], 3.0)
        self.assertEqual(r.data["sueldo_promedio_inicial"], "2500.00")
        self.assertFalse(r.data["es_demo"])

        por_especialidad = self.cliente.get("/api/v1/empleabilidad/por-especialidad/").data["resultados"]
        self.assertEqual([g["especialidad"] for g in por_especialidad], ["Ciencia de datos", "Desarrollo de software"])
        self.assertEqual(por_especialidad[0]["tasa_empleabilidad"], 50.0)

        por_periodo = self.cliente.get("/api/v1/empleabilidad/por-periodo/?especialidad=Ciencia de datos").data
        self.assertEqual([g["periodo_egreso"] for g in por_periodo["resultados"]], ["2024-II"])

    def test_csv_con_errores_no_guarda_nada(self):
        r = self.importar(
            "E001,2024-I,Desarrollo de software,si,si,ti,2,3000\n"
            "E002,2024-3,Desarrollo de software,tal vez,no,,,\n"
            "E001,2024-I,Ciencia de datos,no,no,,,\n"
        )
        self.assertEqual(r.status_code, 422)
        self.assertEqual([e["fila"] for e in r.data["detalle"]], [3, 4])
        self.assertFalse(RegistroEgresado.objects.exists())

    def test_reimportar_actualiza_por_codigo(self):
        self.importar("E001,2024-I,Desarrollo de software,no,no,,,\n")
        r = self.importar("E001,2024-I,Desarrollo de software,si,si,ti,5,2800\n")
        self.assertEqual((r.data["creados"], r.data["actualizados"]), (0, 1))
        self.assertTrue(RegistroEgresado.objects.get(codigo="E001").empleado)

    def test_datos_demo_llevan_aviso(self):
        call_command("cargar_empleabilidad_demo", cantidad=50, stdout=StringIO())
        r = self.cliente.get("/api/v1/empleabilidad/indicadores/")
        self.assertEqual(r.data["egresados"], 50)
        self.assertTrue(r.data["es_demo"])
        self.assertIn("demostración", r.data["aviso"])
        r = self.cliente.get("/api/v1/empleabilidad/por-periodo/")
        self.assertTrue(r.data["es_demo"])
