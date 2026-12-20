"""Zufalls-Abläufe für Geld, Gruppenkasse und Fater-Steine (Nachtlauf 3,
20.12.2026): drei Handys bezahlen, legen ein, nehmen heraus, wechseln und
tippen dabei auch fremde, doppelte oder schon weggegebene Steine an; der SL
gibt und nimmt dazwischen, zwischendurch startet der Server neu. Nach jedem
Schritt muss gelten: jede Börse/Kasse hat genau so viele Steine, wie ihr
Stand Fater zählt, kein Stein liegt doppelt, und Spieler-Buchungen erzeugen
nichts; nur Bezahlen nimmt genau den Betrag (bzw. den angetippten Stein) weg."""
import random

import pytest

from server import game as gmod
from server import geld as G

WERT = {"funken": 1, "splitter": 100, "dreher": 10 ** 4, "schicksal": 10 ** 6}
CHARS = ("char_a", "char_b", "char_c")


def _konten(g):
    aus = {r["id"]: (G.stand(r.get("geld")), g._steine(r)) for r in g.roster}
    aus["gruppe"] = (g.gruppenkasse["stand"], g._steine(None))
    return aus


def _pruefen(g, ctx):
    ks, ids = _konten(g), []
    for k, (st, s) in ks.items():
        assert len(s) == st["fater"], (ctx, k, len(s), st["fater"])
        for a in G.ARTEN:
            assert 0 <= st[a] <= G.MAX_BESTAND, (ctx, k, a)
        ids += [x["id"] for x in s]
    assert len(ids) == len(set(ids)), (ctx, "Stein doppelt")
    return {"wert": sum(st[a] * w for st, _ in ks.values() for a, w in WERT.items()),
            "steine": sorted(ids)}


def _figuren(g):
    return {c["characterId"]: c["id"] for c in g.combatants if c.get("characterId") in CHARS}


def _spieler_aktion(rnd, alle_steine):
    was = rnd.choice(["bezahlen", "einlegen", "herausnehmen", "kasse_bezahlen", "wechseln", "wechseln"])
    if was == "wechseln":
        von, nach = rnd.sample(list(WERT), 2)
        return {"was": was, "von": von, "nach": nach, "anzahl": rnd.choice([1, 2, 3, 150]),
                "konto": rnd.choice(["", "gruppe"])}
    a = {"was": was, "art": rnd.choice(list(WERT) + ["fater", "fater"]),
         "anzahl": rnd.choice([1, 1, 2, 3, 50, 0, -1, "2", 2.5])}
    if a["art"] == "fater" and alle_steine and rnd.random() < 0.7:
        wahl = rnd.sample(alle_steine, min(len(alle_steine), rnd.choice([1, 1, 2])))
        if rnd.random() < 0.3:
            wahl = wahl + wahl[:1]          # gleicher Stein doppelt angetippt
        a["steine"] = wahl
    return a


@pytest.mark.parametrize("seed", range(12))
def test_geld_zufall(fresh_game, seed):
    rnd = random.Random(seed)
    g = fresh_game
    for cid in CHARS:
        g.apply({"type": "roster_upsert", "id": cid, "name": cid[-1].upper() + "ra", "isWildCard": True})
        g.register_player("P" + cid, cid, None)
    for cid in CHARS + ("gruppe",):
        for art, n in (("fater", 3), ("dreher", 5), ("splitter", 40), ("funken", 300)):
            g.apply({"type": "geld", "was": "geben", "ziele": [cid], "art": art, "anzahl": n, "wofuer": "Start"})
    vorher = _pruefen(g, "start")
    for schritt in range(400):
        ctx = (seed, schritt)
        r = rnd.random()
        if r < 0.12:
            # SL gibt/nimmt - danach ist eine neue Summe die Messlatte.
            art = rnd.choice(list(WERT) + ["fater"])
            ziele = rnd.sample(list(CHARS) + ["gruppe"], rnd.choice([1, 2]))
            a = {"type": "geld", "was": rnd.choice(["geben", "nehmen"]), "ziele": ziele,
                 "art": art, "anzahl": rnd.choice([1, 2])}
            if art == "fater" and a["was"] == "nehmen" and vorher["steine"] and rnd.random() < 0.5:
                a["steine"] = [rnd.choice(vorher["steine"])]
            g.apply(a)
            vorher = _pruefen(g, ctx + ("sl", a))
            continue
        if r < 0.15:
            # Server-Neustart: alles aus den Dateien neu laden.
            g = gmod.Game()
            g.load_session() if hasattr(g, "load_session") else None
            jetzt = _pruefen(g, ctx + ("neustart",))
            assert jetzt == vorher, ctx
            for cid in CHARS:
                if cid not in _figuren(g):
                    g.register_player("P" + cid, cid, None)
            continue
        fig = _figuren(g)
        cid = rnd.choice(CHARS)
        a = _spieler_aktion(rnd, vorher["steine"])
        ok = g.geld_spieler(fig[cid], a)
        jetzt = _pruefen(g, ctx + (cid, a))
        if ok and a["was"] in ("bezahlen", "kasse_bezahlen"):
            # Bezahlen gibt Geld aus der Runde - genau so viel, nicht mehr.
            n = int(a["anzahl"])
            if a["art"] == "fater":
                weg = set(vorher["steine"]) - set(jetzt["steine"])
                assert len(weg) == n and set(jetzt["steine"]) <= set(vorher["steine"]), (ctx, a)
                gewaehlt = set(a.get("steine") or [])
                assert gewaehlt <= weg or len(gewaehlt) > n, (ctx, a, "anderer Stein als angetippt")
                assert jetzt["wert"] == vorher["wert"], ctx
            else:
                assert jetzt == {"wert": vorher["wert"] - n * WERT[a["art"]], "steine": vorher["steine"]}, (ctx, a)
            vorher = jetzt
            continue
        assert jetzt == vorher, (ctx, cid, a, ok)
