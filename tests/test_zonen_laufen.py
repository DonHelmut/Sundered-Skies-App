"""Nachtlauf 3, 15.12.2026 (Kampfzonen mit Handys): eine K.O. gegangene,
pausierte oder betäubte Figur zieht der Spieler nicht mehr selbst über die
Zonen. Vorher bot das Handy weiter „→ hierher" an, und der Server nahm es an."""
import pytest


def _kampf(g):
    r = g.charakter_anlegen("Korgo")
    g.register_player(name="Korgo", character_id=r["id"], existing_player_id=None)
    g.apply({"type": "add_npc", "name": "Pirat", "count": 1})
    g.apply({"type": "new_round", "runde": 0})
    return next(c for c in g.combatants if c["name"] == "Korgo")


@pytest.mark.parametrize("zustand", [{"out": True}, {"stunned": True}])
def test_ko_und_betaeubt_laufen_nicht(fresh_game, zustand):
    g = fresh_game
    k = _kampf(g)
    vorher = k["zone"]
    g.apply({"type": "set_status", "id": k["id"], **zustand})
    g.apply({"type": "move_zone", "id": k["id"], "dir": -1, "byPlayer": True})
    assert k["zone"] == vorher and not k.get("moved")


def test_pausiert_laeuft_nicht(fresh_game):
    g = fresh_game
    k = _kampf(g)
    vorher = k["zone"]
    g.apply({"type": "bench", "id": k["id"], "on": True})
    g.apply({"type": "move_zone", "id": k["id"], "dir": -1, "byPlayer": True})
    assert k["zone"] == vorher


def test_sl_setzt_weiter_frei_und_wach_laeuft(fresh_game):
    """Gegenprobe: der SL zieht auch K.O. Figuren weg, wache Spieler laufen."""
    g = fresh_game
    k = _kampf(g)
    vorher = k["zone"]
    g.apply({"type": "set_status", "id": k["id"], "out": True})
    g.apply({"type": "move_zone", "id": k["id"], "dir": 1})
    assert k["zone"] == vorher + 1
    g.apply({"type": "set_status", "id": k["id"], "out": False})
    g.apply({"type": "move_zone", "id": k["id"], "dir": -1, "byPlayer": True})
    assert k["zone"] == vorher and k["moved"]
