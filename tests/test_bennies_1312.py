"""Nachtlauf 1 (13.12.2026): Bennies und Anfragen.
- Erholen per Benny ging an der Hausregel „Benny an den SL“ vorbei.
- Eine Status-Anfrage mit eigener „id“ im detail traf beim Annehmen eine
  fremde Figur."""


def _tisch(g):
    # Joker-Lohn aus: sonst gibt ein zufällig gezogener Joker bei new_round
    # +1 Benny und die Zählungen hier wackeln (1 von ~27 Läufen).
    g.apply({"type": "set_funktionen", "werte": {"jokerlohn": False}})
    g.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    g.apply({"type": "add_from_roster", "id": g.roster[-1]["id"]})
    held = g.combatants[-1]
    held["playerId"] = "p1"
    held["bennies"] = 3
    g.apply({"type": "add_npc", "name": "Pirat", "count": 1})
    g.apply({"type": "new_round"})
    pirat = next(c for c in g.combatants if c["name"].startswith("Pirat"))
    return held, pirat


def test_erholen_mit_benny_geht_an_sl(fresh_game):
    g = fresh_game
    held, _ = _tisch(g)
    g.apply({"type": "set_benny_to_gm", "on": True})
    vorher = g.sl_bennies
    held["status"]["shaken"] = True
    g.apply({"type": "request", "combatantId": held["id"], "kind": "recover", "detail": {"benny": True}})
    assert not held["status"]["shaken"] and held["bennies"] == 2
    assert g.sl_bennies == vorher + 1


def test_erholen_ohne_hausregel_kein_sl_benny(fresh_game):
    g = fresh_game
    held, _ = _tisch(g)
    g.apply({"type": "set_benny_to_gm", "on": False})
    vorher = g.sl_bennies
    held["status"]["shaken"] = True
    g.apply({"type": "recover", "id": held["id"], "benny": True})
    assert held["bennies"] == 2 and g.sl_bennies == vorher


def test_anfrage_mit_fremder_id_trifft_nur_eigene_figur(fresh_game):
    g = fresh_game
    held, pirat = _tisch(g)
    g.apply({"type": "request", "combatantId": held["id"], "kind": "status",
             "detail": {"id": pirat["id"], "out": True}, "label": "Erholen"})
    req = g.requests[-1]
    g.apply({"type": "resolve_request", "id": req["id"], "apply": True})
    assert not pirat["status"].get("out")
