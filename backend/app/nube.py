"""Tareas de actualización pensadas para ejecutarse desde la web (Vercel)."""
import re
from datetime import datetime, timezone

from .db import cliente
from .jornada import ESTE, parse_utc
from .sync_alineaciones import sincronizar as alineaciones
from .sync_habituales import sincronizar as habituales
from .sync_lesiones import descargar, guardar


def momento_informe(url: str) -> datetime:
    """Hora (del Este) que indica el nombre del PDF: Injury-Report_2026-12-11_09_15PM.pdf"""
    m = re.search(r"Injury-Report_(\d{4}-\d\d-\d\d)_(\d\d)_(\d\d)(AM|PM)", url)
    if not m:
        raise ValueError(f"Nombre de informe inesperado: {url}")
    return datetime.strptime(f"{m[1]} {m[2]}:{m[3]} {m[4]}", "%Y-%m-%d %I:%M %p").replace(tzinfo=ESTE)


def lesiones() -> str:
    url, pdf = descargar()
    ultimo = (cliente().table("partidos").select("informe_utc").gt("informe_utc", "2000-01-01")
              .order("informe_utc", desc=True).limit(1).execute().data)
    if ultimo and parse_utc(ultimo[0]["informe_utc"]) >= momento_informe(url).astimezone(timezone.utc):
        return "sin informe nuevo"
    return f"{guardar(pdf)} cambios"


def ejecutar(tarea: str) -> dict:
    tareas = {"lesiones": lesiones, "alineaciones": lambda: f"{alineaciones()} equipos",
              "habituales": lambda: habituales(maximo=100)}
    if tarea == "rapido":
        elegidas = ["lesiones", "alineaciones"]
    elif tarea in tareas:
        elegidas = [tarea]
    else:
        return {"error": f"tarea desconocida: {tarea}"}
    resultado = {}
    for nombre in elegidas:
        try:
            resultado[nombre] = tareas[nombre]()
        except Exception as e:  # una tarea fallida no debe impedir las demás
            resultado[nombre] = f"error: {e}"
    return resultado
