import calendar
from datetime import date, timedelta


def sumar_meses(fecha, meses):
    """Fecha de fin de un periodo de N meses: 05/01/2027 + 6 meses → 04/07/2027."""
    indice = fecha.month - 1 + meses
    anio, mes = fecha.year + indice // 12, indice % 12 + 1
    dia = min(fecha.day, calendar.monthrange(anio, mes)[1])
    return date(anio, mes, dia) - timedelta(days=1)


def semanas_entre(inicio, fin):
    return ((fin - inicio).days + 1) / 7