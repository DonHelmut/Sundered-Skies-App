"""Zufalls-Abläufe Gruppen + Gruppenkarte + Zonen (Nachtlauf 3, 12.12.2026).
test_zufallsablaeufe schickte group_delete/group_move mit falschem Schlüssel
(„id" statt „group") - Gruppen wurden dort nie aufgelöst oder bewegt, und die
Gruppenkarte (gleiche Statisten teilen EINE Karte) war nie an. Hier: Horden
von Orks/Piraten mit Gruppenkarte, SL-Gruppen anlegen/auflösen/ziehen,
Strg-Auswahl, Pausieren, Entfernen, Neu ziehen, Rückgängig. Zusätzlich zu den
Grundregeln: keine Karte liegt gleichzeitig im Stapel und vor einer Figur
(auch nicht als Gruppen-Kopie), Gruppen-Kopien haben ihr Original am Tisch."""
import random

import pytest

from test_zufallsablaeufe import inv, neu


def inv_gruppen(g):
    inv(g, 0)
    stapel = {k["id"] for k in g.deck + g.discard}
    for c in g.combatants:
        k = c.get("card")
        if not k:
            continue
        assert k["id"] not in stapel, f"{c['name']}: Karte {k['id']} liegt auch im Stapel"
        if c.get("karteGeteilt"):
            assert any(x.get("card") and x["card"]["id"] == k["id"] and not x.get("karteGeteilt")
                       for x in g.combatants), f"{c['name']}: Gruppen-Kopie ohne Original"
    zonen = {c.get("zone") for c in g.combatants}
    assert all(z is None or 0 <= z <= 4 for z in zonen), zonen


def schritt(g, rnd):
    cs = g.combatants
    cid = lambda: rnd.choice(cs)["id"] if cs else "x"
    T = rnd.choice
    gid = lambda: T(g.groups)["id"] if g.groups else "x"
    a = T([
        lambda: {"type": "add_npc", "name": T(["Ork", "Pirat"]), "count": rnd.randint(1, 4)},
        lambda: {"type": "add_npc", "name": "Wolf", "count": 2, "ally": True},
        lambda: {"type": "new_round", "runde": g.round},
        lambda: {"type": "new_round", "runde": g.round},
        lambda: {"type": "deal_current"},
        lambda: {"type": "redraw", "id": cid()},
        lambda: {"type": "release"},
        lambda: {"type": "confirm_turn"},
        lambda: {"type": "confirm_turn"},
        lambda: {"type": "hold", "id": cid()},
        lambda: {"type": "intervene", "id": cid()},
        lambda: {"type": "apply_hit", "id": cid(), "steigerungen": rnd.randint(0, 3)},
        lambda: {"type": "bench", "id": cid(), "on": T([True, False])},
        lambda: {"type": "unbench_all"},
        lambda: {"type": "remove_combatant", "id": cid()},
        lambda: {"type": "clear_defeated"},
        lambda: {"type": "undo"},
        lambda: {"type": "reshuffle"},
        lambda: {"type": "set_kampfhilfe", "name": "gruppenKarte", "on": T([True, True, False])},
        lambda: {"type": "group_create", "name": "G", "ids": [cid() for _ in range(rnd.randint(0, 3))]},
        lambda: {"type": "group_assign", "id": cid(), "group": T([gid(), None])},
        lambda: {"type": "group_assign_many", "ids": [cid(), cid()], "group": T([gid(), None])},
        lambda: {"type": "group_delete", "group": gid()},
        lambda: {"type": "group_rename", "group": gid(), "name": "Neu"},
        lambda: {"type": "group_move", "group": gid(), "zone": rnd.randint(0, 4)},
        lambda: {"type": "set_zone_many", "ids": [cid(), cid(), cid()], "zone": rnd.randint(0, 4)},
        lambda: {"type": "set_zone", "id": cid(), "zone": rnd.randint(0, 4)},
        lambda: {"type": "move_zone", "id": cid(), "dir": T([-1, 1]), "run": T([True, False])},
        lambda: {"type": "edit_combatant", "id": cid(), "name": T(["Ork 9", "Pirat 2", "Boss"])},
        lambda: {"type": "npc_verstaerkung", "id": cid(), "count": 2},
        lambda: {"type": "end_combat"},
    ])()
    g.apply(a)
    if a["type"] == "set_active":
        g._fz_manuell = a["id"]
    return a


@pytest.mark.parametrize("seed", range(int(__import__("os").environ.get("FZ_SEEDS", 30))))
def test_gruppen_zufall(fresh_game, seed):
    rnd = random.Random(seed)
    random.seed(seed)
    g = neu(fresh_game)
    for r in list(g.roster)[:3]:
        g.apply({"type": "add_from_roster", "id": r["id"]})
    g.apply({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    g.apply({"type": "add_npc", "name": "Ork", "count": 5})
    verlauf = []
    for i in range(250):
        a = schritt(g, rnd)
        verlauf.append(a["type"])
        try:
            inv_gruppen(g)
        except AssertionError as e:
            raise AssertionError(f"Schritt {i} nach {verlauf[-6:]}: {e}") from None


def _orks(g, n=3):
    g.apply({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    g.apply({"type": "add_npc", "name": "Ork", "count": n})
    g.apply({"type": "new_round", "runde": g.round})
    return [c for c in g.combatants if c["name"].startswith("Ork")]


def test_erster_ork_pausiert_kopie_uebernimmt_karte(fresh_game):
    """Gefunden: „Ork 1" (trägt die Gruppenkarte) pausiert oder entfernt ->
    Karte lag im Ablagestapel UND vor Ork 2/3. Jetzt übernimmt Ork 2 sie."""
    g = fresh_game
    orks = _orks(g)
    erster = next(c for c in orks if not c.get("karteGeteilt"))
    karte = erster["card"]["id"]
    g.apply({"type": "bench", "id": erster["id"], "on": True})
    assert karte not in {k["id"] for k in g.deck + g.discard}
    rest = [c for c in g.combatants if c["name"].startswith("Ork") and not c.get("benched")]
    assert all(c["card"]["id"] == karte for c in rest)
    assert sum(not c.get("karteGeteilt") for c in rest) == 1
    neuer = next(c for c in rest if not c.get("karteGeteilt"))
    g.apply({"type": "remove_combatant", "id": neuer["id"]})
    letzter = [c for c in g.combatants if c["name"].startswith("Ork") and not c.get("benched")]
    assert len(letzter) == 1 and not letzter[0]["karteGeteilt"]
    g.apply({"type": "remove_combatant", "id": letzter[0]["id"]})
    assert karte in {k["id"] for k in g.discard}
    inv_gruppen(g)


def test_alle_pausiert_austeilen_keiner_ohne_karte_dran(fresh_game):
    """Gefunden: alle pausiert, „Austeilen", „Alle zurück", Freigeben -> ein
    Spieler war ohne Karte am Zug."""
    g = neu(fresh_game)
    for r in list(g.roster)[:2]:
        g.apply({"type": "add_from_roster", "id": r["id"]})
    g.apply({"type": "new_round", "runde": g.round})
    for c in list(g.combatants):
        g.apply({"type": "bench", "id": c["id"], "on": True})
    g.apply({"type": "deal_current"})
    assert g.active_id is None
    g.apply({"type": "unbench_all"})
    g.apply({"type": "release"})
    assert g.phase != "running" or g._combatant(g.active_id).get("card")
