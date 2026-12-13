"""Rundgang Nachtlauf 1 (13.12.2026): Bennies, Nachrichten und Countdown mit
drei Handys - Benny über die echte Münze ausgeben, Bennies per Nachricht an
alle / an zwei geflüstert, Auffrischen, Zug-Uhr läuft ab während das Handy
offline ist, Countdown über mehrere Runden bis 0 und Kampfende."""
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


def _bennies(sl, cid):
    return sl.js("(i) => App.state.combatants.find(c => c.id === i).bennies", cid)


def test_bennies_nachrichten_countdown_uhr(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    ids = [_ich(h) for h in hs]
    pids = [h.js("App.myPlayerId") for h in hs]
    g({"type": "set_benny_start", "value": 2})
    g({"type": "benny_refresh"})
    assert [_bennies(sl, i) for i in ids] == [2, 2, 2]

    # Benny über die Münze ausgeben (Handy 1), Abfrage mit eigenem Dialog.
    hs[0].reiter("kampf")
    hs[0].locator("[data-act=benny-muenze]").first.click()
    hs[0].dialog_knopf("Ausgeben")
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).bennies === 1", ids[0])

    # +1 an alle per Nachricht, dann geflüstert an Handy 2+3 mit +2.
    g({"type": "message", "target": "all", "text": "Gut gespielt", "bennies": 1})
    assert [_bennies(sl, i) for i in ids] == [2, 3, 3]
    g({"type": "message", "target": pids[1:], "text": "Psst", "bennies": 2})
    assert [_bennies(sl, i) for i in ids] == [2, 5, 5]
    hs[0].warte_bis("() => !document.body.innerText.includes('Psst')", frist=3000)
    for h in hs[1:]:
        h.warte_bis("() => document.body.innerText.includes('Psst')", frist=8000)
        _weg(h)

    # Handy 3 hat 5, gibt 5× aus -> 0, sechster Versuch ändert nichts.
    for _ in range(6):
        hs[2].js("() => gmActionOrPlayer({type: 'request', kind: 'benny', detail: {delta: -1}})")
        hs[2].page.wait_for_timeout(150)
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).bennies === 0", ids[2])

    # Zug-Uhr 2 s, Tessa dran, Handy offline -> Zug endet trotzdem beim SL.
    g({"type": "set_timer", "seconds": 2})
    g({"type": "set_active", "id": ids[0]})
    if not sl.js("(i) => App.state.combatants.find(c => c.id === i).revealed", ids[0]):
        g({"type": "reveal", "id": ids[0]})
    hs[0].ctx.set_offline(True)
    g({"type": "release"})
    sl.warte_bis("(i) => App.state.activeId !== i || App.state.phase !== 'running'", ids[0], frist=8000)
    assert sl.js("(i) => App.state.combatants.find(c => c.id === i).done", ids[0])
    hs[0].ctx.set_offline(False)
    hs[0].reload(); hs[0].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _weg(hs[0])

    # Countdown 2 Runden: Pille an allen Handys, nach 2 neuen Runden 0, dann Kampfende weg.
    g({"type": "countdown_setzen", "text": "Schiff bricht", "runden": 2})
    for h in hs:
        h.warte_bis("() => !!document.querySelector('.cd-pille')", frist=8000)
    for _ in range(3):
        g({"type": "new_round", "runde": sl.state()["round"]})
    assert sl.state()["countdown"]["runden"] == 0
    for h in hs:
        h.warte_bis("() => !!document.querySelector('.cd-pille.null')", frist=8000)
        h.kein_waagrechtes_scrollen("Countdown 0")
    g({"type": "countdown_stellen", "delta": 5})
    assert sl.state()["countdown"]["runden"] == 5
    g({"type": "reset"})
    assert sl.state()["countdown"] is None
    for h in hs:
        h.warte_bis("() => !document.querySelector('.cd-pille')", frist=8000)

    # Bennies überleben Neu-Laden + Server-Neustart (am Charakter gemerkt).
    vorher = [_bennies(sl, i) for i in ids]
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    nachher = [sl.js("(p) => (App.state.combatants.find(c => c.playerId === p) || {}).bennies", p) for p in pids]
    assert nachher == vorher, (vorher, nachher)
    for h in hs:
        h.kein_waagrechtes_scrollen("nach Neustart")
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
