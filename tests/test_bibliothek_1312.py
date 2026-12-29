"""Nachtlauf 3 (13.12.2026): Wunden passen sich an, wenn sich die Obergrenze
ändert. Vorher blieb eine auf Statist umgestellte Wild Card mit 3 Wunden
stehen - Statisten sind bei der 3. Wunde längst raus."""


def _figur(g, wc=True):
    g.apply({"type": "add_npc", "name": "Boss", "isWildCard": wc})
    return g.combatants[-1]


def test_wildcard_zu_statist_mit_drei_wunden_ist_raus(fresh_game):
    g = fresh_game
    g.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    b = _figur(g)
    g.apply({"type": "set_status", "id": b["id"], "wounds": 3})
    g.apply({"type": "edit_combatant", "id": b["id"], "isWildCard": False})
    assert b["status"]["wounds"] == 2 and b["status"]["out"]


def test_wildcard_zu_statist_ohne_zuviel_wunden_bleibt(fresh_game):
    g = fresh_game
    g.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    b = _figur(g)
    g.apply({"type": "set_status", "id": b["id"], "wounds": 1})
    g.apply({"type": "edit_combatant", "id": b["id"], "isWildCard": False})
    assert b["status"]["wounds"] == 1 and not b["status"]["out"]


def test_charakterliste_auf_statist_zieht_wunden_mit(fresh_game):
    g = fresh_game
    g.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    r = g.charakter_anlegen("Korgo")
    g.register_player(name="Korgo", character_id=r["id"], existing_player_id=None)
    k = g.combatants[0]
    g.apply({"type": "set_status", "id": k["id"], "wounds": 3})
    g.apply({"type": "roster_upsert", "id": r["id"], "name": "Korgo", "isWildCard": False})
    assert k["status"]["wounds"] == 2 and k["status"]["out"]


def test_statisten_ko_strenger_trifft_verwundete(fresh_game):
    g = fresh_game
    g.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    s = _figur(g, wc=False)
    g.apply({"type": "set_status", "id": s["id"], "wounds": 1})
    g.apply({"type": "set_statisten_ko", "value": 1})
    assert s["status"]["wounds"] == 0 and s["status"]["out"]


def test_ohne_auto_ko_nur_begrenzt(fresh_game):
    g = fresh_game
    g.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    g.apply({"type": "set_auto_incap", "on": False})
    b = _figur(g)
    g.apply({"type": "set_status", "id": b["id"], "wounds": 3})
    g.apply({"type": "edit_combatant", "id": b["id"], "isWildCard": False})
    assert b["status"]["wounds"] == 2 and not b["status"]["out"]
