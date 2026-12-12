"""Titulares habituales de cada equipo a partir de los box scores. Sin red ni base de datos."""
from collections import Counter

PARTIDOS = 10


def resumir(box: dict) -> list[dict]:
    """Del box score de un partido, lo mínimo de cada equipo: id y jugadores."""
    juego = box.get("game", box)
    equipos = []
    for lado in ("homeTeam", "awayTeam"):
        e = juego.get(lado) or {}
        jugadores = []
        for p in e.get("players", []):
            nombre = " ".join(filter(None, [p.get("firstName"), p.get("familyName")])) or p.get("name", "")
            jugadores.append({
                "id": p.get("personId"), "nombre": nombre, "posicion": p.get("position") or "",
                "titular": str(p.get("starter")).lower() in ("1", "true"),
            })
        equipos.append({"equipo_id": e.get("teamId"), "jugadores": jugadores})
    return equipos


def habituales(partidos: list[list[dict]]) -> list[dict]:
    """partidos: los últimos del equipo, el más reciente primero (ya resumidos para ese equipo).
    Solo cuentan los jugadores que figuran en el último, para no incluir traspasados."""
    if not partidos:
        return []
    plantilla = {j["id"]: j["nombre"] for j in partidos[0]}
    total, recientes, posiciones = Counter(), Counter(), {}
    for i, jugadores in enumerate(partidos[:PARTIDOS]):
        for j in jugadores:
            if j["titular"] and j["id"] in plantilla:
                total[j["id"]] += 1
                recientes[j["id"]] += i < 5
                if j["posicion"]:
                    posiciones.setdefault(j["id"], j["posicion"])
    orden = sorted(total, key=lambda i: (-total[i], -recientes[i]))
    return [{"persona_id": i, "nombre": plantilla[i], "posicion": posiciones.get(i, ""),
             "titularidades": total[i], "recientes": recientes[i]} for i in orden[:8]]
