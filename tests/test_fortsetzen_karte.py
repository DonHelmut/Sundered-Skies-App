"""Fortsetzen-Karte: Kurzinhalt der wartenden Sitzung im Snapshot."""
from server import game as game_mod


def test_gespeicherte_sitzung_info(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    fresh_game.register_player("Stefan", char, None)
    fresh_game.apply({"type": "bestiary_upsert", "name": "Ork", "isWildCard": False})
    fresh_game.apply({"type": "add_npc_from_bestiary", "id": fresh_game.bestiary[-1]["id"], "count": 2})
    assert fresh_game.snapshot().get("savedInfo") is None      # nichts wartet
    fresh_game.apply({"type": "new_round"})
    neu = game_mod.Game()
    info = neu.snapshot()["savedInfo"]
    assert info["runde"] == 1 and info["gegner"] == 2 and "Tessa" in info["helden"]
    assert info["zeit"] > 0
    neu.discard_saved_session()
    assert neu.snapshot()["savedInfo"] is None
