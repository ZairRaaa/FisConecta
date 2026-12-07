import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PATRON_GITHUB = re.compile(r"^https?://(www\.)?github\.com/([A-Za-z0-9-]{1,39})/?$")


def usuario_de_url(url):
    """'https://github.com/valerojas-dev' → 'valerojas-dev' (o None si la URL no es válida)."""
    coincidencia = PATRON_GITHUB.match(url or "")
    return coincidencia.group(2) if coincidencia else None


def consultar_usuario(usuario):
    """Pregunta a la API pública de GitHub si el usuario existe.

    Devuelve el número de repositorios públicos, o None si no existe.
    Lanza ConnectionError si GitHub no responde.
    """
    peticion = Request(f"https://api.github.com/users/{usuario}",
                       headers={"Accept": "application/vnd.github+json", "User-Agent": "fis-conecta"})
    try:
        with urlopen(peticion, timeout=5) as respuesta:
            datos = json.loads(respuesta.read())
            return datos.get("public_repos", 0)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise ConnectionError("GitHub respondió con un error.") from error
    except URLError as error:
        raise ConnectionError("No se pudo conectar con GitHub.") from error