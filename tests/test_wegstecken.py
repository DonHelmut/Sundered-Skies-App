"""Wunden wegstecken (SWADE Soak, Werktags-Vorschlag A, Kalle 09.12.2026):
gleich nach dem Treffer Benny + Konstitution, Erfolg/Steigerung nehmen
Wunden dieses Treffers weg."""


def _tisch(g, bennies=3):
    g.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    g.apply({"type": "add_from_roster", "id": g.roster[-1]["id"]})
    held = g.combatants[-1]
    held["playerId"] = "p1"
    held["bennies"] = bennies
    g.apply({"type": "add_npc", "name": "Pirat", "count": 1})
    g.apply({"type": "new_round"})
    return held


def test_treffer_bietet_wegstecken_an(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 2})
    assert held["status"]["wounds"] == 2 and held["status"]["shaken"]
    assert held["wegstecken"]["wunden"] == 2


def test_nur_angeschlagen_kein_angebot(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"]})
    assert held["status"]["shaken"] and "wegstecken" not in held


def test_ohne_benny_kein_angebot(fresh_game):
    g = fresh_game
    held = _tisch(g, bennies=0)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    assert "wegstecken" not in held


def test_alles_weg_auch_nicht_angeschlagen(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 2})
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 2})
    st = held["status"]
    assert st["wounds"] == 0 and not st["shaken"]
    assert held["bennies"] == 2 and "wegstecken" not in held
    assert any("steckt 2 Wunden weg" in m["text"] for m in g.effekt_meldungen)
    assert g.messages[-1]["art"] == "weggesteckt" and g.messages[-1]["target"] == "p1"


def test_teilweise_bleibt_angeschlagen(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 2})
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 1})
    assert held["status"]["wounds"] == 1 and held["status"]["shaken"]


def test_daneben_kostet_nur_benny(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 0})
    assert held["status"]["wounds"] == 1 and held["bennies"] == 2
    assert any("misslungen" in m["text"] for m in g.effekt_meldungen)


def test_nein_und_zweimal_geht_nicht(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    g.apply({"type": "wegstecken", "id": held["id"], "nein": True})
    assert held["bennies"] == 3 and "wegstecken" not in held
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 1})
    assert held["status"]["wounds"] == 1 and held["bennies"] == 3


def test_mehr_als_der_treffer_geht_nicht(fresh_game):
    g = fresh_game
    held = _tisch(g)
    held["status"]["wounds"] = 1
    held["status"]["shaken"] = True
    g.apply({"type": "apply_hit", "id": held["id"]})          # angeschlagen -> +1 Wunde
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 3})
    assert held["status"]["wounds"] == 1 and held["status"]["shaken"]   # Stand vor dem Treffer


def test_ko_durch_treffer_wird_aufgehoben(fresh_game):
    g = fresh_game
    held = _tisch(g)
    held["status"]["wounds"] = 3
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    assert held["status"]["out"]
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 1})
    assert not held["status"]["out"] and held["status"]["wounds"] == 3


def test_sl_korrektur_und_neue_runde_beenden_angebot(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    g.apply({"type": "set_status", "id": held["id"], "wounds": 0})
    assert "wegstecken" not in held
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    g.apply({"type": "new_round", "runde": g.round})
    assert "wegstecken" not in held


def test_muell_eingaben(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    for boese in ("x", None, [1], {"a": 1}, -5):
        g.apply({"type": "wegstecken", "id": held["id"], "weg": boese})
    assert held["status"]["wounds"] in (0, 1)


def test_eigener_zug_beendet_angebot(fresh_game):
    """Sonst stand die Frage vor Erholen/Zug beenden (CI test_abend 09.12.)."""
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    assert "wegstecken" not in held
