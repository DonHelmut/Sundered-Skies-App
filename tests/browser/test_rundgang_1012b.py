"""Nachtlauf 2, 10.12.2026: voller Tisch mit 7 Handys (5 Spieler + 2 Gäste)
am kleinen Laptop (1366×768). Abwarten/Eingreifen vom Handy, über den
Rundenwechsel, ein Abwartender wird pausiert und zurückgeholt, ein Gast
verlässt mitten im eigenen Zug. Nach jedem Schritt: alle Handys synchron,
nichts seitwärts zu wischen, kein JS-Fehler, kein Fehler im Server-Log."""
from test_spielabend import sync, tipp

NAMEN = [("Flix", "iphone"), ("Korgo", "klein"), ("Naxor", "se"), ("Svarnok", "gross"),
         ("Razgar von Jendrichingen", "klein"), ("Gast Ida", "se"), ("Gast Bo", "tablet")]


def _ich(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")


def _aufdecken_alle(hs):
    for h in hs:
        k = h.page.locator("[data-act=daumen-aufdecken]")
        if k.count():
            h.page.wait_for_timeout(750)
            try:
                k.first.click(timeout=3000)
            except Exception:  # noqa: BLE001 - schon von selbst aufgedeckt
                pass


def _freigeben(sl):
    """Gegner gibt der SL-Laptop teils selbst frei (Auto-Freigabe) - dann ist
    der Knopf schon wieder weg, bevor der Test ihn drückt."""
    sl.warte_bis("() => App.state.phase === 'running' || !!document.querySelector('[data-act=release]')")
    if sl.state()["phase"] != "running":
        tipp(sl, "[data-act=release]")
    sl.warte_bis("() => App.state.phase === 'running'")


def _breite_ok(sl, hs, wo):
    sl.kein_waagrechtes_scrollen(wo)
    for h in hs:
        h.kein_waagrechtes_scrollen(wo)


def test_sieben_handys_abwarten_pausieren_verlassen(tisch, server):
    sl = tisch.sl(1366, 768)
    hs = [tisch.handy(n, g) for n, g in NAMEN]
    by = {h.js("App.myPlayerId"): h for h in hs}
    g = tisch.gm
    g({"type": "set_timer", "seconds": 120})
    g({"type": "add_npc", "name": "Himmelspirat", "count": 4})
    g({"type": "add_npc", "name": "Kapitän Rauch", "count": 1, "isWildCard": True})
    g({"type": "add_npc", "name": "Möwe", "count": 1})
    tipp(sl, "[data-act=new-round]")
    sl.warte_bis("() => App.state.round === 1")
    sync(sl, hs, "Runde 1")
    _aufdecken_alle(hs)
    sl.page.wait_for_timeout(1500)
    _breite_ok(sl, hs, "Runde 1 aufgedeckt")
    # Zug-Leiste beim SL: alle 13 Figuren, keine ragt aus dem Fenster.
    sl.warte_bis("() => document.querySelectorAll('#zugleiste .zl-z').length >= 13", frist=8000)

    # Bis zum ersten Spieler weiterspielen, der wartet ab (vom Handy).
    abwarter = None
    for _ in range(14):
        st = sl.state()
        a = st["activeId"]
        c = next(x for x in st["combatants"] if x["id"] == a)
        if st["phase"] != "running":
            _freigeben(sl)
        h = by.get(c.get("playerId"))
        if h:
            h.warte_bis("() => !!document.querySelector('[data-act=hold]')", frist=8000)
            tipp(h, "[data-act=hold]")
            sl.warte_bis("(id) => App.state.combatants.find(c => c.id === id).held", a)
            abwarter = (h, a)
            break
        g({"type": "confirm_turn", "fuer": a})
        sl.warte_bis("(id) => App.state.activeId !== id || App.state.phase !== 'running'", a)
    assert abwarter, "kein Spieler kam dran"
    h_ab, id_ab = abwarter
    sync(sl, hs, "nach Abwarten")
    # Eingreifen-Knopf am Handy des Abwartenden, auch wenn ein anderer dran ist.
    h_ab.locator("[data-act=intervene]").wait_for(timeout=8000)

    # SL pausiert den Abwartenden und holt ihn zurück: kein „Eingreifen" mehr
    # ohne Karte (Fund Zufalls-Abläufe 10.12.2026).
    g({"type": "bench", "id": id_ab, "on": True})
    g({"type": "unbench_all"})
    sl.warte_bis("(id) => { const c = App.state.combatants.find(c => c.id === id); return !c.benched && !c.held && !c.card; }", id_ab)
    h_ab.warte_bis("() => !document.querySelector('[data-act=intervene]')", frist=8000)
    h_ab.js("(id) => gmAction({type: 'intervene', id})", id_ab)
    sl.page.wait_for_timeout(600)
    assert sl.state()["activeId"] != id_ab
    _breite_ok(sl, hs, "nach Pausieren")

    # Ein Gast verlässt mitten im eigenen Zug: der Zug geht weiter.
    gast = hs[5]
    gast_id = _ich(gast)
    g({"type": "set_active", "id": gast_id})
    tipp(sl, "[data-act=release]")
    sl.warte_bis("(id) => App.state.activeId === id && App.state.phase === 'running'", gast_id)
    gast.js("() => wsSend({type: 'leave', playerId: App.myPlayerId})")
    sl.warte_bis("(id) => !App.state.combatants.some(c => c.id === id)", gast_id)
    rest = [h for h in hs if h is not gast]
    sl.page.wait_for_timeout(500)
    st = sl.state()
    assert st["activeId"] is None or any(c["id"] == st["activeId"] for c in st["combatants"])

    # Zweite Runde: Abwarten aus Runde 1 bleibt (SWADE), Eingreifen vom Handy.
    g({"type": "set_active", "id": None})
    tipp(sl, "[data-act=new-round]")
    sl.warte_bis("() => App.state.round === 2")
    sync(sl, rest, "Runde 2")
    _aufdecken_alle(rest)
    _breite_ok(sl, rest, "Runde 2")
    _freigeben(sl)
    a = sl.state()["activeId"]
    hz = by.get(next(c for c in sl.state()["combatants"] if c["id"] == a).get("playerId"))
    if hz:
        hz.warte_bis("() => !!document.querySelector('[data-act=hold]')", frist=8000)
        tipp(hz, "[data-act=hold]")
        hz.locator("[data-act=intervene]").wait_for(timeout=8000)
        tipp(hz, "[data-act=intervene]")
        hid = _ich(hz)
        sl.warte_bis("(id) => App.state.activeId === id && App.state.phase === 'running'", hid)
        sync(sl, rest, "nach Eingreifen")
        hz.warte_bis("() => !!document.querySelector('[data-act=confirm-turn]')", frist=8000)
        tipp(hz, "[data-act=confirm-turn]")
        sl.warte_bis("(id) => App.state.activeId !== id", hid)
    # Runde zu Ende spielen.
    for _ in range(20):
        st = sl.state()
        a = st["activeId"]
        if not a:
            break
        if st["phase"] != "running":
            _freigeben(sl)
        g({"type": "confirm_turn", "fuer": a})
        sl.warte_bis("(id) => App.state.activeId !== id || App.state.phase !== 'running'", a)
        sync(sl, rest, "Runde 2 Zug")
    _breite_ok(sl, rest, "Runde 2 Ende")
    log = (server.daten / "log.txt").read_text(encoding="utf-8", errors="replace")
    fehler = [z for z in log.splitlines() if "FEHLER" in z or "Traceback" in z]
    assert not fehler, fehler[:10]
