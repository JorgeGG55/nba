"""Mantiene al día lesiones, alineaciones y habituales. Uso: python -m app.actualizar"""
import time

from .sync_alineaciones import sincronizar
from .sync_habituales import sincronizar as habituales
from .sync_lesiones import descargar, guardar


def main() -> None:
    vuelta = 0
    while True:
        tareas = [("lesiones", lambda: guardar(descargar()[1])), ("alineaciones", sincronizar)]
        if vuelta % 10 == 0:  # cada 30 minutos
            tareas.append(("habituales", habituales))
        for nombre, tarea in tareas:
            try:
                tarea()
            except Exception as e:
                print(f"Error en {nombre}, se reintenta más tarde: {e}")
        vuelta += 1
        time.sleep(180)


if __name__ == "__main__":
    main()
