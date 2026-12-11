from app.alineaciones import clave, titulares


def jugador(i, nombre, estado="Expected", pos="PG"):
    return {"personId": i, "playerName": nombre, "lineupStatus": estado,
            "position": pos, "timestamp": "2026-12-11T16:08:56"}


def test_titulares_previstos_y_sin_duplicados():
    equipo = {"players": [jugador(1, "Jayson Tatum"), jugador(2, "Derrick White"),
                          jugador(3, "Paul George"), jugador(4, "Neemias Queta"),
                          jugador(5, "Jordan Walsh"), jugador(5, "Jordan Walsh"),
                          jugador(6, "Suplente", pos="")]}
    t = titulares(equipo)
    assert len(t["jugadores"]) == 5 and t["estado"] == "expected"


def test_confirmado_solo_si_todos_lo_estan():
    todos = {"players": [jugador(i, f"J{i}", "Confirmed") for i in range(5)]}
    assert titulares(todos)["estado"] == "confirmed"
    todos["players"][0]["lineupStatus"] = "Expected"
    assert titulares(todos)["estado"] == "expected"


def test_clave_une_nombres_de_distintas_fuentes():
    assert clave("De'Aaron Fox") == clave("De'Aaron Fox")
    assert clave("Robert Williams III") == clave("Robert Williams")
    assert clave("P.J. Washington Jr.") == clave("PJ Washington")
    assert clave("Nikola Jokić") == clave("Nikola Jokic")
