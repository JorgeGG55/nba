"""Calcula los titulares habituales de cada equipo (últimos 10 partidos).

python -m app.sync_habituales
Los box scores se guardan en la base de datos para no descargarlos dos veces.
"""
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
BOX = "https://cdn.nba.com/static/json/liveData/boxscore/boxscore_{}.json"


def terminados(http: httpx.Client) -> dict[int, list[str]]:
    """Por equipo, los ids de sus últimos partidos terminados (el más reciente primero)."""
    r = http.get(URL)
    r.raise_for_status()
    por_equipo: dict[int, list] = {}
    for dia in r.json()["leagueSchedule"]["gameDates"]:
        for g in dia["games"]:
            final = g.get("gameStatus") == 3 or str(g.get("gameStatusText", "")).strip() == "Final"
            if not final or g["gameId"].startswith("001"):  # sin pretemporada
                continue
            for lado in ("homeTeam", "awayTeam"):
                por_equipo.setdefault(g[lado]["teamId"], []).append((g["gameDateTimeUTC"], g["gameId"]))
    return {e: [i for _, i in sorted(v, reverse=True)[:PARTIDOS]] for e, v in por_equipo.items()}


def sincronizar(maximo: int | None = None) -> str:
    """maximo: tope de box scores nuevos por ejecución (para funciones con límite de tiempo).
    Un equipo se calcula cuando tiene todos sus partidos descargados."""
    db = cliente()
    equipos_db = {e["id"] for e in db.table("equipos").select("id").execute().data}
    cache = {f["game_id"]: f["datos"] for f in db.table("box_cache").select("*").execute().data}
    nuevos = guardados = pendientes = fallos = 0
    with httpx.Client(headers=CABECERAS, timeout=30) as http:
        for equipo_id, ids in terminados(http).items():
            if equipo_id not in equipos_db:
                continue
            partidos, completo = [], True
            for game_id in ids:
                equipos = cache.get(game_id)
                if equipos is None:
                    if maximo is not None and nuevos >= maximo:
                        completo = False
                        continue
                    try:
                        r = http.get(BOX.format(game_id))
                        r.raise_for_status()
                        equipos = resumir(r.json())
                    except Exception as e:
                        fallos += 1
                        print(f"AVISO: box score {game_id}: {e}")
                        continue
                    db.table("box_cache").upsert({"game_id": game_id, "datos": equipos}).execute()
                    cache[game_id] = equipos
                    nuevos += 1
                mio = next((x for x in equipos if x["equipo_id"] == equipo_id), None)
                if mio:
                    partidos.append(mio["jugadores"])
            if not completo:
                pendientes += 1
                continue
            filas = habituales(partidos)
            if not filas:
                continue
            db.table("habituales").delete().eq("equipo_id", equipo_id).execute()
            db.table("habituales").insert([{"equipo_id": equipo_id, **f} for f in filas]).execute()
            guardados += 1
    resumen = (f"Titulares habituales: {guardados} equipos, {pendientes} pendientes, "
               f"{nuevos} box scores nuevos, {fallos} fallidos")
    print(resumen)
    return resumen


if __name__ == "__main__":
    sincronizar()
