from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from .alineaciones import clave
from .db import cliente
from .jornada import ESTE, hora_madrid, parse_utc

app = FastAPI(title="Jornada NBA")
PAGINA = Path(__file__).parent / "static" / "index.html"


@app.get("/")
def inicio():
    return FileResponse(PAGINA)


@app.get("/jornada")
def jornada(fecha: date | None = None):
    """fecha = día NBA (EE. UU.). Sin parámetro, la jornada de hoy allí."""
    fecha = fecha or datetime.now(ESTE).date()
    db = cliente()
    partidos = (
        db.table("partidos")
        .select("*, local:equipos!local_id(siglas,nombre), visitante:equipos!visitante_id(siglas,nombre)")
        .eq("fecha_nba", fecha.isoformat())
        .order("inicio_utc")
        .execute()
        .data
    )
    filas = []
    if partidos:
        filas = (
            db.table("estados").select("*, jugador:jugadores(nombre,equipo_id)")
            .in_("partido_id", [p["id"] for p in partidos])
            .order("publicado_utc", desc=True).order("id", desc=True)
            .execute().data
        )
    quintetos = []
    if partidos:
        quintetos = (
            db.table("alineaciones").select("*")
            .in_("partido_id", [p["id"] for p in partidos]).execute().data
        )
    actuales = {}  # la fila más reciente de cada jugador y partido
    for e in filas:
        actuales.setdefault((e["partido_id"], e["jugador_id"]), e)
    for p in partidos:
        p["hora_madrid"] = (
            hora_madrid(parse_utc(p["inicio_utc"])) if p["hora_confirmada"] else "por confirmar"
        )
        p["informe_madrid"] = (
            hora_madrid(parse_utc(p["informe_utc"])) if p["informe_utc"] else None
        )
        for lado in ("visitante", "local"):
            p[lado]["bajas"] = [
                {"nombre": e["jugador"]["nombre"], "estado": e["estado"], "motivo": e["motivo"] or ""}
                for e in actuales.values()
                if e["partido_id"] == p["id"] and e["jugador"]["equipo_id"] == p[f"{lado}_id"]
            ]
            equipo_id = p[f"{lado}_id"]
            estado_por_nombre = {
                clave(e["jugador"]["nombre"]): e["estado"]
                for e in actuales.values()
                if e["partido_id"] == p["id"] and e["jugador"]["equipo_id"] == equipo_id
            }
            quinteto = [q for q in quintetos if q["partido_id"] == p["id"] and q["equipo_id"] == equipo_id]
            p[lado]["titulares"] = quinteto and {
                "estado": quinteto[0]["estado"],
                "jugadores": [
                    {"nombre": q["nombre"], "posicion": q["posicion"],
                     "aviso": estado_por_nombre.get(clave(q["nombre"]))
                     if estado_por_nombre.get(clave(q["nombre"])) in ("out", "doubtful", "questionable") else None}
                    for q in quinteto
                ],
            } or None
            p[lado]["sin_informe"] = p[lado]["nombre"] in (p["sin_informe"] or [])
    return {"fecha_nba": fecha, "partidos": partidos}
