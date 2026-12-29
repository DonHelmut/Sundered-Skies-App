"""🃏 Joker-Lohn (Kalle 13.12.2026, Setting-Regel „Joker's Wild"): liegt ein
Joker offen, bekommt jeder Spieler +1 Benny, der SL +1 je Wild-Card-Gegner.
Beim Spieler erst beim Aufdecken (sonst verriete die Münze seinen Joker),
jeder Joker zahlt nur einmal, Schalter in 🎛 („jokerlohn")."""
from server import engine


def _tisch(g):
    for name in ("Tessa", "Korgo"):
        g.apply({"type": "roster_upsert", "name": name, "isWildCard": True})
        g.apply({"type": "add_from_roster", "id": g.roster[-1]["id"]})
        g.combatants[-1]["playerId"] = "p-" + name
        g.combatants[-1]["bennies"] = 2
        # Handy verbunden - sonst deckt der Server die Karte selbst auf.
        g.players.append({"id": "p-" + name, "name": name, "connected": True})
    g.apply({"type": "add_npc", "name": "Pirat", "count": 2})
    g.apply({"type": "add_npc", "name": "Käpt'n", "count": 1, "isWildCard": True})
    tessa, korgo = g.combatants[0], g.combatants[1]
    return tessa, korgo


def _joker_fuer(g, wer):
    """Neue Runde austeilen, dann zieht ``wer`` per „neu ziehen" den roten Joker."""
    g.apply({"type": "new_round"})
    for c in g.combatants:                       # kein zufälliger Joker in der Runde
        if engine.is_joker(c.get("card")):
            g.apply({"type": "redraw", "id": c["id"]})
    for c in g.combatants:
        c.pop("jokerLohnOffen", None)
    stapel = [k for k in g.deck if k["id"] != "joker-red"]
    g.discard = [k for k in g.discard if k["id"] != "joker-red"]
    g.deck = stapel + [engine.make_card("joker", "JOKER", "red")]
    g.joker_lohn = None
    g.sl_bennies = 0
    for c in g.combatants:
        if c.get("isWildCard"):
            c["bennies"] = 2 if c.get("kind") == "player" else c.get("bennies", 0)
    g.apply({"type": "redraw", "id": wer["id"]})


def test_spieler_joker_zahlt_erst_beim_aufdecken(fresh_game):
    g = fresh_game
    tessa, korgo = _tisch(g)
    kaeptn = next(c for c in g.combatants if c["name"].startswith("Käpt"))
    assert kaeptn["isWildCard"]
    _joker_fuer(g, tessa)
    assert engine.is_joker(tessa["card"]) and not tessa["revealed"]
    assert (tessa["bennies"], korgo["bennies"]) == (2, 2)
    g.apply({"type": "reveal", "id": tessa["id"]})
    assert (tessa["bennies"], korgo["bennies"]) == (3, 3)
    assert g.sl_bennies == 0                      # Spieler-Joker: SL nichts
    assert g.snapshot()["jokerLohn"]["nr"] == 1
    # Nochmal aufdecken / weitere Aktionen zahlen nicht doppelt.
    g.apply({"type": "reveal", "id": tessa["id"]})
    g.apply({"type": "benny_adjust", "id": korgo["id"], "delta": 0})
    assert (tessa["bennies"], korgo["bennies"]) == (3, 3)


def test_gegner_joker_zahlt_sofort(fresh_game):
    g = fresh_game
    tessa, korgo = _tisch(g)
    pirat = next(c for c in g.combatants if c["name"].startswith("Pirat"))
    _joker_fuer(g, pirat)
    assert pirat["revealed"]
    # Nach Regel: Gegner-Joker zahlt dem SL (1 + 1 Wild-Card-Gegner), Spielern nichts.
    assert (tessa["bennies"], korgo["bennies"]) == (2, 2)
    assert g.sl_bennies == 2
    assert g.joker_lohn["spieler"] == [] and g.joker_lohn["sl"] == 2


def test_schalter_aus_wie_bisher(fresh_game):
    g = fresh_game
    tessa, korgo = _tisch(g)
    g.apply({"type": "set_funktionen", "werte": {"jokerlohn": False}})
    pirat = next(c for c in g.combatants if c["name"].startswith("Pirat"))
    _joker_fuer(g, pirat)
    assert (tessa["bennies"], korgo["bennies"], g.sl_bennies) == (2, 2, 0)
    assert not g.snapshot()["jokerLohn"]


def test_bennies_aus_kein_lohn(fresh_game):
    g = fresh_game
    tessa, korgo = _tisch(g)
    g.apply({"type": "set_funktionen", "werte": {"bennies": False}})
    pirat = next(c for c in g.combatants if c["name"].startswith("Pirat"))
    _joker_fuer(g, pirat)
    assert (tessa["bennies"], korgo["bennies"]) == (2, 2)


def test_neue_runde_mit_joker_zahlt(fresh_game):
    """Auch beim normalen Austeilen (nicht nur „neu ziehen")."""
    g = fresh_game
    tessa, korgo = _tisch(g)
    for _ in range(80):
        g.apply({"type": "new_round", "runde": g.round})
        j = [c for c in g.combatants if engine.is_joker(c.get("card"))]
        if j and j[0]["kind"] == "npc":
            assert g.snapshot()["jokerLohn"]
            return
    raise AssertionError("in 80 Runden kein Gegner-Joker")


def test_joker_wartet_ab_zahlt_nicht_nochmal(fresh_game):
    g = fresh_game
    tessa, korgo = _tisch(g)
    pirat = next(c for c in g.combatants if c["name"].startswith("Pirat"))
    _joker_fuer(g, pirat)
    assert g.sl_bennies == 2
    # Behält er die Karte (Abwarten), zahlt derselbe Joker kein zweites Mal.
    g.apply({"type": "benny_adjust", "id": korgo["id"], "delta": 0})
    assert g.sl_bennies == 2 and g.joker_lohn["nr"] == 1


def test_verdeckter_joker_zahlt_nach_dem_zug(fresh_game):
    """Nachtlauf 1 (15.12.2026): Spieler deckt seinen Joker nicht auf, der SL
    beendet den Zug trotzdem -> vorher blieb die Karte verdeckt und der Lohn
    fiel mit der nächsten Runde weg. Jetzt liegt sie nach dem Zug offen."""
    g = fresh_game
    tessa, korgo = _tisch(g)
    _joker_fuer(g, tessa)
    g.apply({"type": "set_active", "id": tessa["id"]})
    g.apply({"type": "release"})
    assert not tessa["revealed"] and tessa["bennies"] == 2   # im Zug: Spieler deckt selbst auf
    g.apply({"type": "confirm_turn"})
    assert tessa["revealed"]
    assert (tessa["bennies"], korgo["bennies"]) == (3, 3)
    assert not tessa.get("jokerLohnOffen")                  # zahlt nur einmal


def test_ausgeschalteter_spieler_joker_liegt_offen_und_zahlt(fresh_game):
    """Nachtlauf 1, 16.12.2026: K.O. kommt nie dran und hat am Handy keinen
    Aufdecken-Knopf mehr (2.0.72) - der Joker blieb verdeckt, kein Lohn."""
    g = fresh_game
    tessa, korgo = _tisch(g)
    g.apply({"type": "set_status", "id": tessa["id"], "wounds": 3, "out": True})
    _joker_fuer(g, tessa)
    assert engine.is_joker(tessa["card"]) and tessa["revealed"]
    assert (tessa["bennies"], korgo["bennies"]) == (3, 3)
    # Auch wer mitten in der Runde fällt, liegt danach offen.
    g.apply({"type": "new_round"})
    korgo["revealed"] = False
    g.apply({"type": "set_status", "id": korgo["id"], "wounds": 3, "out": True})
    assert korgo["revealed"]


def test_ko_im_eigenen_zug_beendet_den_zug(fresh_game):
    """Nachtlauf 1, 16.12.2026: fiel die Figur, die dran war, blieb sie dran -
    am Handy „Du bist dran!" + Uhr + ⚔ Angreifen unter „Ausgeschaltet"."""
    g = fresh_game
    tessa, korgo = _tisch(g)
    g.apply({"type": "new_round"})
    g.apply({"type": "set_active", "id": korgo["id"]})
    g.apply({"type": "release"})
    assert g.active_id == korgo["id"] and g.phase == "running"
    g.apply({"type": "set_status", "id": korgo["id"], "wounds": 4})
    assert korgo["status"]["out"] and korgo["done"]
    assert g.active_id != korgo["id"] and g.phase == "gate"
    # Wer schon K.O. ist und vom SL bewusst drangesetzt wird, bleibt dran.
    g.apply({"type": "set_active", "id": korgo["id"]})
    g.apply({"type": "set_status", "id": korgo["id"], "shaken": True})
    assert g.active_id == korgo["id"]
