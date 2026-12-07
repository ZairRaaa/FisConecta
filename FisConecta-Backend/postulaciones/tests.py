from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from catalogos.models import AreaInteres, Tecnologia
from cuentas.models import Usuario
from empresas.models import Empresa
from ofertas.models import Oferta

from .models import Postulacion


class PostulacionTests(TestCase):
    def setUp(self):
        self.cliente = APIClient()
        self.admin = Usuario.objects.create_user("carlos@fis.edu.pe", "x", rol=Usuario.Rol.ADMINISTRADOR)
        self.valentina = self.crear_estudiante("valentina@fis.edu.pe", completo=True)
        self.diego = self.crear_estudiante("diego@fis.edu.pe", completo=True)
        empresa = Empresa.objects.create(razon_social="Andina Soft S.A.C.", nombre_comercial="Andina Soft",
                                         ruc="20123456789")
        area = AreaInteres.objects.create(nombre="Desarrollo de software")
        self.oferta = Oferta.objects.create(
            empresa=empresa, area=area, titulo="Practicante de desarrollo backend", modalidad="hibrido",
            ubicacion="Lima", descripcion="APIs", funciones="APIs", requisitos="Java",
            fecha_limite=timezone.localdate() + timedelta(days=14), estado="activa",
        )

    def crear_estudiante(self, email, completo):
        u = Usuario.objects.create_user(email, "x", first_name=email.split("@")[0].title())
        if completo:
            p = u.perfil
            p.codigo_estudiante, p.ciclo, p.promedio = "2021", 9, 15
            p.github_url = "https://github.com/" + email.split("@")[0]
            p.save()
            tecs = [Tecnologia.objects.get_or_create(nombre=n, defaults={"categoria": "lenguaje"})[0]
                    for n in ["Java", "SQL", "Git"]]
            p.tecnologias.set(tecs)
        return u

    def postular(self, usuario):
        self.cliente.force_authenticate(usuario)
        return self.cliente.post(f"/api/v1/ofertas/{self.oferta.id}/postular/")

    def cambiar(self, postulacion_id, estado, comentario=""):
        self.cliente.force_authenticate(self.admin)
        return self.cliente.post(f"/api/v1/postulaciones/{postulacion_id}/cambiar-estado/",
                                 {"estado": estado, "comentario": comentario}, format="json")

    def test_postular_guarda_copia_del_perfil_e_historial(self):
        r = self.postular(self.valentina)
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["estado"], "enviada")
        self.assertEqual(len(r.data["historial"]), 1)
        p = Postulacion.objects.get(pk=r.data["id"])
        self.assertEqual(p.snapshot_perfil["tecnologias"], ["Git", "Java", "SQL"])

    def test_no_se_postula_dos_veces(self):
        self.postular(self.valentina)
        r = self.postular(self.valentina)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data["codigo"], "ya_postulaste")

    def test_perfil_incompleto_no_puede_postular(self):
        incompleto = self.crear_estudiante("renato@fis.edu.pe", completo=False)
        r = self.postular(incompleto)
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.data["codigo"], "perfil_incompleto")
        self.assertIn("GitHub", r.data["detalle"]["faltan"])

    def test_oferta_cerrada_no_recibe_postulaciones(self):
        self.oferta.estado = "cerrada"
        self.oferta.save()
        self.assertEqual(self.postular(self.valentina).status_code, 422)

    def test_cada_estudiante_ve_solo_las_suyas(self):
        self.postular(self.valentina)
        self.postular(self.diego)
        self.cliente.force_authenticate(self.valentina)
        self.assertEqual(self.cliente.get("/api/v1/postulaciones/").data["count"], 1)
        self.cliente.force_authenticate(self.admin)
        self.assertEqual(self.cliente.get("/api/v1/postulaciones/").data["count"], 2)

    def test_admin_avanza_saltando_etapas_y_queda_historial(self):
        pid = self.postular(self.valentina).data["id"]
        r = self.cambiar(pid, "seleccionado")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual([h["estado_nuevo"] for h in r.data["historial"]], ["enviada", "seleccionado"])
        self.assertTrue(r.data["vista_por_empresa"]) # Nuevo cambio
        # Ya seleccionada, la postulación está cerrada
        self.assertEqual(self.cambiar(pid, "en_revision", "error").status_code, 409)

    def test_retroceder_exige_comentario(self):
        pid = self.postular(self.valentina).data["id"]
        self.cambiar(pid, "entrevista")
        self.assertEqual(self.cambiar(pid, "en_revision").status_code, 422)
        self.assertEqual(self.cambiar(pid, "en_revision", "Falta revisar el GitHub").status_code, 200)

    def test_estudiante_no_puede_cambiar_estado_pero_si_retirar(self):
        pid = self.postular(self.valentina).data["id"]
        self.cliente.force_authenticate(self.valentina)
        r = self.cliente.post(f"/api/v1/postulaciones/{pid}/cambiar-estado/", {"estado": "seleccionado"})
        self.assertEqual(r.status_code, 403)
        r = self.cliente.post(f"/api/v1/postulaciones/{pid}/retirar/")
        self.assertEqual(r.data["estado"], "retirada")

    def test_candidatos_y_resumen_de_la_oferta(self):
        pid = self.postular(self.valentina).data["id"]
        self.postular(self.diego)
        self.cambiar(pid, "en_revision")
        self.cliente.force_authenticate(self.admin)
        candidatos = self.cliente.get(f"/api/v1/ofertas/{self.oferta.id}/postulaciones/").data
        self.assertEqual(candidatos["count"], 2)
        resumen = self.cliente.get(f"/api/v1/ofertas/{self.oferta.id}/postulaciones/resumen/").data
        self.assertEqual((resumen["enviada"], resumen["en_revision"], resumen["total"]), (1, 1, 2))
        self.assertEqual(resumen["nuevas_7_dias"], 2)
        filtrado = self.cliente.get(f"/api/v1/ofertas/{self.oferta.id}/postulaciones/", {"estado": "en_revision"})
        self.assertEqual(filtrado.data["count"], 1)