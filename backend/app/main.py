import base64
import os
import secrets
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response

from .alineaciones import clave
from .db import cliente
from .jornada import MADRID, hora_madrid, parse_utc

app = FastAPI(title="Jornada NBA")
PAGINA = Path(__file__).parent / "static" / "index.html"


@app.middleware("http")
async def contrasena(request: Request, call_next):
    """Si existe CLAVE_WEB, la web pide contraseña (cualquier usuario). El endpoint de
    actualización se protege aparte con su propio token."""
    clave = os.environ.get("CLAVE_WEB")
    if clave and not request.url.path.startswith("/api/actualizar"):
        try:
            enviada = base64.b64decode(request.headers.get("authorization", "")[6:]).decode().partition(":")[2]
        except Exception:
            enviada = ""
        if not secrets.compare_digest(enviada.encode(), clave.encode()):
            return Response("Acceso restringido", 401, {"WWW-Authenticate": 'Basic realm="Jornada NBA"'})
    return await call_next(request)


@app.get("/api/actualizar", include_in_schema=False)
def actualizar(tarea: str = "rapido", token: str = ""):
    """Lo llama un servicio de cron externo. tarea: rapido, lesiones, alineaciones o habituales."""
    esperado = os.environ.get("TOKEN_ACTUALIZAR")
    if not esperado or not secrets.compare_digest(token.encode(), esperado.encode()):
        raise HTTPException(404)
    from . import nube  # import perezoso: la web no necesita cargar pypdf
    return nube.ejecutar(tarea)


def estimado(habituales, equipo_id, estado_por_nombre):
    """Quinteto habitual sin los descartados ni los muy dudosos del informe."""
    candidatos = sorted((h for h in habituales if h["equipo_id"] == equipo_id),
                        key=lambda h: (-h["titularidades"], -h["recientes"]))
    elegidos = [h for h in candidatos
                if estado_por_nombre.get(clave(h["nombre"])) not in ("out", "doubtful")][:5]
    if len(elegidos) < 5:
        return None
    return {"estado": "estimated", "jugadores": [
        {"nombre": h["nombre"], "posicion": h["posicion"],
         "aviso": "questionable" if estado_por_nombre.get(clave(h["nombre"])) == "questionable" else None}
        for h in elegidos]}


@app.get("/")
def inicio():
    return FileResponse(PAGINA)


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(PAGINA.parent / "favicon.ico", media_type="image/x-icon")


@app.get("/jornada")
def jornada(fecha: date | None = None):
    """fecha = día del calendario de Madrid. Sin parámetro, hoy."""
    fecha = fecha or datetime.now(MADRID).date()
    desde = datetime.combine(fecha, time.min, MADRID).astimezone(timezone.utc)
    hasta = datetime.combine(fecha + timedelta(days=1), time.min, MADRID).astimezone(timezone.utc)
    db = cliente()
    partidos = (
        db.table("partidos")
        .select("*, local:equipos!local_id(siglas,nombre), visitante:equipos!visitante_id(siglas,nombre)")
        .gte("inicio_utc", desde.isoformat()).lt("inicio_utc", hasta.isoformat())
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
    equipos_ids = sorted({p[k] for p in partidos for k in ("local_id", "visitante_id")})
    habituales = db.table("habituales").select("*").in_("equipo_id", equipos_ids).execute().data if partidos else []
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
            } or estimado(habituales, equipo_id, estado_por_nombre) or None
            p[lado]["sin_informe"] = p[lado]["nombre"] in (p["sin_informe"] or [])
    return {"fecha": fecha, "partidos": partidos}
