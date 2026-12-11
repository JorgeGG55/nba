from app.jornada import extraer, hora_madrid, parse_utc


def equipo(i, siglas):
    return {"teamId": i, "teamTricode": siglas, "teamCity": "Ciudad", "teamName": siglas}


def test_jueves_en_eeuu_es_viernes_en_madrid():
    cal = {"leagueSchedule": {"gameDates": [{"games": [{
        "gameId": "x", "gameDateTimeUTC": "2026-12-11T00:30:00Z",
        "arenaName": "A", "gameStatusText": "7:30 pm ET",
        "homeTeam": equipo(1, "NYK"), "awayTeam": equipo(2, "MIA"),
    }]}]}}
    equipos, partidos = extraer(cal)
    assert len(equipos) == 2
    assert partidos[0]["fecha_nba"] == "2026-12-10"  # jueves allí
    assert hora_madrid(parse_utc(partidos[0]["inicio_utc"])) == "viernes 11/12 01:30"
