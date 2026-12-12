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


def test_una_palabra_por_linea():
    real = ("Injury Report: 12/10/26 07:15 PM Page 1 of 8 Game Date Game Time Matchup Team "
            "Player Name Current Status Reason 12/10/2026 07:00 (ET) CHI@ORL Chicago Bulls "
            "Awaka, Tobe Out G League - Two- Way Giddey, Josh Available - Sellers, Jaylin Out "
            "G League - Two- Way Wilson, Caleb Out Injury/Illness - Right Metacarpal Fracture "
            "Orlando Magic Banchero, Paolo Out Injury/Illness - Right High Ankle Sprain "
            "DET@PHI Detroit Pistons Duren, Jalen Out Injury/Illness - Right Hamstring Strain; "
            "Left Ankle Sprain").replace(" ", "\n")
    r = parsear(real, ["Chicago Bulls", "Orlando Magic", "Detroit Pistons"])
    assert r["avisos"] == []
    assert [j["nombre"] for j in r["jugadores"]] == [
        "Tobe Awaka", "Josh Giddey", "Jaylin Sellers", "Caleb Wilson",
        "Paolo Banchero", "Jalen Duren"]
    assert r["jugadores"][0]["motivo"] == "G League - Two-Way"
    assert r["jugadores"][1]["motivo"] == ""
    assert r["jugadores"][4]["equipo"] == "Orlando Magic"
    assert r["jugadores"][5]["cruce"] == ("DET", "PHI")
    assert r["jugadores"][5]["motivo"].endswith("Strain; Left Ankle Sprain")
