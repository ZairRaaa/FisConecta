from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from catalogos.models import AreaInteres, Tecnologia
from convenios.fechas import sumar_meses
from convenios.models import Convenio, DocumentoConvenio, HistorialConvenio, Propuesta
from convenios.validadores import checklist
from empresas.models import Empresa
from entrevistas.models import Entrevista
from notificaciones.models import Notificacion
from notificaciones.services import notificar
from ofertas.models import Oferta
from perfiles.models import PerfilEstudiante
from postulaciones.models import HistorialEstado, Postulacion
from reportes.models import RegistroEgresado


EMPRESAS = (
    ("Kantu Software", "Desarrollo de software", "Huancayo, Junín"),
    ("Quipu Datos", "Inteligencia de negocios", "Lima"),
    ("Nube Mantaro", "Infraestructura y nube", "Huancayo, Junín"),
    ("Sumaq Digital", "Productos digitales", "Tarma, Junín"),
    ("Pukio Tecnología", "Soporte y seguridad", "Concepción, Junín"),
)

TIPOS_ADICIONALES = {
    "Mesa de ayuda e inventario TI": Oferta.Tipo.PROFESIONAL,
    "Desarrollo full stack": Oferta.Tipo.EMPLEO,
}

# Empresa, título, área, modalidad, días de vigencia, tarea y requisito.
OFERTAS = (
    (0, "Desarrollo backend con Python", "Desarrollo de software", "hibrido", 6,
     "Crear endpoints REST y pruebas con Django.", "Python, Git y fundamentos de SQL."),
    (1, "Análisis de datos y visualización", "Datos e IA", "remoto", 27,
     "Limpiar tablas y construir indicadores para un tablero.", "SQL, hojas de cálculo y Python básico."),
    (2, "Infraestructura de redes", "Redes y nube", "presencial", 35,
     "Actualizar el inventario y diagramar la red de laboratorio.", "Redes TCP/IP y Linux básico."),
    (3, "Desarrollo frontend con React", "Desarrollo frontend", "hibrido", 39,
     "Construir pantallas accesibles de un portal interno.", "HTML, CSS y JavaScript."),
    (4, "Monitoreo de seguridad", "Ciberseguridad", "presencial", 44,
     "Clasificar alertas de un entorno de entrenamiento.", "Fundamentos de redes y lectura de registros."),
    (0, "Automatización de pruebas", "Calidad de software", "remoto", 49,
     "Preparar casos de prueba y automatizar recorridos de usuario.", "Git y nociones de pruebas web."),
    (2, "Cloud y automatización CI/CD", "Cloud y DevOps", "remoto", 53,
     "Documentar despliegues y mantener una canalización de CI.", "Linux, Git y Docker básico."),
    (3, "Desarrollo móvil Android", "Desarrollo móvil", "hibrido", 57,
     "Implementar pantallas y probarlas en emuladores.", "Kotlin o Java y consumo de API REST."),
    (4, "Mesa de ayuda e inventario TI", "Soporte e infraestructura", "presencial", 61,
     "Registrar incidencias y ordenar el inventario de equipos.", "Diagnóstico básico de hardware y software."),
    (1, "Ingeniería de datos con SQL", "Datos e IA", "remoto", 65,
     "Construir consultas y validar la calidad de conjuntos de datos.", "SQL y modelado relacional."),
    (0, "Desarrollo full stack", "Desarrollo de software", "hibrido", 70,
     "Integrar formularios React con una API de Django.", "JavaScript, Python y Git."),
    (3, "Diseño de interfaces web", "Desarrollo frontend", "remoto", 75,
     "Probar la navegación y documentar mejoras de usabilidad.", "Prototipado y HTML/CSS."),
    (2, "Observabilidad de servicios", "Cloud y DevOps", "remoto", 80,
     "Preparar métricas y un tablero de monitoreo.", "Linux y fundamentos de contenedores."),
    (4, "Soporte para el laboratorio TI", "Soporte e infraestructura", "presencial", 85,
     "Documentar el mantenimiento preventivo de equipos.", "Sistemas operativos y atención al usuario."),
)


def pdf_demo(titulo):
    """Documento PDF de una página, con un aviso visible de demostración."""
    contenido = (
        f"BT /F1 22 Tf 60 740 Td ({titulo}) Tj /F1 12 Tf "
        "0 -42 Td (FIS Conecta - Documento de demostracion) Tj "
        "0 -24 Td (Ejemplo ficticio. Sin validez academica ni contractual.) Tj ET"
    ).encode("ascii")
    objetos = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(contenido)).encode() + b" >>\nstream\n" + contenido + b"\nendstream",
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for numero, objeto in enumerate(objetos, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n")
    inicio_xref = len(pdf)
    pdf.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode())
    return ContentFile(bytes(pdf), name="demo.pdf")


def preparar_perfil(usuario, codigo, area, tecnologia, hoy):
    perfil, _ = PerfilEstudiante.objects.get_or_create(usuario=usuario)
    if not perfil.codigo_estudiante:
        perfil.codigo_estudiante = codigo
        perfil.ciclo = 9
        perfil.promedio = Decimal("16.50")
        perfil.disponible_desde = hoy
        perfil.horas_semanales = 30
        perfil.turno = PerfilEstudiante.Turno.FLEXIBLE
        perfil.modalidades = ["remoto", "hibrido", "presencial"]
    if not perfil.github_url:
        perfil.github_url = "https://github.com/octocat"
    if not perfil.cv:
        perfil.cv = pdf_demo("CV de ejemplo")
        perfil.cv_subido_en = timezone.now()
    perfil.save()
    if not perfil.areas_interes.exists():
        perfil.areas_interes.add(AreaInteres.objects.get(nombre=area))
    if perfil.tecnologias.count() < 3:
        perfil.tecnologias.add(*Tecnologia.objects.filter(nombre__in=["Git", "SQL", tecnologia]))
    return perfil


def postulacion_demo(perfil, oferta, coordinacion, *etapas):
    estado = Postulacion.Estado
    postulacion = Postulacion.objects.create(
        estudiante=perfil.usuario, oferta=oferta, snapshot_perfil=perfil.snapshot(),
        estado=etapas[-1], vista_por_empresa=len(etapas) > 1,
        vista_en=timezone.now() if len(etapas) > 1 else None,
    )
    for anterior, siguiente in zip(("", *etapas), etapas):
        HistorialEstado.objects.create(
            postulacion=postulacion, estado_anterior=anterior, estado_nuevo=siguiente,
            autor=perfil.usuario if siguiente == estado.ENVIADA else coordinacion,
            comentario="Actividad de demostración.",
        )
    return postulacion


def entrevista_demo(postulacion, coordinacion, fecha, modalidad, confirmada=False):
    return Entrevista.objects.create(
        postulacion=postulacion, creada_por=coordinacion,
        inicio=timezone.make_aware(datetime.combine(fecha, time(10))),
        modalidad=modalidad,
        enlace_o_lugar="Sala de capacitación (ubicación ficticia)" if modalidad == "presencial" else "",
        entrevistador="Equipo de selección (Demo)",
        estado=Entrevista.Estado.CONFIRMADA if confirmada else Entrevista.Estado.PROGRAMADA,
    )


def propuesta_demo(postulacion, coordinacion, hoy, dias, aceptada=False):
    return Propuesta.objects.create(
        postulacion=postulacion, creada_por=coordinacion, fecha_inicio=hoy + timedelta(days=dias),
        responder_antes_de=hoy + timedelta(days=14), duracion_meses=6, horas_semanales=30,
        horario="Lunes a viernes, 9:00 a 15:00", subvencion=postulacion.oferta.subvencion,
        estado=Propuesta.Estado.ACEPTADA if aceptada else Propuesta.Estado.PENDIENTE,
        respondida_en=timezone.now() if aceptada else None,
    )


def convenio_demo(propuesta, coordinacion, aprobar=False):
    ahora = timezone.now()
    fin = sumar_meses(propuesta.fecha_inicio, propuesta.duracion_meses)
    estudiante = propuesta.postulacion.estudiante
    convenio = Convenio.objects.create(
        postulacion=propuesta.postulacion, estado=Convenio.Estado.EN_VALIDACION,
        fecha_inicio=propuesta.fecha_inicio, fecha_fin=fin, horas_semanales=propuesta.horas_semanales,
        horas_diarias=6, horario=propuesta.horario, subvencion=propuesta.subvencion, enviado_en=ahora,
        tutor_empresa_nombre="Tutor de empresa (Demo)", tutor_empresa_cargo="Mentor técnico",
        tutor_empresa_email="tutor.empresa@fisconecta.test",
        tutor_academico_nombre="Tutor académico (Demo)", tutor_academico_email="tutor.fis@fisconecta.test",
        poliza_aseguradora="Aseguradora ficticia (Demo)", poliza_numero="DEMO-FIS-01", poliza_vigente_hasta=fin,
    )
    HistorialConvenio.objects.create(
        convenio=convenio, estado_nuevo=Convenio.Estado.BORRADOR, autor=estudiante,
        comentario="Propuesta de demostración aceptada.",
    )
    HistorialConvenio.objects.create(
        convenio=convenio, estado_anterior=Convenio.Estado.BORRADOR,
        estado_nuevo=Convenio.Estado.EN_VALIDACION, autor=estudiante,
        comentario="Documentos ficticios enviados a validación.",
    )
    titulos = ("Convenio firmado", "Plan de aprendizaje", "Constancia de matricula", "Poliza de seguro", "Ficha RUC")
    for tipo, titulo in zip(DocumentoConvenio.Tipo, titulos):
        DocumentoConvenio.objects.create(
            convenio=convenio, tipo=tipo, archivo=pdf_demo(titulo), subido_por=estudiante,
            estado=DocumentoConvenio.Estado.APROBADO if aprobar else DocumentoConvenio.Estado.PENDIENTE,
            revisado_por=coordinacion if aprobar else None, revisado_en=ahora if aprobar else None,
        )
    if aprobar:
        if not all(regla["ok"] for regla in checklist(convenio)):
            raise CommandError("El convenio de demostración no cumple la lista de validación.")
        convenio.estado = Convenio.Estado.APROBADO
        convenio.aprobado_en = ahora
        convenio.aprobado_por = coordinacion
        convenio.save(update_fields=["estado", "aprobado_en", "aprobado_por", "actualizado_en"])
        HistorialConvenio.objects.create(
            convenio=convenio, estado_anterior=Convenio.Estado.EN_VALIDACION,
            estado_nuevo=Convenio.Estado.APROBADO, autor=coordinacion,
            comentario="Convenio de demostración aprobado.",
        )
    return convenio


class Command(BaseCommand):
    help = "Carga una vez un conjunto ficticio de datos si existen las dos cuentas de prueba."

    @transaction.atomic
    def handle(self, *args, **opciones):
        usuario = get_user_model()
        cuentas = usuario.objects.select_for_update().filter(is_active=True)
        coordinacion = cuentas.filter(
            email="coordinacion.prueba@fisconecta.test", rol=usuario.Rol.ADMINISTRADOR,
        ).first()
        estudiante = cuentas.filter(
            email="estudiante.prueba@fisconecta.test", rol=usuario.Rol.ESTUDIANTE,
        ).first()
        if not (coordinacion and estudiante):
            self.stdout.write("Carga de demostración omitida: faltan las cuentas de prueba.")
            return

        # Esta empresa se crea dentro de la misma transacción que toda la carga.
        # Si ya existe, se conservan las modificaciones hechas durante la demostración.
        if Empresa.objects.filter(ruc="20000000001").exists():
            self.stdout.write("Los datos de demostración ya están cargados.")
            return

        hoy = timezone.localdate()
        empresas = [
            Empresa.objects.create(
                ruc=f"200000000{numero:02}", nombre_comercial=f"{nombre} (Demo)",
                razon_social=f"{nombre} - Empresa ficticia", sector=sector, ubicacion=ciudad,
                descripcion="Empresa ficticia para practicar el flujo de FIS Conecta.",
            )
            for numero, (nombre, sector, ciudad) in enumerate(EMPRESAS, start=1)
        ]
        areas = {area.nombre: area for area in AreaInteres.objects.filter(activo=True)}
        ofertas = []
        for indice, (empresa, titulo, area, modalidad, dias, tarea, requisito) in enumerate(OFERTAS):
            oferta = Oferta.objects.create(
                empresa=empresas[empresa], area=areas[area], titulo=f"{titulo} (Demo)",
                modalidad=modalidad, ubicacion=empresas[empresa].ubicacion if modalidad != "remoto" else "Remoto, Perú",
                tipo=TIPOS_ADICIONALES.get(titulo, Oferta.Tipo.PREPROFESIONAL),
                fecha_limite=hoy + timedelta(days=dias), subvencion=Decimal(1350 + 50 * (indice % 5)),
                descripcion=f"Convocatoria ficticia de demostración. {tarea}",
                funciones=f"{tarea}\nDocumentar avances con el equipo de práctica.",
                requisitos=f"{requisito}\nDisponibilidad de 30 horas semanales.", creada_por=coordinacion,
            )
            if indice != 12:
                oferta.publicar()
            if indice == 13:
                oferta.cerrar()
            ofertas.append(oferta)

        perfil = preparar_perfil(estudiante, "FIS-PRUEBA", "Desarrollo de software", "Python", hoy)
        perfiles = [perfil]
        for numero, (nombre, area, tecnologia) in enumerate((
            ("Ari", "Datos e IA", "Python"),
            ("Sam", "Redes y nube", "Docker"),
        ), start=1):
            candidato = usuario.objects.create_user(
                email=f"candidato.demo{numero}@fisconecta.test", first_name=nombre, last_name="Demo",
            )
            perfiles.append(preparar_perfil(candidato, f"FIS-DEMO-{numero}", area, tecnologia, hoy))

        estado = Postulacion.Estado
        enviada = (estado.ENVIADA,)
        revision = (*enviada, estado.EN_REVISION)
        en_entrevista = (*revision, estado.ENTREVISTA)
        seleccion = (*en_entrevista, estado.SELECCIONADO)
        postulaciones = [
            postulacion_demo(perfil, oferta, coordinacion, *etapas)
            for oferta, etapas in zip(ofertas, (enviada, revision, en_entrevista, seleccion, seleccion, seleccion))
        ]
        postulacion_demo(perfiles[1], ofertas[0], coordinacion, *revision)
        postulacion_demo(perfiles[2], ofertas[0], coordinacion, *enviada)
        adicional = postulacion_demo(perfiles[2], ofertas[7], coordinacion, *en_entrevista)

        entrevista = entrevista_demo(
            postulaciones[2], coordinacion, hoy + timedelta(days=3), Entrevista.Modalidad.VIRTUAL,
        )
        entrevista_demo(adicional, coordinacion, hoy + timedelta(days=5), Entrevista.Modalidad.PRESENCIAL, confirmada=True)
        propuesta_demo(postulaciones[3], coordinacion, hoy, 28)
        aprobado = convenio_demo(propuesta_demo(postulaciones[4], coordinacion, hoy, 35, aceptada=True), coordinacion, aprobar=True)
        validar = convenio_demo(propuesta_demo(postulaciones[5], coordinacion, hoy, 240, aceptada=True), coordinacion)

        avisos = (
            (estudiante, Notificacion.Tipo.CAMBIO_ESTADO, "Tu postulación está en revisión", "Consulta el historial de la postulación.", f"/postulaciones/{postulaciones[1].pk}"),
            (estudiante, Notificacion.Tipo.ENTREVISTA, "Tienes una entrevista por confirmar", "Revisa la fecha de tu entrevista de demostración.", f"/entrevistas/{entrevista.pk}"),
            (estudiante, Notificacion.Tipo.CONVENIO, "Recibiste una propuesta", "Revisa las condiciones y prueba cómo responder.", f"/postulaciones/{postulaciones[3].pk}"),
            (estudiante, Notificacion.Tipo.CONVENIO, "Tu convenio fue aprobado", "Consulta el convenio y sus documentos de demostración.", f"/convenios/{aprobado.pk}"),
            (coordinacion, Notificacion.Tipo.NUEVA_POSTULACION, "Nuevas candidaturas de demostración", "Revisa y compara los perfiles de prueba.", f"/admin/ofertas/{ofertas[0].pk}/candidatos"),
            (coordinacion, Notificacion.Tipo.CONVENIO, "Convenio pendiente de validación", "Revisa los documentos ficticios de este convenio.", f"/convenios/{validar.pk}"),
        )
        for destinatario, tipo, titulo, cuerpo, enlace in avisos:
            notificar(destinatario, f"{titulo} (Demo)", cuerpo, tipo=tipo, enlace=enlace, correo=False)

        if not RegistroEgresado.objects.exists():
            call_command("cargar_empleabilidad_demo", cantidad=120, stdout=self.stdout)

        self.stdout.write(self.style.SUCCESS(
            "Datos demo cargados: 5 empresas, 14 ofertas, 3 perfiles, 9 postulaciones, "
            "2 entrevistas, 3 propuestas, 2 convenios y 6 notificaciones."
        ))
