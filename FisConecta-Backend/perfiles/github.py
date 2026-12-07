import json
import logging
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from http.client import HTTPException
from time import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.core.cache import cache

logger = logging.getLogger(__name__)
PATRON_GITHUB = re.compile(r"^https?://(www\.)?github\.com/([A-Za-z0-9-]{1,39})/?$", re.IGNORECASE)
ERROR_CONEXION = "GitHub no está disponible en este momento. Intenta verificar el enlace más tarde."
CLAVE_LIMITE_API = "github:api:limitada"


@dataclass(frozen=True)
class PerfilPublico:
    repos_publicos: int | None = None


class MetadatosPerfil(HTMLParser):
    def __init__(self):
        super().__init__()
        self.propiedades = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            atributos = dict(attrs)
            propiedad = atributos.get("property")
            if propiedad in ("og:type", "profile:username"):
                self.propiedades[propiedad] = atributos.get("content") or ""


def usuario_de_url(url):
    """Extrae el usuario de una URL de perfil de GitHub."""
    coincidencia = PATRON_GITHUB.fullmatch(url or "")
    return coincidencia.group(2) if coincidencia else None


def _leer(url, tipo, max_bytes):
    peticion = Request(url, headers={"Accept": tipo, "User-Agent": "fis-conecta"})
    with urlopen(peticion, timeout=5) as respuesta:
        return respuesta.read(max_bytes)


def _consultar_api(usuario):
    datos = json.loads(_leer(f"https://api.github.com/users/{usuario}", "application/vnd.github+json", 65_536))
    repos = datos.get("public_repos") if isinstance(datos, dict) else None
    if type(repos) is not int or repos < 0:
        raise ValueError("La API no devolvió un recuento válido.")
    return PerfilPublico(repos)


def _consultar_pagina(usuario):
    texto = _leer(f"https://github.com/{usuario}", "text/html", 1_048_576)
    metadatos = MetadatosPerfil()
    metadatos.feed(texto.decode("utf-8", errors="replace"))
    propiedades = metadatos.propiedades
    if propiedades.get("og:type") == "profile" and propiedades.get("profile:username", "").casefold() == usuario.casefold():
        return PerfilPublico()
    raise ValueError("La página pública no confirmó el perfil solicitado.")


def _guardar_limite_api(error):
    if error.code not in (403, 429):
        return
    cabeceras = error.headers or {}
    reintento = cabeceras.get("Retry-After", "")
    reinicio = cabeceras.get("X-RateLimit-Reset", "")
    espera = int(reintento) if reintento.isdecimal() else 60
    if cabeceras.get("X-RateLimit-Remaining") == "0" and reinicio.isdecimal():
        espera = max(espera, int(reinicio) - int(time()) + 1)
    cache.set(CLAVE_LIMITE_API, True, timeout=max(1, espera))


def consultar_usuario(usuario):
    """Consulta un perfil público, con el recuento si está disponible en la API."""
    clave = f"github:perfil:{usuario.casefold()}"
    previo = cache.get(clave)
    if previo is not None:
        return previo

    if not cache.get(CLAVE_LIMITE_API):
        try:
            perfil = _consultar_api(usuario)
        except HTTPError as error:
            if error.code == 404:
                return None
            logger.info("La API de GitHub respondió HTTP %s.", error.code)
            _guardar_limite_api(error)
        except (OSError, HTTPException, ValueError):
            logger.info("La API de GitHub no devolvió un perfil válido.")
        else:
            cache.set(clave, perfil, 15 * 60)
            return perfil

    try:
        perfil = _consultar_pagina(usuario)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise ConnectionError(ERROR_CONEXION) from error
    except (OSError, HTTPException, ValueError) as error:
        raise ConnectionError(ERROR_CONEXION) from error
    cache.set(clave, perfil, 60)
    return perfil
