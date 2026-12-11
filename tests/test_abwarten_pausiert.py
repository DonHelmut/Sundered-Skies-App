"""Nachtlauf 2, 10.12.2026 (Zufalls-Abläufe): wer abwartet und dann pausiert
wird, verliert mit der Karte auch das Abwarten. Vorher blieb „held" stehen:
nach „Alle zurückholen" bot das Handy „Jetzt eingreifen!" an, und die Figur
bekam mitten in der Runde einen Zug ohne Karte."""


def _kampf(g):
    for n in ("Flix", "Korgo"):
        r = g.charakter_anlegen(n)
        g.register_player(name=n, character_id=r["id"], existing_player_id=None)
    g.apply({"type": "add_npc", "name": "Ork", "count": 2})
    g.apply({"type": "new_round", "runde": 0})
    return g


def test_pausieren_beendet_abwarten(fresh_game):
    g = _kampf(fresh_game)
    flix = next(c for c in g.combatants if c["name"] == "Flix")
    g.apply({"type": "hold", "id": flix["id"]})
    assert flix["held"]
    g.apply({"type": "bench", "id": flix["id"], "on": True})
    g.apply({"type": "unbench_all"})
    assert not flix["held"] and not flix.get("card")
    vorher = g.active_id
    g.apply({"type": "intervene", "id": flix["id"]})
    assert g.active_id == vorher


def test_eingreifen_ohne_karte_geht_nicht(fresh_game):
    """Auch ein alter Stand (held ohne Karte aus einer Sicherung) greift nicht ein."""
    g = _kampf(fresh_game)
    flix = next(c for c in g.combatants if c["name"] == "Flix")
    flix["held"], flix["card"] = True, None
    vorher = g.active_id
    g.apply({"type": "intervene", "id": flix["id"]})
    assert g.active_id == vorher


def test_abwarten_bleibt_ueber_die_runde(fresh_game):
    """Gegenprobe: normales Abwarten bleibt bis zum Eingreifen (SWADE)."""
    g = _kampf(fresh_game)
    flix = next(c for c in g.combatants if c["name"] == "Flix")
    g.apply({"type": "hold", "id": flix["id"]})
    karte = flix["card"]
    g.apply({"type": "new_round", "runde": g.round})
    assert flix["held"] and flix["card"] == karte
    g.apply({"type": "intervene", "id": flix["id"]})
    assert g.active_id == flix["id"] and g.phase == "running"
