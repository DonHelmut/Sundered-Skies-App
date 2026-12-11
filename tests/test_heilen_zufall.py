"""Zufalls-Abläufe rund um Wunden (Nachtlauf 3, 11.12.2026): Treffer,
Wegstecken, Erholen, Heilen-Runde mit K.O.-Probe/Verletzung/Rast, Pausieren,
Entfernen und ↶ wild durcheinander. Nichts darf werfen, Wunden bleiben im
erlaubten Bereich, jeder Stand lässt sich an alle Handys schicken.
Damals ohne Fund - bleibt als Wache für spätere Umbauten."""
import json
import random
from server.game import Game, max_wounds

def _spieler(g, name):
    g.apply({"type": "roster_upsert", "name": name, "isWildCard": True})
    p = g.register_player(name=name, character_id=g.roster[-1]["id"], existing_player_id=None)
    return p

def test_wunden_zufall(fresh_game):
    g = fresh_game
    ps = [_spieler(g, n) for n in ("Tessa", "Korgo", "Mira")]
    g.apply({"type": "add_npc", "name": "Pirat", "count": 2})
    g.apply({"type": "add_npc", "name": "Kapitän", "count": 1, "isWildCard": True})
    fehler = []
    for seed in range(40):
        rnd = random.Random(seed)
        for schritt in range(120):
            cs = g.combatants
            ids = [c["id"] for c in cs] + ["x"]
            pid = rnd.choice(ids)
            hid = rnd.choice(ids)
            a = rnd.choice([
                {"type": "new_round"}, {"type": "end_combat"}, {"type": "undo"},
                {"type": "apply_hit", "id": pid, "steigerungen": rnd.randint(0, 5)},
                {"type": "set_status", "id": pid, "wounds": rnd.randint(0, 4)},
                {"type": "set_status", "id": pid, "out": rnd.random() < .5},
                {"type": "set_status", "id": pid, "shaken": rnd.random() < .5},
                {"type": "set_status", "id": pid, "stunned": rnd.random() < .5},
                {"type": "bench", "id": pid, "on": rnd.random() < .5},
                {"type": "heilrunde_start"}, {"type": "heilrunde_ende"}, {"type": "heilrunde_goldene"},
                {"type": "heil_ko", "id": pid, "erg": rnd.choice(["patzer", "nein", "ja", "steig"])},
                {"type": "heil_verletzung", "id": pid},
                {"type": "heil_wurf", "id": pid, "heiler": hid, "erg": rnd.choice(["nein", "1", "2"])},
                {"type": "heil_rast"},
                {"type": "heil_rast_wurf", "id": pid, "erg": rnd.choice(["patzer", "nein", "1", "2"])},
                {"type": "recover", "id": pid, "benny": rnd.random() < .5},
                {"type": "wegstecken", "id": pid, "weg": rnd.randint(0, 3)},
                {"type": "heal_players"},
                {"type": "remove_combatant", "id": pid} if rnd.random() < .05 else {"type": "set_active", "id": pid},
                {"type": "release"},
            ])
            vorher = json.dumps(a)
            try:
                g.apply(a)
                for p in ps:
                    json.dumps(g.snapshot(fuer_spieler=True, player_id=p["id"]))
                json.dumps(g.snapshot())
            except Exception as e:
                import traceback
                fehler.append((seed, schritt, vorher, traceback.format_exc()[-800:]))
                break
            for c in g.combatants:
                st = c.get("status") or {}
                w = st.get("wounds", 0)
                if w < 0 or w > max_wounds(c, g.statisten_ko):
                    fehler.append((seed, schritt, vorher, f"wunden {w} {c['name']}"))
            hr = g.heilrunde
            if hr:
                for cid in hr["ids"]:
                    if cid not in hr["e"]:
                        fehler.append((seed, schritt, vorher, "hr e fehlt"))
        if len(fehler) > 5: break
    assert not fehler, fehler[:3]
