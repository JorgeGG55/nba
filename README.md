# Jornada NBA

Web local para ver de un vistazo la jornada de la NBA desde España: partidos en hora de Madrid y quién está descartado o en duda según el informe oficial de lesiones.

## Qué hace

- Muestra cada jornada en tarjetas compactas, con hora de Madrid y estadio.
- Lee el informe oficial de lesiones (PDF) y guarda el historial de cambios.
- Muestra el quinteto inicial de cada equipo, previsto o confirmado (la NBA lo publica unos 30 minutos antes del partido), y avisa si un titular figura como baja o duda en el informe.
- Resume el estado de cada jugador: baja, difícil, duda, probable o juega.
- Se actualiza sola cada minuto y funciona en PC y móvil.

## Stack

| Parte | Tecnología |
|---|---|
| Backend | Python, FastAPI |
| Base de datos | Supabase (Postgres) |
| Frontend | HTML, CSS y JavaScript sin compilación |
| Datos | httpx, pypdf |

## Cómo funciona

```
Calendario NBA (JSON) ──> sync_partidos ──┐
                                          ├──> Supabase ──> FastAPI ──> Web
Informe de lesiones (PDF) ─> sync_lesiones ┘
Alineaciones (JSON) ──────> sync_alineaciones ┘
```

## Instalación

Necesitas Python (probado con 3.14) y un proyecto de Supabase.

1. Crea un proyecto de Supabase y las tablas que usa la aplicación. El esquema SQL no se incluye en este repositorio.
2. Instala las dependencias. Los comandos son para Git Bash en Windows; en Linux o macOS el entorno se activa con `source .venv/bin/activate`.

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

3. Rellena `backend/.env`:

| Variable | Valor |
|---|---|
| `SUPABASE_URL` | URL del proyecto |
| `SUPABASE_SECRET_KEY` | Clave secreta (`sb_secret_...`). No la publiques |

## Uso

Desde `backend`, con el entorno activado:

```bash
python -m app.sync_partidos            # calendario de la temporada
python -m app.actualizar               # lesiones y alineaciones cada 3 minutos
uvicorn app.main:app --reload          # en otra terminal
```

Abre http://localhost:8000. Para verla en el móvil dentro de tu red, añade `--host 0.0.0.0`. La aplicación no tiene autenticación, así que no la expongas a internet.

Tests: `python -m pytest`

## Estructura

```
backend/
  app/
    main.py            API y página
    jornada.py         conversión de fechas y calendario
    lesiones.py        lectura del informe
    sync_partidos.py   descarga del calendario
    sync_lesiones.py   descarga y guardado del informe
    alineaciones.py    lectura de las alineaciones
    sync_alineaciones.py descarga y guardado de alineaciones
    actualizar.py      mantiene todo al día
    static/index.html  web
  tests/
```

## Limitaciones

- Las fuentes de la NBA no son APIs documentadas y pueden cambiar o bloquear peticiones.
- Si la descarga del calendario falla, guarda el JSON como `backend/calendario.json` y el script leerá ese archivo.
- El informe oficial no recoge todos los avisos de última hora.

## Pendiente

- [ ] Avisos de última hora
- [ ] Estadísticas de las últimas 3 temporadas

## Aviso

Proyecto personal sin relación con la NBA. La información puede estar incompleta o desfasada.
