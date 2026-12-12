"""Calcula los titulares habituales de cada equipo (últimos 10 partidos).

python -m app.sync_habituales
Los box scores se guardan en backend/cache para no volver a descargarlos.
"""
import json
from pathlib import Path

import httpx

from .db import cliente
from .habituales import PARTIDOS, habituales, resumir

URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json"
CABECERAS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Origin": "https://www.nba.com",
    "Referer": "https://www.nba.com/",
}
CACHE = Path("cache")
BOX = "https://cdn.nba.com/static/json/liveData/boxscore/boxscore_{}.json"


def terminados() -> dict[int, list[str]]:
    """Por equipo, los ids de sus últimos partidos terminados (el más reciente primero)."""
    datos = httpx.get(URL, timeout=30, headers=CABECERAS)
    datos.raise_for_status()
    por_equipo: dict[int, list] = {}
    for dia in datos.json()["leagueSchedule"]["gameDates"]:
        for g in dia["games"]:
            final = g.get("gameStatus") == 3 or str(g.get("gameStatusText", "")).strip() == "Final"
            if not final or g["gameId"].startswith("001"):  # sin pretemporada
                continue
            for lado in ("homeTeam", "awayTeam"):
                por_equipo.setdefault(g[lado]["teamId"], []).append((g["gameDateTimeUTC"], g["gameId"]))
    return {e: [i for _, i in sorted(v, reverse=True)[:PARTIDOS]] for e, v in por_equipo.items()}


def box(cliente_http: httpx.Client, game_id: str):
    ruta = CACHE / f"{game_id}.json"
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    r = cliente_http.get(BOX.format(game_id))
    r.raise_for_status()
    resumen = resumir(r.json())
    CACHE.mkdir(exist_ok=True)
    ruta.write_text(json.dumps(resumen), encoding="utf-8")
    return resumen


def sincronizar() -> None:
    db = cliente()
    equipos_db = {e["id"] for e in db.table("equipos").select("id").execute().data}
    guardados, fallos = 0, 0
    with httpx.Client(headers=CABECERAS, timeout=30) as http:
        for equipo_id, ids in terminados().items():
            if equipo_id not in equipos_db:
                continue
            partidos = []
            for game_id in ids:
                try:
                    equipos = box(http, game_id)
                except Exception as e:
                    fallos += 1
                    print(f"AVISO: box score {game_id}: {e}")
                    continue
                mio = next((x for x in equipos if x["equipo_id"] == equipo_id), None)
                if mio:
                    partidos.append(mio["jugadores"])
            filas = habituales(partidos)
            if not filas:
                continue
            db.table("habituales").delete().eq("equipo_id", equipo_id).execute()
            db.table("habituales").insert([{"equipo_id": equipo_id, **f} for f in filas]).execute()
            guardados += 1
    print(f"Titulares habituales: {guardados} equipos ({fallos} box scores fallidos)")


if __name__ == "__main__":
    sincronizar()
