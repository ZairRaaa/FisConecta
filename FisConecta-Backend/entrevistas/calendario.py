"""Genera un archivo .ics para 'Agregar al calendario' (Google Calendar, Outlook, celular)."""
from datetime import timezone as dt_timezone


def _formato(fecha):
    return fecha.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _escapar(texto):
    return (texto or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


# Conectarte con proveedores (Futuro)

def generar_ics(entrevista):
    oferta = entrevista.postulacion.oferta
    resumen = f"Entrevista · {oferta.titulo} · {oferta.empresa.nombre_comercial}"
    descripcion = f"Entrevista {entrevista.get_tipo_display().lower()}. Entrevistador: {entrevista.entrevistador or '—'}"
    lineas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//FIS Conecta//Entrevistas//ES",
        "BEGIN:VEVENT",
        f"UID:entrevista-{entrevista.pk}@fisconecta",
        f"DTSTAMP:{_formato(entrevista.actualizada_en)}",
        f"DTSTART:{_formato(entrevista.inicio)}",
        f"DTEND:{_formato(entrevista.fin)}",
        f"SUMMARY:{_escapar(resumen)}",
        f"DESCRIPTION:{_escapar(descripcion)}",
        f"LOCATION:{_escapar(entrevista.enlace_o_lugar)}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lineas) + "\r\n"