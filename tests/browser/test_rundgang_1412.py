"""Rundgang Nachtlauf 1 (14.12.2026): Zustände mit zwei Handys - Verwundbar
läuft mit dem eigenen Zug ab, Betäubt + Angeschlagen zugleich (erst Probe,
dann Uhr), Betäubt „nicht geschafft" beendet den Zug, Server-Neustart mit
laufendem „bis Zugende", Kampf beenden räumt die Zustände ab (vorher standen
sie bis in den nächsten Kampf/Abend)."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _st(sl, cid):
    return sl.js("(i) => App.state.combatants.find(c => c.id === i).status", cid)


def _zug(g, sl, cid):
    if not sl.js("(i) => App.state.combatants.find(c => c.id === i).revealed", cid):
        g({"type": "reveal", "id": cid})
    g({"type": "set_active", "id": cid})
    g({"type": "release"})


def test_zustaende_rundgang(tisch, server):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    for h in hs: _weg(h)
    ids = {c["name"]: c["id"] for c in sl.state()["combatants"]}
    tessa, korgo = ids["Tessa"], ids["Korgo"]
    g({"type": "set_timer", "seconds": 600})

    # Verwundbar im fremden Zug -> hält bis Ende von Tessas nächstem Zug.
    _zug(g, sl, korgo)
    g({"type": "set_status", "id": tessa, "vulnerable": True, "prone": True})
    hs[0].warte_bis("() => !!document.querySelector('.zs-ablauf')", frist=8000)
    g({"type": "confirm_turn"})
    assert _st(sl, tessa)["vulnerable"]
    _zug(g, sl, tessa)
    hs[0].page.wait_for_timeout(2500); _weg(hs[0])
    hs[0].kein_waagrechtes_scrollen("Tessa dran, verwundbar + am Boden")
    g({"type": "confirm_turn"})
    hs[0].warte_bis("() => !document.querySelector('.zs-ablauf')", frist=8000)
    assert _st(sl, tessa)["prone"]                 # Am Boden läuft nicht ab

    # Betäubt + Angeschlagen zugleich: Uhr wartet, bis beides entschieden ist.
    g({"type": "set_status", "id": korgo, "stunned": True, "shaken": True})
    _zug(g, sl, korgo)
    hs[1].warte_bis("() => !!document.querySelector('[data-act=betaeubt-probe]')", frist=8000)
    assert sl.state()["timerEndsAt"] is None
    hs[1].page.wait_for_timeout(2500); _weg(hs[1])
    hs[1].kein_waagrechtes_scrollen("Betäubt + Angeschlagen")
    hs[1].klick("[data-act=betaeubt-probe][data-geschafft=\"1\"]")
    sl.warte_bis("(i) => !App.state.combatants.find(c => c.id === i).status.stunned", korgo)
    assert _st(sl, korgo)["vulnerable"] and _st(sl, korgo)["shaken"]
    assert sl.state()["timerEndsAt"] is None        # Erholung noch offen
    g({"type": "set_status", "id": korgo, "shaken": False})
    sl.warte_bis("() => App.state.timerEndsAt !== null")
    g({"type": "confirm_turn"})
    assert _st(sl, korgo)["vulnerable"]            # bis Ende des NÄCHSTEN Zugs

    # Betäubt, nicht geschafft -> Zug vorbei, bleibt betäubt.
    g({"type": "set_status", "id": tessa, "stunned": True})
    _zug(g, sl, tessa)
    hs[0].warte_bis("() => !!document.querySelector('[data-act=betaeubt-probe][data-geschafft=\"0\"]')", frist=8000)
    hs[0].page.wait_for_timeout(2500); _weg(hs[0])
    hs[0].klick("[data-act=betaeubt-probe][data-geschafft=\"0\"]")
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).done", tessa)
    assert _st(sl, tessa)["stunned"]

    # Neustart mitten drin: „bis Zugende" überlebt Fortsetzen.
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    assert sl.state()["hasSavedSession"]
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
        _weg(h)
    assert _st(sl, korgo)["vulnerable"] and _st(sl, korgo)["bis"]
    _zug(g, sl, korgo)
    g({"type": "confirm_turn"})
    assert not _st(sl, korgo)["vulnerable"]

    # Kampf beenden: nichts bleibt hängen, neuer Kampf beginnt sauber.
    g({"type": "set_status", "id": korgo, "distracted": True, "shaken": True, "wounds": 1})
    g({"type": "end_combat"})
    for h in hs:
        h.warte_bis("() => !document.querySelector('.zs-ablauf, .zs-betaeubt')", frist=8000)
    for cid in (tessa, korgo):
        st = _st(sl, cid)
        assert not any(st[k] for k in ("vulnerable", "distracted", "stunned", "prone", "shaken")), st
    assert _st(sl, korgo)["wounds"] == 1
    g({"type": "add_npc", "name": "Ork"})
    g({"type": "new_round", "runde": sl.state()["round"]})
    _zug(g, sl, tessa)
    sl.warte_bis("() => App.state.timerEndsAt !== null")
    hs[0].warte_bis("() => !document.querySelector('[data-act=betaeubt-probe]')", frist=5000)

    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
