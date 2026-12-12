"""Guarda el último informe de lesiones.

python -m app.sync_lesiones              una vez
python -m app.sync_lesiones --bucle      cada 5 minutos
python -m app.sync_lesiones archivo.pdf  desde un PDF descargado a mano
"""
import io
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from pypdf import PdfReader

from .db import cliente
from .jornada import ESTE, parse_utc
from .lesiones import parsear

BASE = "https://ak-static.cms.nba.com/referee/injury/Injury-Report_{}.pdf"
CABECERAS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
    "Referer": "https://official.nba.com/",
}


def descargar() -> tuple[str, bytes]:
    """Prueba los huecos de 15 minutos desde ahora hacia atrás (3 horas)."""
    hora = datetime.now(ESTE)
    hora = hora.replace(minute=hora.minute // 15 * 15, second=0, microsecond=0)
    codigos = set()
    for i in range(12):
        url = BASE.format((hora - timedelta(minutes=15 * i)).strftime("%Y-%m-%d_%I_%M%p"))
        r = httpx.get(url, timeout=30, headers=CABECERAS)
        if r.status_code == 200:
            print(url)
            return url, r.content
        codigos.add(r.status_code)
    raise RuntimeError(f"No encuentro ningún informe reciente (códigos {codigos})")


def guardar(pdf: bytes) -> int:
    db = cliente()
    equipos = {e["nombre"]: e["id"] for e in db.table("equipos").select("*").execute().data}
    texto = "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    informe = parsear(texto, list(equipos))
    publicado = informe["publicado"].astimezone(timezone.utc)
    siglas = {e["id"]: e["siglas"] for e in db.table("equipos").select("*").execute().data}
    filas = informe["jugadores"] + informe["sin_informe"]
    cambios = 0
    for fecha, cruce in sorted({(f["fecha"], f["cruce"]) for f in filas}):
        partido = next((
            p for p in db.table("partidos").select("*").eq("fecha_nba", fecha).execute().data
            if (siglas[p["visitante_id"]], siglas[p["local_id"]]) == cruce
        ), None)
        if not partido:
            informe["avisos"].append(f"Partido no encontrado: {fecha} {cruce}")
            continue
        if partido["informe_utc"] and parse_utc(partido["informe_utc"]) >= publicado:
            continue  # ya tenemos uno más nuevo

        previos = {}
        for e in (db.table("estados").select("*, jugador:jugadores(equipo_id)")
                  .eq("partido_id", partido["id"])
                  .order("publicado_utc", desc=True).order("id", desc=True)
                  .execute().data):
            previos.setdefault(e["jugador_id"], e)

        presentes, presentados, nuevos = set(), set(), []
        for j in informe["jugadores"]:
            if (j["fecha"], j["cruce"]) != (fecha, cruce):
                continue
            equipo_id = equipos[j["equipo"]]
            jugador_id = db.table("jugadores").upsert(
                {"nombre": j["nombre"], "equipo_id": equipo_id},
                on_conflict="nombre,equipo_id").execute().data[0]["id"]
            presentes.add(jugador_id)
            presentados.add(equipo_id)
            antes = previos.get(jugador_id)
            if not antes or (antes["estado"], antes["motivo"]) != (j["estado"], j["motivo"]):
                nuevos.append((jugador_id, j["estado"], j["motivo"]))

        for jugador_id, e in previos.items():
            if (e["jugador"]["equipo_id"] in presentados and jugador_id not in presentes
                    and e["estado"] != "retirado"):
                nuevos.append((jugador_id, "retirado", ""))

        if nuevos:
            db.table("estados").insert([
                {"jugador_id": i, "partido_id": partido["id"], "estado": estado,
                 "motivo": motivo, "fuente": "informe NBA",
                 "publicado_utc": publicado.isoformat()}
                for i, estado, motivo in nuevos
            ]).execute()
        db.table("partidos").update({
            "informe_utc": publicado.isoformat(),
            "sin_informe": [s["equipo"] for s in informe["sin_informe"]
                            if (s["fecha"], s["cruce"]) == (fecha, cruce)],
        }).eq("id", partido["id"]).execute()
        cambios += len(nuevos)

    print(f"Informe de las {informe['publicado']:%H:%M} ET: {cambios} cambios")
    for aviso in informe["avisos"]:
        print("AVISO, línea sin interpretar:", aviso)
    return cambios


def main() -> None:
    argumentos = sys.argv[1:]
    if argumentos and argumentos[0] != "--bucle":
        return guardar(Path(argumentos[0]).read_bytes())
    while True:
        try:
            guardar(descargar()[1])
        except Exception as e:
            if not argumentos:
                raise
            print("Error, reintento en 5 minutos:", e)
        if not argumentos:
            return
        time.sleep(300)


if __name__ == "__main__":
    main()
