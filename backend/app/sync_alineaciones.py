"""Guarda las alineaciones de hoy y mañana (hora del Este).

python -m app.sync_alineaciones
"""
from datetime import datetime, timedelta

import httpx

from .alineaciones import titulares
from .db import cliente
from .jornada import ESTE

URL = "https://stats.nba.com/js/data/leaders/00_daily_lineups_{}.json"
CABECERAS = {
    "Host": "stats.nba.com",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://stats.nba.com/",
    "Origin": "https://www.nba.com",
    "x-nba-stats-origin": "stats",
    "x-nba-stats-token": "true",
}


def descargar(dia) -> dict | None:
    r = httpx.get(URL.format(dia.strftime("%Y%m%d")), headers=CABECERAS, timeout=30)
    if r.status_code in (302, 404):
        return None  # aún no publicado (la NBA redirige a una página de error)
    r.raise_for_status()
    return r.json()


def sincronizar() -> int:
    db = cliente()
    equipos = {e["siglas"]: e["id"] for e in db.table("equipos").select("*").execute().data}
    hoy = datetime.now(ESTE).date()
    guardados, avisos = 0, []
    for dia in (hoy, hoy + timedelta(days=1)):
        datos = descargar(dia)
        if not datos:
            print(f"Alineaciones del {dia}: aún no publicadas")
            continue
        partidos = db.table("partidos").select("*").eq("fecha_nba", dia.isoformat()).execute().data
        for g in datos["games"]:
            local, visitante = g["homeTeam"], g["awayTeam"]
            ids = (equipos.get(local["teamAbbreviation"]), equipos.get(visitante["teamAbbreviation"]))
            partido = next((p for p in partidos if (p["local_id"], p["visitante_id"]) == ids), None)
            if not partido:
                avisos.append(f"Partido no encontrado: {visitante['teamAbbreviation']}@{local['teamAbbreviation']} {dia}")
                continue
            for equipo in (local, visitante):
                t = titulares(equipo)
                if len(t["jugadores"]) != 5:
                    avisos.append(f"{equipo['teamAbbreviation']}: {len(t['jugadores'])} titulares, no se guarda")
                    continue
                equipo_id = equipos[equipo["teamAbbreviation"]]
                db.table("alineaciones").delete().eq("partido_id", partido["id"]).eq("equipo_id", equipo_id).execute()
                db.table("alineaciones").insert([
                    {"partido_id": partido["id"], "equipo_id": equipo_id, **j,
                     "estado": t["estado"],
                     "actualizado_utc": t["actualizado"].isoformat() if t["actualizado"] else None}
                    for j in t["jugadores"]
                ]).execute()
                guardados += 1
    print(f"Alineaciones: {guardados} equipos guardados")
    for aviso in avisos:
        print("AVISO:", aviso)
    return guardados


if __name__ == "__main__":
    sincronizar()
