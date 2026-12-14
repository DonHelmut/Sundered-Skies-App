"""Nachtlauf 3 (14.12.2026): Dauer-Effekte („Schutz, 3 Runden") gehören zum
Kampf. Nach 🏁 Kampf beenden / Zurücksetzen standen sie weiter am Spieler und
liefen im nächsten Kampf noch volle Runden. Effekte ohne Ablauf bleiben."""
import pytest


def _tisch(g):
    g.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    g.apply({"type": "add_from_roster", "id": g.roster[-1]["id"]})
    held = g.combatants[-1]
    g.apply({"type": "add_npc", "name": "Ork", "count": 2})
    g.apply({"type": "new_round"})
    g.apply({"type": "effect_add", "id": held["id"], "name": "Schutz", "runden": 3})
    g.apply({"type": "effect_add", "id": held["id"], "name": "Verflucht", "runden": 0})
    return held


@pytest.mark.parametrize("aktion", ["end_combat", "reset", "clear_all"])
def test_effekt_mit_runden_endet_mit_dem_kampf(fresh_game, aktion):
    g = fresh_game
    held = _tisch(g)
    g.apply({"type": aktion})
    held = next(c for c in g.combatants if c["id"] == held["id"])
    assert [e["name"] for e in held["effekte"]] == ["Verflucht"]


def test_effekt_zaehlt_im_kampf_weiter_runter(fresh_game):
    g = fresh_game
    held = _tisch(g)
    for _ in range(3):
        g.apply({"type": "new_round"})
    assert [e["name"] for e in held["effekte"]] == ["Verflucht"]
    assert any("Schutz" in m["text"] for m in g.effekt_meldungen)
