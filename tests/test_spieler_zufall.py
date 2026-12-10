"""Zufalls-Abläufe MIT Handys (Nachtlauf 3, 10.12.2026): die SL-Schritte aus
test_zufallsablaeufe gemischt mit allem, was ein Handy über handle_message
schickt - eigenen Zug beenden, Aufdecken, Bewegen, Abwarten, Eingreifen,
Proben, Wegstecken, Uhr anhalten, Anfragen (Angriff, Erholen, Benny, Wunde),
Geld, Verlassen + gleich wieder Beitreten. Nach jedem Schritt die Grundregeln
von dort plus: eine Figur je Handy, Handy-Stand ist JSON. Vorher prüfte der
Zufall nur die SL-Seite; die Handy-Wege mit ihren eigenen Sperren (nur eigene
Figur, nur wenn dran) liefen nie gegen wilde Zustände."""
import asyncio
import json
import random

import pytest

from server import app as A

# Die SL-Schritte kommen aus dem Test von Nachtlauf 2 (PR #137) - fehlt er
# noch, wird übersprungen statt doppelt gepflegt.
zufall = pytest.importorskip("tests.test_zufallsablaeufe")


class WS:
    def __init__(self):
        self.sent = []

    async def send_json(self, d):
        self.sent.append(d)


def handy_schritt(g, rnd, handys):
    ws, meta = rnd.choice(handys)
    pid = meta["playerId"]
    own = next((c for c in g.combatants if c.get("playerId") == pid), None)
    oid = own["id"] if own else "x"
    T = rnd.choice
    ziel = T(g.combatants)["id"] if g.combatants else "x"
    a = T([
        {"type": "confirm_turn"}, {"type": "confirm_turn"},
        {"type": "reveal", "id": oid},
        {"type": "move_zone", "id": oid, "dir": T([-1, 1]), "run": T([True, False])},
        {"type": "hold", "id": oid}, {"type": "intervene", "id": oid},
        {"type": "probe_verpatzt"},
        {"type": "betaeubt_probe", "geschafft": T([True, False])},
        {"type": "wegstecken", "id": oid, "weg": rnd.randint(0, 3), "nein": T([True, False])},
        {"type": "timer_halt"},
        {"type": "request", "kind": "attack", "detail": {"targetId": ziel}, "label": "Angriff"},
        {"type": "request", "kind": "recover", "detail": {"benny": T([True, False])}},
        {"type": "request", "kind": "status", "detail": {"shaken": False}},
        {"type": "request", "kind": "benny", "detail": {"delta": -1}},
        {"type": "request", "kind": "status", "detail": {"woundsDelta": T([-1, 1])}},
        {"type": "geld", "art": "boerse", "delta": rnd.randint(-50, 50)},
    ])
    msg = {"type": "leave"} if rnd.random() < 0.03 else {"type": "gm_action", "action": a}
    asyncio.run(A.handle_message(ws, meta, msg))
    if msg["type"] == "leave":
        cid = next((r["id"] for r in g.roster if r["name"] == meta["name"]), None)
        meta["playerId"] = None
        asyncio.run(A.handle_message(ws, meta, {"type": "join", "name": meta["name"], "characterId": cid,
                                                "playerId": pid, "schluessel": meta["schl"]}))
        j = [m for m in ws.sent if m.get("type") == "joined"]
        if j:
            meta["playerId"], meta["schl"] = j[-1]["playerId"], j[-1]["schluessel"]
    return msg


@pytest.mark.parametrize("seed", range(16))
def test_zufallsablauf_mit_handys(fresh_game, monkeypatch, seed):
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "hub", A.Hub())
    g = zufall.neu(fresh_game)
    g.resume_available = False
    for r in list(g.roster):
        g.apply({"type": "add_from_roster", "id": r["id"]})
    g.apply({"type": "set_conditions_enabled", "on": True})
    handys = [(WS(), {"role": "player", "playerId": p["id"], "name": p["name"],
                      "schl": g.schluessel_fuer(p, None)}) for p in g.players]
    rnd = random.Random(seed)
    random.seed(seed)
    verlauf = []
    for i in range(300):
        if rnd.random() < 0.5:
            verlauf.append("SL " + zufall.schritt(g, rnd)["type"])
        else:
            m = handy_schritt(g, rnd, handys)
            verlauf.append("Handy " + (m.get("action") or {}).get("type", m["type"]))
        try:
            zufall.inv(g, i)
            pids = [c["playerId"] for c in g.combatants if c.get("playerId")]
            assert len(pids) == len(set(pids)), "zwei Figuren für ein Handy"
            for _, m in handys:
                if m["playerId"]:
                    json.dumps(g.snapshot(True, m["playerId"]))
        except AssertionError as e:
            raise AssertionError(f"Schritt {i} nach {verlauf[-8:]}: {e}") from None
