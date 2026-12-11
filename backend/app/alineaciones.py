"""Lectura del archivo diario de alineaciones de la NBA. Sin red ni base de datos."""
import re
import unicodedata
from datetime import datetime

from .jornada import ESTE

SUFIJOS = {"jr", "sr", "ii", "iii", "iv", "v"}


def clave(nombre: str) -> str:
    """Nombre comparable entre fuentes: sin tildes, puntos, apóstrofes ni sufijos."""
    n = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    n = re.sub(r"[^a-z\s]", "", n.replace("-", " "))
    return " ".join(t for t in n.split() if t not in SUFIJOS)


def titulares(equipo: dict) -> dict:
    """Los cinco titulares de un equipo y si están previstos o confirmados."""
    vistos, lista = set(), []
    for j in equipo.get("players", []):
        if j.get("lineupStatus") not in ("Expected", "Confirmed") or not j.get("position"):
            continue
        if j["personId"] in vistos:
            continue
        vistos.add(j["personId"])
        lista.append(j)
    confirmado = bool(lista) and all(j["lineupStatus"] == "Confirmed" for j in lista)
    marcas = [j["timestamp"] for j in lista if j.get("timestamp")]
    actualizado = None
    if marcas:  # la hora viene sin zona; la tratamos como hora del Este
        actualizado = datetime.fromisoformat(max(marcas)).replace(tzinfo=ESTE)
    return {
        "estado": "confirmed" if confirmado else "expected",
        "actualizado": actualizado,
        "jugadores": [
            {"persona_id": j["personId"], "nombre": j["playerName"], "posicion": j["position"]}
            for j in lista
        ],
    }
