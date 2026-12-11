"""Rundgang Nachtlauf 2 (11.12.2026): Abwarten/Eingreifen am Handy mit
K.O., Pausieren, offline/neu laden; Betäubt-Probe nach dem Eingreifen.
Gefunden: K.O. oder pausiert während des Abwartens -> Handy bot weiter
„Jetzt eingreifen!" an, und der Tipp gab der Figur einen Zug."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _ich(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")


def _abwarten_am_handy(tisch, sl, h, cid):
    tisch.gm({"type": "set_active", "id": cid})
    tisch.gm({"type": "release"})
    if not h.js("(i) => App.state.combatants.find(c => c.id === i).revealed", cid):
        tisch.gm({"type": "reveal", "id": cid})
    k = h.locator("[data-act=hold]")
    k.first.wait_for(timeout=10000); h.page.wait_for_timeout(500)
    k.first.click()
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).held", cid)


def test_abwarten_ko_pausiert_offline_betaeubt(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    ids = [_ich(h) for h in hs]
    for h, i in zip(hs, ids):
        _abwarten_am_handy(tisch, sl, h, i)
    for h in hs:
        h.locator("[data-act=intervene]").first.wait_for(timeout=10000)
    # K.O. beim Abwarten -> kein Eingreifen mehr.
    g({"type": "apply_hit", "id": ids[0], "steigerungen": 4})
    hs[0].warte_bis("() => !document.querySelector('[data-act=intervene]')", frist=10000)
    # Pausiert beim Abwarten -> ebenso.
    g({"type": "bench", "id": ids[1], "on": True})
    hs[1].warte_bis("() => !document.querySelector('[data-act=intervene]')", frist=10000)
    # Handy 3: offline, SL macht es betäubt, wieder online, neu laden, eingreifen.
    hs[2].ctx.set_offline(True); hs[2].page.wait_for_timeout(2000)
    g({"type": "set_status", "id": ids[2], "stunned": True})
    hs[2].ctx.set_offline(False)
    hs[2].reload(); hs[2].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _weg(hs[2])
    k = hs[2].locator("[data-act=intervene]")
    k.first.wait_for(timeout=15000); hs[2].page.wait_for_timeout(500); k.first.click()
    sl.warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", ids[2])
    p = hs[2].locator(".daumen-leiste [data-act=betaeubt-probe][data-geschafft='1']")
    p.wait_for(timeout=10000); hs[2].page.wait_for_timeout(750); p.click()
    sl.warte_bis("(i) => { const c = App.state.combatants.find(c => c.id === i);"
                 " return !c.status.stunned && c.status.vulnerable; }", ids[2])
    # Neue Runde: K.O./Pausierte kriegen nichts, Handys ohne Fehler.
    g({"type": "new_round"})
    st = sl.state()
    assert st["activeId"] not in ids[:2]
    for h in hs:
        h.page.wait_for_timeout(300)
        h.kein_waagrechtes_scrollen("nach Abwarten")
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
