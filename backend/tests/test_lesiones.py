from app.lesiones import parsear

TEXTO = """Injury Report: 11/19/26 11:30 AM
Page 1 of 3
Game Date Game Time Matchup Team Player Name Current Status Reason
11/19/2026 08:00 (ET) GSW@MEM Golden State Warriors NOT YET SUBMITTED
Memphis Grizzlies NOT YET SUBMITTED
LAC@SAS LA Clippers Beal, Bradley Out
Injury/Illness - Right Knee Injury
Management
Ingram, Brandon Out Injury/Illness - Right Heel Surgery
San Antonio Spurs Brown, Maliq Out G League - Two-Way
Page 2 of 3
Williams III, Robert Questionable Rest
"""
EQUIPOS = ["Golden State Warriors", "Memphis Grizzlies", "LA Clippers", "San Antonio Spurs"]


def test_parser():
    r = parsear(TEXTO, EQUIPOS)
    assert r["avisos"] == []
    assert len(r["sin_informe"]) == 2
    beal, ingram, brown, williams = r["jugadores"]
    assert beal["nombre"] == "Bradley Beal"
    assert beal["motivo"] == "Injury/Illness - Right Knee Injury Management"
    assert ingram["equipo"] == "LA Clippers"
    assert brown["equipo"] == "San Antonio Spurs"
    assert williams["nombre"] == "Robert Williams III"
    assert williams["cruce"] == ("LAC", "SAS")
