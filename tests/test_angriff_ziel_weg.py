"""Nachtlauf 2, 12.12.2026: offene Angriffe, deren Ziel verschwindet, und
„Treffer" auf ein Ziel, das schon am Boden liegt."""
import pytest

from tests.test_abwarten_pausiert import _kampf


def _angriff(g, wer, ziel):
    g.apply({"type": "set_active", "id": wer["id"]})
    g.apply({"type": "release"})
    g.apply({"type": "request", "combatantId": wer["id"], "kind": "attack",
             "detail": {"targetId": ziel["id"]}, "label": "greift an"})
    assert any(r["kind"] == "attack" for r in g.requests)


def _figuren(g):
    flix = next(c for c in g.combatants if c["name"] == "Flix")
    orks = [c for c in g.combatants if c["name"].startswith("Ork")]
    return flix, orks


@pytest.mark.parametrize("weg", ["remove", "clear_defeated", "clear_all", "end_combat"])
def test_angriff_verschwindet_mit_dem_ziel(fresh_game, weg):
    g = _kampf(fresh_game)
    flix, orks = _figuren(g)
    _angriff(g, flix, orks[0])
    if weg == "remove":
        g.apply({"type": "remove_combatant", "id": orks[0]["id"]})
    elif weg == "clear_defeated":
        g.apply({"type": "apply_hit", "id": orks[0]["id"], "steigerungen": 4})
        g.apply({"type": "clear_defeated"})
    else:
        g.apply({"type": weg})
    assert not any(r["kind"] == "attack" for r in g.requests)


def test_andere_anfragen_bleiben(fresh_game):
    g = _kampf(fresh_game)
    flix, orks = _figuren(g)
    _angriff(g, flix, orks[0])
    g.apply({"type": "remove_combatant", "id": orks[1]["id"]})
    assert any(r["kind"] == "attack" for r in g.requests)


def test_treffer_auf_liegenden_ist_kein_daneben(fresh_game):
    g = _kampf(fresh_game)
    flix, orks = _figuren(g)
    _angriff(g, flix, orks[0])
    g.apply({"type": "apply_hit", "id": orks[0]["id"], "steigerungen": 4})
    rid = g.requests[-1]["id"]
    g.apply({"type": "resolve_attack", "id": rid, "ergebnis": "treffer", "steigerungen": 0})
    texte = [m["text"] for m in g.messages if m["target"] == flix["playerId"]]
    assert texte and "schon am Boden" in texte[-1] and "Daneben" not in texte[-1]
