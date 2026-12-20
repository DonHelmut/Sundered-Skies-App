"""Zufalls-Abläufe mit Sicherung zurückholen / Einspielen mitten im Abend
(Nachtlauf 1, 19.12.2026): SL- und Handy-Schritte wie in test_spieler_zufall,
dazwischen wird eine ältere oder verstümmelte Sicherung eingespielt (Charakter
fehlt, der gerade am Handy gespielt wird; Notizen/Kasse/Schiff aus früherem
Stand). Danach müssen die Grundregeln halten und jeder Handy-Stand JSON sein -
auch die Handy-Wege (Bogen, Notizen, Geld, Truhe), die nach dem Einspielen auf
einen Charakter zeigen, den es nicht mehr gibt."""
import asyncio
import copy
import json
import random

import pytest

from server import app as A

zufall = pytest.importorskip("tests.test_zufallsablaeufe")
handy = pytest.importorskip("tests.test_spieler_zufall")


def handy_extra(g, rnd, handys):
    """Handy-Wege mit dauerhaften Daten (landen in der Sicherung)."""
    ws, meta = rnd.choice(handys)
    T = rnd.choice
    cid = next((c.get("characterId") for c in g.combatants if c.get("playerId") == meta["playerId"]), None)
    a = T([
        {"type": "notizen_setzen", "eintraege": [{"id": f"n{rnd.randint(1, 4)}", "text": "Wirt lügt",
                                                  "thema": T(["nsc", "orte", "", None])}]},
        {"type": "gruppen_notiz", "op": "neu", "eintrag": {"id": f"g{rnd.randint(1, 9)}", "text": "Truhe"}},
        {"type": "gruppen_notiz", "op": "loeschen", "id": f"g{rnd.randint(1, 9)}"},
        {"type": "geld", "art": "kasse", "delta": rnd.randint(-30, 30)},
        {"type": "bogen_setzen", "id": cid, "bogen": {"attribute": {"geschick": T(["W6", "W12+1"])},
                                                       "notizen": "x"}},
        {"type": "talente_setzen", "id": cid, "talente": ["Flink"]},
    ])
    asyncio.run(A.handle_message(ws, meta, {"type": "gm_action", "action": a}))
    return a


def verstuemmeln(daten, rnd):
    d = copy.deepcopy(daten)
    if d.get("roster") and rnd.random() < 0.6:
        d["roster"] = rnd.sample(d["roster"], rnd.randint(1, len(d["roster"])))
    for k in ("gruppenNotizen", "gruppenkasse", "schiff", "karte", "settings", "encounters"):
        if rnd.random() < 0.2:
            d.pop(k, None)
    return d


@pytest.mark.parametrize("seed", range(12))
def test_sicherung_mitten_im_abend(fresh_game, monkeypatch, seed):
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "hub", A.Hub())
    g = zufall.neu(fresh_game)
    g.resume_available = False
    for r in list(g.roster):
        g.apply({"type": "add_from_roster", "id": r["id"]})
    g.apply({"type": "set_conditions_enabled", "on": True})
    handys = [(handy.WS(), {"role": "player", "playerId": p["id"], "name": p["name"],
                            "schl": g.schluessel_fuer(p, None)}) for p in g.players]
    rnd = random.Random(seed)
    random.seed(seed)
    staende = [copy.deepcopy(g.export_data())]
    verlauf = []
    for i in range(300):
        w = rnd.random()
        try:
            if w < 0.06:
                daten = verstuemmeln(rnd.choice(staende), rnd)
                g.import_data(daten)
                verlauf.append("Einspielen")
            elif w < 0.12:
                staende.append(copy.deepcopy(g.export_data()))
                verlauf.append("Sichern")
            elif w < 0.25:
                verlauf.append("Handy+ " + handy_extra(g, rnd, handys)["type"])
            elif w < 0.6:
                verlauf.append("SL " + zufall.schritt(g, rnd)["type"])
            else:
                m = handy.handy_schritt(g, rnd, handys)
                verlauf.append("Handy " + (m.get("action") or {}).get("type", m["type"]))
            zufall.inv(g, i)
            json.dumps(g.export_data())
            for _, m in handys:
                if m["playerId"]:
                    json.dumps(g.snapshot(True, m["playerId"]))
        except Exception as e:  # noqa: BLE001
            raise AssertionError(f"Schritt {i} nach {verlauf[-8:]}: {e!r}") from e
