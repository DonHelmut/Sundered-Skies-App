"""Zufalls-Abläufe (Nachtlauf 2, 10.12.2026): lange Folgen GÜLTIGER
SL-Aktionen mit echten Figuren-IDs - Austeilen, Freigeben, Abwarten,
Eingreifen, Pausieren, Treffer, Heilen, Gruppen, Rückgängig ... Nach jedem
Schritt müssen die Grundregeln halten (keine Karte doppelt, Aktiver existiert
und hat eine Karte, Abwartende haben eine Karte, Stand ist JSON). Der
Müll-Eingaben-Fuzz (test_stabilitaet) prüft dagegen kaputte Werte.
Fand: Abwarten überlebte das Pausieren (Zug ohne Karte)."""
import json
import random

import pytest



def neu(g):
    for n in ["Tessa", "Korgo", "Naxor", "Svarnok", "Razgar", "Gast1", "Gast2"]:
        r = g.charakter_anlegen(n)
        g.register_player(name=n, character_id=r["id"], existing_player_id=None)
    return g


def inv(g, wo):
    ids = [c["id"] for c in g.combatants]
    assert len(ids) == len(set(ids)), "doppelte ids"
    if g.active_id: assert g.active_id in ids, f"activeId {g.active_id} fehlt"
    if g.probe_wartet_id: assert g.probe_wartet_id in ids, "probeWartet fehlt"
    karten = [k["id"] for k in g.deck + g.discard]
    eigene = [c["card"]["id"] for c in g.combatants if c.get("card") and not c.get("karteGeteilt")]
    alle = karten + eigene
    assert len(alle) == len(set(alle)), f"Karte doppelt {sorted(x for x in alle if alle.count(x)>1)[:5]}"
    for c in g.combatants:
        s = c.get("status") or {}
        assert 0 <= (s.get("wounds") or 0) <= 6, f"wunden {s}"
        assert (c.get("bennies") or 0) >= 0, f"bennies {c.get('bennies')}"
        if c.get("groupId"):
            assert any(x["id"] == c["groupId"] for x in g.groups), "Gruppe fehlt"
    json.dumps(g.snapshot())
    for p in g.players: json.dumps(g.snapshot(True, p["id"]))
    # Läuft ein Zug, hat der Aktive eine Karte und ist nicht pausiert - außer
    # der SL hat ihn eigens angetippt (set_active, Korrektur von Hand).
    if g.phase == "running":
        assert g.active_id, "running ohne activeId"
        a = g._combatant(g.active_id)
        if g.round > 0 and getattr(g, "_fz_manuell", None) != g.active_id:
            assert not a.get("benched"), "aktiv aber pausiert"
            assert a.get("card"), "aktiv ohne Karte"
    for c in g.combatants:
        if c.get("held"): assert c.get("card"), f"held ohne Karte {c['name']}"
        # Pausierte halten keine Karte (Nachtlauf 19.12.2026: „Neu ziehen"
        # gab einer pausierten Figur eine, die dann im Stapel fehlte).
        if c.get("benched"): assert not c.get("card"), f"pausiert mit Karte {c['name']}"
    for r in g.requests:
        assert r.get("combatantId") in ids, f"Anfrage von weg {r.get('kind')}"
    for c in g.combatants:
        w = c.get("wegstecken")
        if w: assert (c.get("status") or {}).get("wounds",0) > 0 or (c.get("status") or {}).get("out") or (c.get("status") or {}).get("shaken"), f"wegstecken ohne Schaden {w}"
    for e in (g.heilrunde or {}).get("eintraege", []) if isinstance(g.heilrunde, dict) else []:
        assert e.get("id") in ids, "Heil-Eintrag für weg"

def schritt(g, rnd):
    cs = g.combatants
    cid = lambda: rnd.choice(cs)["id"] if cs else "x"
    T = rnd.choice
    a = T([
      lambda: {"type":"add_npc","name":T(["Ork","Pirat","Möwe"]),"count":rnd.randint(1,4)},
      lambda: {"type":"add_npc","name":"Kapitän","count":1,"isWildCard":True},
      lambda: {"type":"new_round","runde":g.round},
      lambda: {"type":"new_round","runde":g.round},
      lambda: {"type":"deal_current"},
      lambda: {"type":"redraw","id":cid()},
      lambda: {"type":"release"},
      lambda: {"type":"release"},
      lambda: {"type":"confirm_turn"},
      lambda: {"type":"confirm_turn"},
      lambda: {"type":"confirm_turn","fuer":g.active_id},
      lambda: {"type":"timeout"},
      lambda: {"type":"set_active","id":cid()},
      lambda: {"type":"hold","id":cid()},
      lambda: {"type":"intervene","id":cid()},
      lambda: {"type":"apply_hit","id":cid(),"steigerungen":rnd.randint(0,4)},
      lambda: {"type":"apply_heal","id":cid(),"wounds":rnd.randint(1,3)},
      lambda: {"type":"recover","id":cid()},
      lambda: {"type":"set_status","id":cid(),T(["shaken","wounds","out","stunned","vulnerable","distracted","bound","entangled"]):T([True,False,1,2,3,4])},
      lambda: {"type":"betaeubt_probe","id":cid(),"geschafft":T([True,False])},
      lambda: {"type":"probe_verpatzt"},
      lambda: {"type":"wegstecken","id":cid(),"weg":rnd.randint(0,3)},
      lambda: {"type":"bench","id":cid()},
      lambda: {"type":"unbench_all"},
      lambda: {"type":"remove_combatant","id":cid()},
      lambda: {"type":"clear_defeated"},
      lambda: {"type":"end_combat"},
      lambda: {"type":"reset"},
      lambda: {"type":"reshuffle"},
      lambda: {"type":"undo"},
      lambda: {"type":"undo"},
      lambda: {"type":"benny_adjust","id":cid(),"delta":T([-1,1])},
      lambda: {"type":"move_zone","id":cid(),"dir":T([-1,1])},
      lambda: {"type":"set_zone","id":cid(),"zone":rnd.randint(0,4)},
      lambda: {"type":"group_create","name":"G"},
      lambda: {"type":"group_assign","id":cid(),"group":T(g.groups)["id"] if g.groups else None},
      lambda: {"type":"group_delete","id":T(g.groups)["id"] if g.groups else "x"},
      lambda: {"type":"countdown_setzen","runden":rnd.randint(1,3),"text":"Bombe"},
      lambda: {"type":"countdown_weg"},
      lambda: {"type":"heal_players"},
      lambda: {"type":"heilrunde_start"},
      lambda: {"type":"heilrunde_ende"},
      lambda: {"type":"heil_ko","id":cid()},
      lambda: {"type":"heil_wurf","id":cid(),"heiler":cid(),"erg":T(["nein","1","2"])},
      lambda: {"type":"set_timer","seconds":T([0,10,60])},
      lambda: {"type":"set_auto_release","on":T([True,False])},
      lambda: {"type":"effect_add","id":cid(),"name":"Brennt","runden":rnd.randint(0,3)},
      lambda: {"type":"edit_combatant","id":cid(),"name":"Neu","isWildCard":T([True,False])},
      lambda: {"type":"request","combatantId":cid(),"kind":"attack","detail":{"targetId":cid()},"label":"x"},
      lambda: {"type":"request","combatantId":cid(),"kind":T(["benny","status","recover"]),"detail":T([{"delta":-1},{"woundsDelta":1},{"shaken":False}]),"label":"x"},
      lambda: {"type":"resolve_attack","id":T(g.requests)["id"] if g.requests else "x","ergebnis":T(["treffer","daneben","kein_schaden"]),"steigerungen":rnd.randint(0,3),"zugEnde":T([True,False])},
      lambda: {"type":"resolve_request","id":T(g.requests)["id"] if g.requests else "x","ok":T([True,False])},
      lambda: {"type":"probe_verpatzt","id":cid()},
      lambda: {"type":"set_conditions_enabled","on":True},
      lambda: {"type":"set_statisten_ko","on":T([True,False])},
      lambda: {"type":"group_move","id":T(g.groups)["id"] if g.groups else "x","dir":T([-1,1])},
      lambda: {"type":"set_zone_many","ids":[cid(),cid()],"zone":rnd.randint(0,4)},
      lambda: {"type":"add_from_roster","id":T(g.roster)["id"]},
      lambda: {"type":"npc_verstaerkung","id":cid(),"count":2},
    ])()
    g.apply(a)
    if a["type"] == "set_active": g._fz_manuell = a["id"]
    return a



@pytest.mark.parametrize("seed", range(12))
def test_zufallsablauf(fresh_game, seed):
    rnd = random.Random(seed)
    random.seed(seed)
    g = neu(fresh_game)
    for r in list(g.roster):
        g.apply({"type": "add_from_roster", "id": r["id"]})
    verlauf = []
    for i in range(250):
        a = schritt(g, rnd)
        verlauf.append(a["type"])
        try:
            inv(g, i)
        except AssertionError as e:
            raise AssertionError(f"Schritt {i} nach {verlauf[-6:]}: {e}") from None


def test_neu_ziehen_bei_pausierter_figur_gibt_keine_karte():
    from server.game import Game
    g = neu(Game())
    g.apply({"type": "new_round", "runde": g.round})
    c = g.combatants[0]
    g.apply({"type": "bench", "id": c["id"], "on": True})
    vorher = len(g.deck)
    g.apply({"type": "redraw", "id": c["id"]})
    assert not c.get("card") and len(g.deck) == vorher
    inv(g, "redraw pausiert")
