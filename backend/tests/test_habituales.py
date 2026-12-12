from app.habituales import habituales, resumir


def j(i, titular, pos="G"):
    return {"id": i, "nombre": f"J{i}", "posicion": pos, "titular": titular}


def test_habituales_ordena_por_titularidades_y_ignora_traspasados():
    ultimo = [j(1, True), j(2, True), j(3, False)]
    anterior = [j(1, True), j(3, True), j(9, True)]  # 9 ya no está en la plantilla
    r = habituales([ultimo, anterior])
    assert [x["persona_id"] for x in r] == [1, 2, 3]
    assert r[0]["titularidades"] == 2


def test_resumir_box_score():
    box = {"game": {"homeTeam": {"teamId": 7, "players": [
        {"personId": 1, "firstName": "A", "familyName": "B", "starter": "1", "position": "G"},
        {"personId": 2, "name": "C D", "starter": "0"}]}, "awayTeam": {"teamId": 8, "players": []}}}
    casa, fuera = resumir(box)
    assert casa["equipo_id"] == 7 and casa["jugadores"][0]["titular"] and not casa["jugadores"][1]["titular"]
    assert casa["jugadores"][0]["nombre"] == "A B" and fuera["jugadores"] == []
