"""Mantiene al día lesiones y alineaciones. Uso: python -m app.actualizar"""
import time

from .sync_alineaciones import sincronizar
from .sync_lesiones import descargar, guardar


def main() -> None:
    while True:
        for nombre, tarea in (("lesiones", lambda: guardar(descargar())), ("alineaciones", sincronizar)):
            try:
                tarea()
            except Exception as e:
                print(f"Error en {nombre}, se reintenta en 3 minutos: {e}")
        time.sleep(180)


if __name__ == "__main__":
    main()
