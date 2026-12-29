"""Rundgang Nachtlauf 1 (15.12.2026): die Neuheiten aus 2.0.68 mitten im Abend
mit drei Handys - 🃏 Joker-Lohn (Spieler-Joker verdeckt, Zug läuft vorbei,
Aufdecken, Abwarten in die nächste Runde, Handy offline, Server-Neustart, SL beendet den Zug vor dem Aufdecken),
⏳ Effekt-Plaketten über Runden, Zug-Leiste mit vielen gleichen Gegnern am
kleinen Handy.
Gefunden: Deckte ein Spieler seinen Joker nicht selbst auf und der SL beendete
den Zug, blieb die Karte für alle verdeckt und der Joker-Lohn fiel weg."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _c(sl, cid):
    return sl.js("(i) => App.state.combatants.find(c => c.id === i)", cid)


def _joker_fuer(g, sl, cid):
    for i in range(120):
        if (_c(sl, cid).get("card") or {}).get("suit") == "joker":
            return
        if i % 30 == 29:
            # Beide Joker in fremder Hand -> nie zu ziehen (wackelte selten).
            for c in sl.state()["combatants"]:
                if c["id"] != cid and (c.get("card") or {}).get("suit") == "joker":
                    g({"type": "redraw", "id": c["id"]})
        g({"type": "redraw", "id": cid})
    raise AssertionError("kein Joker gezogen")


def _bennies(sl, ids):
    return [_c(sl, i)["bennies"] for i in ids]


def test_joker_lohn_effekte_rundgang(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    ids = {c["name"]: c["id"] for c in sl.state()["combatants"]}
    tessa, korgo, naxor = ids["Tessa"], ids["Korgo"], ids["Naxor"]
    spieler = [tessa, korgo, naxor]
    g({"type": "set_timer", "seconds": 600})

    # 1) Tessa zieht den Joker, deckt NICHT auf: noch kein Lohn.
    _joker_fuer(g, sl, tessa)
    assert not _c(sl, tessa)["revealed"]
    vorher, sl_vorher = _bennies(sl, spieler), sl.state()["slBennies"]
    nr = (sl.state().get("jokerLohn") or {}).get("nr", 0)
    sl.page.wait_for_timeout(500)
    assert (sl.state().get("jokerLohn") or {}).get("nr", 0) == nr
    assert _bennies(sl, spieler) == vorher

    # Aufdecken über die echte Karte am Handy.
    hs[0].reiter("kampf")
    hs[0].warte_bis("() => !!document.querySelector('#bigcard [data-act=reveal-card]')", frist=8000)
    hs[0].locator("#bigcard [data-act=reveal-card]").click()
    sl.warte_bis("(n) => (App.state.jokerLohn || {}).nr === n + 1", nr, frist=8000)
    assert _bennies(sl, spieler) == [b + 1 for b in vorher]
    assert sl.state()["slBennies"] == sl_vorher              # Spieler-Joker: SL nichts (Regel)
    for h in hs[1:]:
        h.warte_bis("() => !!document.querySelector('.jl-hg')", frist=8000)
    hs[1].kein_waagrechtes_scrollen("Joker-Lohn-Münze")

    # Abwarten in die nächste Runde: zahlt nicht nochmal.
    g({"type": "hold", "id": tessa})
    stand = _bennies(sl, spieler)
    g({"type": "new_round", "runde": sl.state()["round"]})
    assert _c(sl, tessa)["card"]["suit"] == "joker"
    # Ein ZUFÄLLIGER neuer Joker der Runde darf zahlen - Tessas gehaltener nicht.
    jl = sl.state()["jokerLohn"]
    extra = jl["nr"] - (nr + 1)
    assert extra == 0 or jl["von"] != "Tessa", jl
    if not jl["spieler"]:
        extra = 0                      # Gegner-Joker zahlt nur dem SL
    assert _bennies(sl, spieler) == [b + extra for b in stand]
    g({"type": "intervene", "id": tessa})
    g({"type": "confirm_turn"})

    # 2) Korgo zieht den Joker, Handy geht offline, ist dran -> Server deckt auf.
    g({"type": "new_round", "runde": sl.state()["round"]})
    _joker_fuer(g, sl, korgo)
    hs1_id = hs[1].js("App.myPlayerId")
    nr = sl.state()["jokerLohn"]["nr"]
    stand = _bennies(sl, spieler)
    # Handy weg (Seite zu = Leitung zu; set_offline hält die offene Leitung).
    hs[1].goto("about:blank")
    sl.warte_bis("(i) => !App.state.players.find(p => p.id === i).connected", hs1_id, frist=10000)
    g({"type": "set_active", "id": korgo})
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).revealed", korgo, frist=10000)
    sl.warte_bis("(n) => App.state.jokerLohn.nr === n + 1", nr, frist=8000)
    assert _bennies(sl, spieler) == [b + 1 for b in stand]
    hs[1].goto(tisch.url)
    hs[1].warte_bis("(n) => App.state && App.state.jokerLohn && App.state.jokerLohn.nr === n + 1", nr, frist=15000)
    hs[1].warte_bis("(b) => App.state.combatants.find(c => c.playerId === App.myPlayerId).bennies === b",
                    stand[1] + 1, frist=8000)
    g({"type": "confirm_turn"})

    # 3) Naxor zieht den Joker verdeckt, Server-Neustart -> Fortsetzen -> Aufdecken zahlt genau einmal.
    _joker_fuer(g, sl, naxor)
    nr = sl.state()["jokerLohn"]["nr"]
    stand = _bennies(sl, spieler)
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
        _weg(h)
    assert _bennies(sl, spieler) == stand
    hs[2].reiter("kampf")
    hs[2].warte_bis("() => !!document.querySelector('#bigcard [data-act=reveal-card]')", frist=8000)
    hs[2].locator("#bigcard [data-act=reveal-card]").click()
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).revealed", naxor, frist=8000)
    sl.page.wait_for_timeout(500)
    assert _bennies(sl, spieler) == [b + 1 for b in stand]
    # Nach dem Neustart zählt der Lohn neu; jedes Handy zeigt ihn trotzdem.
    for h in (hs[0], hs[1]):
        h.warte_bis("() => !!document.querySelector('.jl-hg')", frist=8000)

    # 3b) Tessa zieht den Joker, tippt nie, der SL beendet ihren Zug: Karte liegt
    # danach offen, der Lohn kommt (vorher blieb sie verdeckt, Lohn fiel weg).
    g({"type": "new_round", "runde": sl.state()["round"]})
    _joker_fuer(g, sl, tessa)
    nr = sl.state()["jokerLohn"]["nr"]
    stand = _bennies(sl, spieler)
    g({"type": "set_active", "id": tessa})
    g({"type": "release"})
    g({"type": "confirm_turn"})
    sl.warte_bis("(n) => App.state.jokerLohn.nr === n + 1", nr, frist=8000)
    assert _c(sl, tessa)["revealed"]
    assert _bennies(sl, spieler) == [b + 1 for b in stand]
    hs[1].warte_bis("() => !!document.querySelector('.jl-hg')", frist=8000)

    # 4) Effekte über Runden + Zug-Leiste mit vielen gleichen Gegnern am kleinen Handy.
    g({"type": "effect_add", "id": korgo, "name": "Schutz", "runden": 2})
    g({"type": "effect_add", "id": korgo, "name": "Brennt", "runden": 1})
    g({"type": "effect_add", "id": korgo, "name": "Segen des Sturmgottes Vharun", "runden": 0})
    g({"type": "add_npc", "name": "Wolkenpirat der Sturmflotte", "count": 6})
    g({"type": "new_round", "runde": sl.state()["round"]})
    for h in hs:
        _weg(h); h.reiter("kampf"); h.page.wait_for_timeout(600)
        h.kein_waagrechtes_scrollen("viele Gegner + Effekte")
    hs[1].warte_bis("() => document.querySelectorAll('.kopf-zustand .ef-pl').length >= 2", frist=8000)
    for _ in range(3):
        g({"type": "new_round", "runde": sl.state()["round"]})
    eff = [e["name"] for e in (_c(sl, korgo).get("effekte") or [])]
    assert eff == ["Segen des Sturmgottes Vharun"], eff

    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
