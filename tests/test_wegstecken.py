"""Wunden wegstecken (SWADE Soak, Werktags-Vorschlag A, Kalle 09.12.2026):
gleich nach dem Treffer Benny + Konstitution, Erfolg/Steigerung nehmen
Wunden dieses Treffers weg."""
import random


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


def test_heilen_raeumt_angebot_ab(fresh_game):
    """Nachttest 10.12.2026: nach „Alle heilen" gab ein später Tipp aufs
    Wegstecken die Wunden zurück und kostete einen Benny."""
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 2})
    g.apply({"type": "heal_players"})
    assert "wegstecken" not in held
    held["wegstecken"] = {"wunden": 2, "w": 0, "s": False, "out": False, "nach": [2, True, False]}
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 1})
    assert held["status"]["wounds"] == 0 and held["bennies"] == 3


def test_einzeln_heilen_raeumt_angebot_ab(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 2})
    g.apply({"type": "apply_heal", "id": held["id"]})
    assert "wegstecken" not in held


def test_kampf_ende_raeumt_angebot_ab(fresh_game):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    g.apply({"type": "end_combat"})
    assert "wegstecken" not in held


def test_angebot_uebersteht_speichern(fresh_game):
    """Der Stand nach dem Treffer kommt als JSON zurück - das Angebot muss
    danach noch gelten (Server-Neustart mitten in der Frage)."""
    import json
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 2})
    held["wegstecken"] = json.loads(json.dumps(held["wegstecken"]))
    g.apply({"type": "set_timer", "seconds": 30})
    assert "wegstecken" in held
    g.apply({"type": "wegstecken", "id": held["id"], "weg": 2})
    assert held["status"]["wounds"] == 0


# Zufalls-Eingaben rund ums Wegstecken (Nachttest 10.12.2026): Wunden bleiben
# im Rahmen, Bennies nie negativ, ein offenes Angebot passt immer zum Stand.
_MUELL = [None, True, False, 0, -1, 1, 2, 5, 10**12, -10**12, 1.5, "1", "2.5", "", "x" * 5000,
          [], [1], {}, {"a": 1}, "nan"]


def test_wegstecken_zufall(fresh_game):
    g = fresh_game
    h = _tisch(g)
    rnd = random.Random(1012)
    typen = ["wegstecken", "apply_hit", "apply_heal", "heal_players", "betaeubt_probe", "set_status",
             "benny_adjust", "end_combat", "new_round", "heilrunde_start", "undo", "confirm_turn", "release"]
    for i in range(2000):
        t = rnd.choice(typen)
        a = {"type": t}
        for k in rnd.sample(["id", "weg", "nein", "steigerungen", "wounds", "shaken", "out", "delta", "geschafft", "stunned"], rnd.randint(0, 4)):
            a[k] = rnd.choice(_MUELL + [h["id"]] * 6)
        if rnd.random() < .7:
            a["id"] = h["id"]
        try:
            g.apply(a)
        except Exception as e:
            raise AssertionError((i, a, repr(e)))
        st = h["status"]
        assert isinstance(st["wounds"], int) and 0 <= st["wounds"] <= 3, (a, st)
        assert isinstance(h.get("bennies", 0), int) and h.get("bennies", 0) >= 0, (a, h.get("bennies"))
        ws = h.get("wegstecken")
        if ws:
            assert ws["nach"] == [st["wounds"], bool(st["shaken"]), bool(st["out"])], (a, ws, st)


def test_wunden_oder_bennies_aus_beenden_angebot(fresh_game):
    """🎛 Wunden oder Bennies aus: offenes Angebot weg, auch nach dem
    Wiedereinschalten (Nachtlauf 1, 17.12.2026)."""
    g = fresh_game
    for aus in ("wunden", "bennies"):
        held = _tisch(g)
        g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
        assert "wegstecken" in held
        g.apply({"type": "set_funktionen", "werte": {aus: False}})
        assert "wegstecken" not in held
        g.apply({"type": "set_funktionen", "werte": {aus: True, "angriff": True}})
        assert "wegstecken" not in held
        g.apply({"type": "remove_combatant", "id": held["id"]})
    # Solange abgeschaltet, gibt es auch kein neues.
    held = _tisch(g)
    g.apply({"type": "set_funktionen", "werte": {"bennies": False}})
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    assert "wegstecken" not in held


def _boss(g, pool=2, **mehr):
    g.apply({"type": "add_npc", "name": "Boss", "count": 1, "isWildCard": True, **mehr})
    b = g.combatants[-1]
    g.sl_bennies = pool
    return b


def test_gegner_wildcard_zahlt_aus_dem_sl_pool(fresh_game):
    """Kalle 29.12.2026: nach Regel steckt jede Wild Card weg, nicht nur Spieler."""
    g = fresh_game
    b = _boss(g)
    g.apply({"type": "apply_hit", "id": b["id"], "steigerungen": 2})
    assert b["wegstecken"]["wunden"] == 2
    # Die Handys sollen nicht sehen, dass der Boss noch wegstecken kann.
    assert not any(c.get("wegstecken") for c in g.snapshot(fuer_spieler=True)["combatants"])
    g.apply({"type": "wegstecken", "id": b["id"], "weg": 1})
    assert b["status"]["wounds"] == 1 and g.sl_bennies == 1 and "wegstecken" not in b


def test_gegner_ohne_pool_und_statist_kein_angebot(fresh_game):
    g = fresh_game
    b = _boss(g, pool=0)
    g.apply({"type": "apply_hit", "id": b["id"], "steigerungen": 1})
    assert "wegstecken" not in b
    g.sl_bennies = 3
    g.apply({"type": "add_npc", "name": "Pirat", "count": 1})
    g.apply({"type": "apply_hit", "id": g.combatants[-1]["id"], "steigerungen": 1})
    assert "wegstecken" not in g.combatants[-1]


def test_verbuendeter_zahlt_selbst(fresh_game):
    g = fresh_game
    b = _boss(g, pool=2, ally=True)
    b["bennies"] = 1
    g.apply({"type": "apply_hit", "id": b["id"], "steigerungen": 1})
    g.apply({"type": "wegstecken", "id": b["id"], "weg": 1})
    assert b["bennies"] == 0 and g.sl_bennies == 2 and b["status"]["wounds"] == 0
