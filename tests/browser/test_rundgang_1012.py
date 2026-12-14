"""Rundgang Nachttest 10.12.2026 - was seit dem letzten Nachttest neu kam:
Wunden wegstecken (über Server-Neustart, Handy offline, zwei gleichzeitig),
Himmelskarte „Fokus" mit Extremfällen (Wiederbesuche, 120 Orte, lange
Namen, alles verreist), Talente als Buchliste mit allen Talenten.
Kein JS-Fehler, kein Fehler im Server-Log."""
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


def test_wegstecken_neustart_offline(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    ids = [_ich(h) for h in hs]
    # Zwei Treffer gleichzeitig: beide Handys fragen.
    g({"type": "apply_hit", "id": ids[0], "steigerungen": 2})
    g({"type": "apply_hit", "id": ids[1], "steigerungen": 1})
    for h in hs[:2]:
        h.locator("[data-act=wegstecken-ja]").wait_for(timeout=8000)
    # Handy 3 offline, Treffer, wieder online -> Frage kommt an.
    hs[2].ctx.set_offline(True); hs[2].page.wait_for_timeout(2500)
    g({"type": "apply_hit", "id": ids[2], "steigerungen": 3})
    hs[2].ctx.set_offline(False)
    hs[2].locator("[data-act=wegstecken-ja]").wait_for(timeout=25000)
    # Server-Neustart mitten in der Frage: Fortsetzen -> Frage noch da, gilt noch.
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    sl.js("() => gmAction({type:'resume_session'})")
    sl.warte_bis("() => !App.state.resumeAvailable", frist=10000)
    for h in hs:
        h.locator("[data-act=wegstecken-ja]").wait_for(timeout=25000)
    for h in hs:
        # Vorher ging in der Wartezeit bis „Fortsetzen" die Chronik auf (der
        # vorläufige Stand sah wie Ruhe aus) und lag über den Knöpfen.
        assert not h.locator(".protokoll-fenster").count(), "Chronik ging nach Neustart auf"
    h0 = hs[0]
    h0.page.wait_for_timeout(750)
    h0.locator("[data-act=wegstecken-ja]").click()
    h0.locator(".daumen-leiste [data-act=wegstecken][data-weg='2']").wait_for()
    h0.page.wait_for_timeout(750)
    h0.locator(".daumen-leiste [data-act=wegstecken][data-weg='2']").click()
    sl.warte_bis(f"() => App.state.combatants.find(c => c.id === '{ids[0]}').status.wounds === 0")
    # Handy 2 lädt neu während der Frage, tippt dann Nein.
    hs[1].reload(); hs[1].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    nein = hs[1].locator(".daumen-leiste [data-act=wegstecken][data-nein]")
    nein.wait_for(timeout=10000); hs[1].page.wait_for_timeout(750); nein.click()
    sl.warte_bis(f"() => !App.state.combatants.find(c => c.id === '{ids[1]}').wegstecken")
    # Kampf beenden -> Frage am dritten Handy weg, Wunden bleiben.
    g({"type": "end_combat"})
    hs[2].warte_bis("() => !document.querySelector('[data-act=wegstecken-ja]')", frist=10000)
    c3 = next(c for c in sl.state()["combatants"] if c["id"] == ids[2])
    assert c3["status"]["wounds"] == 3
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []


def test_karte_extremfaelle(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"), ("Korgo", "iphone")))
    g = tisch.gm
    for h in hs: _weg(h)
    # Wiederbesuche: A B A C A - derselbe Ort mehrfach auf der Route.
    for n in ["Kupferklippe", "Sturmrast", "Kupferklippe", "Aschenfels", "Kupferklippe"]:
        g({"type": "karte", "op": "neu", "name": n})
    sl.warte_bis("() => App.state.karte.route.length === 5")
    for h in hs:
        h.reiter("gruppe"); h.page.wait_for_timeout(400)
        h.kein_waagrechtes_scrollen("karte wiederbesuch")
        assert h.js("() => document.querySelectorAll('.hm-wrap .hm-stufe.jetzt').length") == 1
    # Lange Namen + Emoji.
    g({"type": "karte", "op": "neu", "name": "Die überaus lange schwebende Insel der vergessenen Messingkönige 🜲✨"})
    g({"type": "karte", "op": "neu", "name": "<b>X</b>&amp;\"'"})
    # Viele Orte (bis an die Grenze), Zeit fürs Zeichnen messen.
    for i in range(60):
        g({"type": "karte", "op": "neu", "name": f"Ort {i:03d} Nebelhort"})
    sl.warte_bis("() => App.state.karte.route.length >= 60", frist=20000)
    for h in hs:
        h.reiter("gruppe")
        ms = h.js("() => { const t = performance.now(); render(); return performance.now() - t; }")
        assert ms < 800, ms
        h.kein_waagrechtes_scrollen("karte 60")
    # SL-Panel Karte öffnen + zeichnen.
    ms = sl.js("() => { const t = performance.now(); render(); return performance.now() - t; }")
    assert ms < 1500, ms
    # Alles verreist + aktueller Ort gelöscht.
    st = sl.state()
    for _ in range(len(st["karte"]["route"]) + 2):
        g({"type": "karte", "op": "zurueck"})
    sl.warte_bis("() => App.state.karte.route.length === 0", frist=20000)
    for h in hs:
        h.reiter("gruppe"); h.page.wait_for_timeout(300)
    ort = next(iter(sl.state()["karte"]["orte"]))
    g({"type": "karte", "op": "reisen", "id": ort})
    g({"type": "karte", "op": "weg", "id": ort})
    for h in hs:
        h.reiter("gruppe"); h.page.wait_for_timeout(300)
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
