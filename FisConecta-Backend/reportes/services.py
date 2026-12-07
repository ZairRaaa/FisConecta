"""Cálculo de indicadores: panel del administrador y empleabilidad de egresados."""
import csv
import io
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone

from convenios.models import Convenio
from entrevistas.models import Entrevista
from ofertas.models import Oferta
from postulaciones.models import Postulacion

from .models import RegistroEgresado


# ---------------------------------------------------------------- panel del administrador
def indicadores_panel():
    hoy = timezone.localdate()
    ahora = timezone.now()
    hace_7_dias = ahora - timedelta(days=7)

    activas = Oferta.objects.visibles_para_estudiantes()
    por_vencer = activas.filter(fecha_limite__lte=hoy + timedelta(days=7)).select_related("empresa")

    abiertas = Postulacion.objects.filter(estado__in=Postulacion.ABIERTOS)
    por_estado = dict(Postulacion.objects.values_list("estado").annotate(total=Count("id")))

    return {
        "ofertas_activas": activas.count(),
        "ofertas_por_vencer": por_vencer.count(),
        "candidatos": abiertas.values("estudiante").distinct().count(),
        "postulaciones_nuevas_7_dias": Postulacion.objects.filter(creada_en__gte=hace_7_dias).count(),
        "postulaciones_sin_revisar": Postulacion.objects.filter(estado=Postulacion.Estado.ENVIADA).count(),
        "entrevistas_proximas_7_dias": Entrevista.objects.filter(
            estado__in=Entrevista.ABIERTAS, inicio__gte=ahora, inicio__lte=ahora + timedelta(days=7)).count(),
        "convenios_por_validar": Convenio.objects.filter(estado=Convenio.Estado.EN_VALIDACION).count(),
        "postulaciones_por_estado": [
            {"estado": e.value, "nombre": e.label, "total": por_estado.get(e.value, 0)}
            for e in Postulacion.Estado
        ],
        "detalle_ofertas_por_vencer": [
            {"id": o.id, "titulo": o.titulo, "empresa": o.empresa.nombre_comercial,
             "fecha_limite": o.fecha_limite, "dias_restantes": o.dias_restantes}
            for o in por_vencer.order_by("fecha_limite")[:5]
        ],
    }


# ---------------------------------------------------------------- empleabilidad
def _porcentaje(parte, total):
    return round(parte * 100 / total, 1) if total else 0.0


def _resumen(qs):
    """Indicadores de un grupo de egresados (todos, una especialidad o un periodo)."""
    datos = qs.aggregate(
        total=Count("id"),
        empleados=Count("id", filter=Q(empleado=True)),
        en_su_area=Count("id", filter=Q(empleado=True, trabaja_en_su_area=True)),
        meses=Avg("meses_hasta_empleo", filter=Q(empleado=True)),
        sueldo=Avg("sueldo_inicial", filter=Q(empleado=True)),
        demo=Count("id", filter=Q(es_demo=True)),
    )
    return {
        "egresados": datos["total"],
        "empleados": datos["empleados"],
        "tasa_empleabilidad": _porcentaje(datos["empleados"], datos["total"]),
        "trabajan_en_su_area": _porcentaje(datos["en_su_area"], datos["empleados"]),
        "meses_promedio_primer_empleo": round(datos["meses"], 1) if datos["meses"] is not None else None,
        "sueldo_promedio_inicial": str(round(datos["sueldo"], 2)) if datos["sueldo"] is not None else None,
        "es_demo": datos["demo"] > 0,
    }


def filtrar_egresados(periodo=None, especialidad=None):
    qs = RegistroEgresado.objects.all()
    if periodo:
        qs = qs.filter(periodo_egreso=periodo)
    if especialidad:
        qs = qs.filter(especialidad__iexact=especialidad)
    return qs


def indicadores_empleabilidad(qs):
    resumen = _resumen(qs)
    resumen["por_sector"] = [
        {"sector": s.value, "nombre": s.label, "total": qs.filter(empleado=True, sector=s.value).count()}
        for s in RegistroEgresado.Sector
    ]
    return resumen


def agrupar(qs, campo):
    """Un resumen por cada valor de 'especialidad' o 'periodo_egreso'."""
    valores = qs.order_by(campo).values_list(campo, flat=True).distinct()
    return [{campo: valor, **_resumen(qs.filter(**{campo: valor}))} for valor in valores]


# ---------------------------------------------------------------- importar CSV
COLUMNAS = ["codigo", "periodo_egreso", "especialidad", "empleado", "trabaja_en_su_area",
            "sector", "meses_hasta_empleo", "sueldo_inicial"]
PERIODO = re.compile(r"^\d{4}-(I|II)$")
SI = {"si", "sí", "1", "true", "x"}
NO = {"no", "0", "false", ""}


def _booleano(valor, columna, errores):
    valor = (valor or "").strip().lower()
    if valor in SI:
        return True
    if valor in NO:
        return False
    errores.append(f"{columna}: usa 'si' o 'no'.")
    return False


def _fila_a_datos(fila):
    """Convierte una fila del CSV en un diccionario listo para guardar, o devuelve sus errores."""
    errores = []
    codigo = (fila.get("codigo") or "").strip()
    periodo = (fila.get("periodo_egreso") or "").strip().upper()
    especialidad = (fila.get("especialidad") or "").strip()
    if not codigo:
        errores.append("codigo: es obligatorio.")
    if not PERIODO.match(periodo):
        errores.append("periodo_egreso: usa el formato 2024-I o 2024-II.")
    if not especialidad:
        errores.append("especialidad: es obligatoria.")

    empleado = _booleano(fila.get("empleado"), "empleado", errores)
    en_su_area = _booleano(fila.get("trabaja_en_su_area"), "trabaja_en_su_area", errores)

    sector = (fila.get("sector") or "").strip().lower()
    if sector and sector not in RegistroEgresado.Sector.values:
        errores.append(f"sector: debe ser uno de {', '.join(RegistroEgresado.Sector.values)}.")

    meses = (fila.get("meses_hasta_empleo") or "").strip()
    if meses and not meses.isdigit():
        errores.append("meses_hasta_empleo: debe ser un número entero.")

    sueldo = (fila.get("sueldo_inicial") or "").strip()
    try:
        sueldo = Decimal(sueldo) if sueldo else None
    except InvalidOperation:
        errores.append("sueldo_inicial: debe ser un número, por ejemplo 2500.00.")
        sueldo = None

    if not empleado and (sector or meses or sueldo):
        errores.append("Un egresado sin empleo no lleva sector, meses ni sueldo.")

    return errores, {
        "codigo": codigo, "periodo_egreso": periodo, "especialidad": especialidad,
        "empleado": empleado, "trabaja_en_su_area": empleado and en_su_area, "sector": sector,
        "meses_hasta_empleo": int(meses) if meses.isdigit() else None, "sueldo_inicial": sueldo,
    }


def importar_csv(archivo, es_demo=False):
    """Todo o nada: si una fila tiene errores no se guarda ninguna y se devuelven los errores por fila."""
    texto = archivo.read().decode("utf-8-sig")  # utf-8-sig quita el BOM que agrega Excel
    separador = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
    lector = csv.DictReader(io.StringIO(texto), delimiter=separador)

    faltan = [c for c in COLUMNAS if c not in (lector.fieldnames or [])]
    if faltan:
        return {"ok": False, "errores": [{"fila": 1, "errores": [f"Faltan columnas: {', '.join(faltan)}."]}]}

    filas, errores, vistos = [], [], set()
    for numero, fila in enumerate(lector, start=2):  # la fila 1 es la cabecera
        problemas, datos = _fila_a_datos(fila)
        if datos["codigo"] in vistos:
            problemas.append("codigo: está repetido en el archivo.")
        vistos.add(datos["codigo"])
        if problemas:
            errores.append({"fila": numero, "errores": problemas})
        filas.append(datos)

    if errores:
        return {"ok": False, "errores": errores}
    if not filas:
        return {"ok": False, "errores": [{"fila": 2, "errores": ["El archivo no tiene datos."]}]}

    creados = actualizados = 0
    with transaction.atomic():
        for datos in filas:
            codigo = datos.pop("codigo")
            _, creado = RegistroEgresado.objects.update_or_create(
                codigo=codigo, defaults={**datos, "es_demo": es_demo})
            creados += creado
            actualizados += not creado
    return {"ok": True, "creados": creados, "actualizados": actualizados}