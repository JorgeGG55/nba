"""Conversión del calendario de la NBA. Sin red ni base de datos."""
from datetime import datetime
from zoneinfo import ZoneInfo

ESTE = ZoneInfo("America/New_York")
MADRID = ZoneInfo("Europe/Madrid")
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def parse_utc(texto: str) -> datetime:
    return datetime.fromisoformat(texto.replace("Z", "+00:00"))


def hora_madrid(inicio: datetime) -> str:
    m = inicio.astimezone(MADRID)
    return f"{DIAS[m.weekday()]} {m:%d/%m %H:%M}"


def extraer(calendario: dict) -> tuple[list[dict], list[dict]]:
    """Devuelve (equipos, partidos) listos para guardar."""
    equipos, partidos = {}, []
    for dia in calendario["leagueSchedule"]["gameDates"]:
        for g in dia["games"]:
            local, visitante = g["homeTeam"], g["awayTeam"]
            # Cruces de copa o playoffs aún sin equipos
            if not local.get("teamTricode") or not visitante.get("teamTricode"):
                continue
            for e in (local, visitante):
                equipos[e["teamId"]] = {
                    "id": e["teamId"],
                    "siglas": e["teamTricode"],
                    "nombre": f"{e['teamCity']} {e['teamName']}",
                }
            inicio = parse_utc(g["gameDateTimeUTC"])
            partidos.append({
                "id": g["gameId"],
                "fecha_nba": inicio.astimezone(ESTE).date().isoformat(),
                "inicio_utc": inicio.isoformat(),
                "local_id": local["teamId"],
                "visitante_id": visitante["teamId"],
                "estadio": g.get("arenaName"),
                "estado": g.get("gameStatusText"),
                "hora_confirmada": g.get("gameStatusText", "").strip().upper() != "TBD",
            })
    return list(equipos.values()), partidos
