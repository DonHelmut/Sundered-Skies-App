"""Zufalls-Abläufe der Heilen-Runde (Nachtlauf 2, 14.12.2026): Heilen,
K.O.-Probe, Verletzung, Rast, Treffer, Pausieren, Entfernen, Rückgängig,
Neustart - nach jedem Schritt müssen Wunden, Verletzungen und die Karten der
Heilen-Runde zusammenpassen."""
import json
import random

import pytest

from server.game import max_wounds
from tests.test_zufallsablaeufe import neu


def inv(g):
    ids = {c["id"] for c in g.combatants}
    for c in g.combatants:
        s = c.get("status") or {}
        w = s.get("wounds") or 0
        assert 0 <= w <= max(3, max_wounds(c, g.statisten_ko)), (c["name"], s)
        for v in c.get("verletzungen") or []:
            assert isinstance(v, dict) and v.get("id"), v
    hr = g.heilrunde
    if hr:
        assert set(hr["e"]) >= set(hr["ids"]), hr
        for cid, e in hr["e"].items():
            assert len(e["heiler"]) == len(set(e["heiler"])), e
            assert cid not in e["heiler"], "heilt sich selbst"
            c = g._combatant(cid)
            if e.get("blutet") and c:
                assert (c.get("status") or {}).get("out"), f"blutet, aber wach: {c['name']}"
    json.dumps(g.snapshot())
    for p in g.players:
        json.dumps(g.snapshot(True, p["id"]))


def schritt(g, rnd):
    spieler = [c for c in g.combatants if c.get("kind") == "player"] or [{"id": "x"}]
    cid = lambda: rnd.choice(spieler)["id"]
    T = rnd.choice
    a = T([
        lambda: {"type": "heilrunde_start"},
        lambda: {"type": "heilrunde_start"},
        lambda: {"type": "heilrunde_ende"},
        lambda: {"type": "heilrunde_goldene"},
        lambda: {"type": "heil_ko", "id": cid(), "erg": T(["patzer", "nein", "ja", "steig"])},
        lambda: {"type": "heil_ko", "id": cid(), "erg": T(["patzer", "nein", "ja", "steig"])},
        lambda: {"type": "heil_verletzung", "id": cid()},
        lambda: {"type": "heil_verletzung", "id": cid(), "text": "Auge"},
        lambda: {"type": "heil_wurf", "id": cid(), "heiler": cid(), "erg": T(["nein", "1", "2"])},
        lambda: {"type": "heil_wurf", "id": cid(), "heiler": cid(), "erg": T(["nein", "1", "2"])},
        lambda: {"type": "heil_wurf", "id": cid(), "heiler": cid(), "erg": T(["nein", "1", "2"])},
        lambda: {"type": "heil_rast"},
        lambda: {"type": "heil_rast_wurf", "id": cid(), "erg": T(["patzer", "nein", "1", "2"])},
        lambda: {"type": "heil_rast_wurf", "id": cid(), "erg": T(["patzer", "nein", "1", "2"])},
        lambda: {"type": "apply_hit", "id": cid(), "steigerungen": rnd.randint(0, 4)},
        lambda: {"type": "apply_heal", "id": cid()},
        lambda: {"type": "set_status", "id": cid(), "wounds": rnd.randint(0, 3)},
        lambda: {"type": "set_status", "id": cid(), "out": T([True, False])},
        lambda: {"type": "bench", "id": cid(), "benched": T([True, False])},
        lambda: {"type": "heal_players"},
        lambda: {"type": "end_combat"},
        lambda: {"type": "new_round", "runde": g.round},
        lambda: {"type": "set_statisten_ko", "wunde": rnd.randint(1, 4)},
        lambda: {"type": "roster_upsert", "id": T(g.roster)["id"], "name": T(g.roster)["name"],
                 "isWildCard": T([True, False])} if g.roster else {"type": "noop"},
        lambda: {"type": "verletzung_weg", "id": cid(),
                 "vid": T([v["id"] for c in g.combatants for v in c.get("verletzungen") or []] or ["x"])},
        lambda: {"type": "undo"},
        lambda: {"type": "undo"},
    ])()
    g.apply(a)
    return a


@pytest.mark.parametrize("seed", range(60))
def test_heilrunde_zufall(fresh_game, seed):
    rnd = random.Random(seed)
    g = neu(fresh_game)
    verlauf = []
    for _ in range(250):
        verlauf.append(schritt(g, rnd))
        try:
            inv(g)
        except AssertionError as f:
            raise AssertionError(f"{f}\nletzte Schritte: {verlauf[-8:]}") from None


def _runde(g):
    neu(g)
    ids = [c["id"] for c in g.combatants]
    g.apply({"type": "set_status", "id": ids[0], "wounds": 3, "out": True})
    g.apply({"type": "set_status", "id": ids[1], "wounds": 1})
    g.apply({"type": "heilrunde_start"})
    return ids


def test_verblutet_endet_mit_aufwachen(fresh_game):
    """Wird der Verblutende auf anderem Weg wach (🩹 Heilung), verschwindet
    „Verblutet" von seiner Karte."""
    g = fresh_game
    ids = _runde(g)
    g.apply({"type": "heil_ko", "id": ids[0], "erg": "nein"})
    assert g.heilrunde["e"][ids[0]]["blutet"]
    g.apply({"type": "apply_heal", "id": ids[0]})
    assert not g.heilrunde["e"][ids[0]]["blutet"]


def test_kein_verbluten_wenn_schon_wach(fresh_game):
    """K.O.-Probe nachgeholt, nachdem ein Heiler ihn geweckt hat: kein
    „Verblutet" mehr, die Verletzung kommt trotzdem."""
    g = fresh_game
    ids = _runde(g)
    g.apply({"type": "heil_wurf", "id": ids[0], "heiler": ids[1], "erg": "1"})
    g.apply({"type": "heil_ko", "id": ids[0], "erg": "nein"})
    e = g.heilrunde["e"][ids[0]]
    assert e["ko"] == "nein" and not e["blutet"]


def test_heiler_wie_auf_der_karte(fresh_game):
    """Kein Selbst-Heilen und kein K.O. als Heiler - die Karte bietet das
    nicht an, die Leitung nahm es trotzdem."""
    g = fresh_game
    ids = _runde(g)
    g.apply({"type": "heil_wurf", "id": ids[1], "heiler": ids[1], "erg": "1"})
    g.apply({"type": "heil_wurf", "id": ids[1], "heiler": ids[0], "erg": "1"})
    assert g.heilrunde["e"][ids[1]]["heiler"] == []
    assert g._combatant(ids[1])["status"]["wounds"] == 1
    g.apply({"type": "heil_wurf", "id": ids[1], "heiler": ids[2], "erg": "1"})
    assert g._combatant(ids[1])["status"]["wounds"] == 0
