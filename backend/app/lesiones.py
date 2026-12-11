"""Lee el texto del informe oficial de lesiones. Sin red ni base de datos.

pypdf puede devolver una palabra por línea, así que se trata todo el texto
como una sola secuencia de palabras y no se depende de los saltos de línea.
"""
import re
from datetime import datetime

from .jornada import ESTE

ESTADOS = "Out|Doubtful|Questionable|Probable|Available"
CABECERA = r"Injury Report: (\d\d/\d\d/\d\d \d\d:\d\d [AP]M)(?: Page \d+ of \d+)?"
COLUMNAS = "Game Date Game Time Matchup Team Player Name Current Status Reason"
APELLIDO = (r"(?:(?:da|de|del|van|von|Van|De|Le|Di|Dos|Vander|St\.) )?"
            r"[^\s,;]+(?: (?:Jr\.|Sr\.|II|III|IV|V))?")


def parsear(texto: str, equipos: list[str]) -> dict:
    texto = " ".join(texto.split())
    cabecera = re.search(CABECERA, texto)
    if not cabecera:
        raise ValueError("No parece un informe de lesiones")
    publicado = datetime.strptime(cabecera[1], "%m/%d/%y %I:%M %p").replace(tzinfo=ESTE)
    texto = " ".join(re.sub(CABECERA, " ", texto).replace(COLUMNAS, " ").split())

    nombres = "|".join(re.escape(e) for e in sorted(equipos, key=len, reverse=True))
    patron = re.compile(
        r"(?<!\S)(?:"
        r"(?P<fecha>\d\d/\d\d/\d{4})"
        r"|(?P<hora>\d\d:\d\d \(ET\))"
        r"|(?P<cruce>[A-Z]{3}@[A-Z]{3})"
        rf"|(?P<equipo>{nombres})"
        r"|(?P<sin>NOT YET SUBMITTED)"
        rf"|(?P<apellido>{APELLIDO}), (?P<nombre>[^\s,]+(?: [^\s,]+)??) (?P<estado>{ESTADOS})"
        r")(?!\S)"
    )

    fecha, cruce, equipo, ultimo = None, None, None, None
    jugadores, sin_informe, avisos = [], [], []

    def cerrar(resto: str) -> None:
        """El texto entre dos marcas es el motivo del último jugador."""
        resto = re.sub(r"(?<=\w)- (?=\w)", "-", resto.strip())
        if not resto:
            return
        if ultimo is None or re.search(rf"\b({ESTADOS})\b", resto):
            avisos.append(resto)
        else:
            ultimo["motivo"] = "" if resto == "-" else resto

    fin = 0
    for m in patron.finditer(texto):
        cerrar(texto[fin:m.start()])
        fin, ultimo = m.end(), None
        if m["fecha"]:
            fecha = datetime.strptime(m["fecha"], "%m/%d/%Y").date().isoformat()
        elif m["cruce"]:
            cruce, equipo = tuple(m["cruce"].split("@")), None
        elif m["equipo"]:
            equipo = m["equipo"]
        elif m["sin"]:
            sin_informe.append({"fecha": fecha, "cruce": cruce, "equipo": equipo})
        elif m["estado"]:
            if not (fecha and cruce and equipo):
                avisos.append(m[0])
                continue
            ultimo = {
                "fecha": fecha, "cruce": cruce, "equipo": equipo,
                "nombre": f"{m['nombre']} {m['apellido']}",
                "estado": m["estado"].lower(), "motivo": "",
            }
            jugadores.append(ultimo)
    cerrar(texto[fin:])
    return {"publicado": publicado, "jugadores": jugadores,
            "sin_informe": sin_informe, "avisos": avisos}
