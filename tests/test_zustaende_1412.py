"""Nachtlauf 1 (14.12.2026): Kampf-Zustände nach dem Kampf. Verwundbar und
Abgelenkt enden „am Ende des nächsten Zugs" - nach 🏁 Kampf beenden (auch
🌙 Abend beenden) gibt es keinen Zug mehr, also blieben sie samt Betäubt und
Am Boden stehen bis in den nächsten Kampf bzw. den nächsten Abend."""


def _held(g):
    r = g.charakter_anlegen("Korgo")
    g.register_player(name="Korgo", character_id=r["id"], existing_player_id=None)
    return g.combatants[0]


def test_kampf_beenden_raeumt_kampfzustaende_ab(fresh_game):
    g = fresh_game
    k = _held(g)
    g.apply({"type": "add_npc", "name": "Ork"})
    g.apply({"type": "new_round"})
    g.apply({"type": "set_status", "id": k["id"], "vulnerable": True, "distracted": True,
             "stunned": True, "prone": True, "shaken": True, "wounds": 1})
    g.apply({"type": "end_combat"})
    k = g._combatant(k["id"])
    st = k["status"]
    assert not (st["vulnerable"] or st["distracted"] or st["stunned"] or st["prone"])
    assert not st.get("bis") and not st["shaken"]
    assert st["wounds"] == 1                      # Wunden bleiben (Kalle 11.11.)


def test_neuer_kampf_beginnt_ohne_alte_zustaende(fresh_game):
    g = fresh_game
    k = _held(g)
    g.apply({"type": "new_round"})
    g.apply({"type": "set_status", "id": k["id"], "stunned": True})
    g.apply({"type": "end_combat"})
    g.apply({"type": "add_npc", "name": "Ork"})
    g.apply({"type": "new_round"})
    g.apply({"type": "set_active", "id": k["id"]})
    g.apply({"type": "release"})
    # Betäubt aus dem letzten Kampf hielte sonst die Uhr für eine
    # Konstitutions-Probe an.
    assert g.probe_wartet_id is None
