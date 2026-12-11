"""Descarga el calendario y lo guarda. Uso: python -m app.sync_partidos"""
import json
from pathlib import Path

import httpx

from .db import cliente
from .jornada import extraer

URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json"
LOCAL = Path("calendario.json")
CABECERAS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Origin": "https://www.nba.com",
    "Referer": "https://www.nba.com/",
}


def descargar() -> dict:
    if LOCAL.exists():
        return json.loads(LOCAL.read_text(encoding="utf-8"))
    r = httpx.get(URL, timeout=30, headers=CABECERAS)
    r.raise_for_status()
    return r.json()


def main() -> None:
    equipos, partidos = extraer(descargar())
    db = cliente()
    db.table("equipos").upsert(equipos).execute()
    for i in range(0, len(partidos), 500):
        db.table("partidos").upsert(partidos[i:i + 500]).execute()
    print(f"Guardados {len(equipos)} equipos y {len(partidos)} partidos")


if __name__ == "__main__":
    main()