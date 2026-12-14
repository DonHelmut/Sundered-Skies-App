"""Rundgang Nachtlauf 3 (14.12.2026): Zug-Uhr, Effekte, Countdown und
Nachrichten mit 3 Handys + TV. Talente vom Handy (Schnell, Kühler Kopf),
Effekte mit Rundenzahl + Countdown über mehrere Runden, Flüstern an zwei,
Bild-Nachricht an den Beamer, kurze Zug-Uhr läuft ab (auch wenn das Handy
gerade offline ist), Auto-Freigabe durch eine ganze Runde, 🏁 Kampf beenden.
Gefunden: „Schutz, 3 Runden" stand nach Kampf beenden weiter am Spieler und
lief im nächsten Kampf noch volle 3 Runden. Und: ein GESUNDER Spieler sah
seine Effekte am Handy nie („✓ Gesund" blendete die Zeile aus)."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _ich(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId)")


def test_uhr_effekte_nachrichten(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    tv = tisch._neue_seite("TV", {"width": 1280, "height": 720}, False, False)
    tv.goto(tisch.url + "tv")
    tv.warte_bis("() => !!document.body.innerText.trim()", frist=10000)
    for h in hs: _weg(h)
    tessa, korgo, naxor = (_ich(h) for h in hs)

    # Talente vom eigenen Handy, dann neue Runde: Tessa zieht mit Talent.
    hs[0].js("() => gmAction({type: 'talents_update', talents: ['schnell', 'kuehler_kopf'], gluck: true, grosses_gluck: false})")
    sl.warte_bis("(id) => (App.state.combatants.find(c => c.id === id).talents || []).includes('schnell')", tessa["id"])

    # Effekte + Countdown, über die Runden runterzählen.
    g({"type": "effect_add", "id": korgo["id"], "name": "Schutz", "runden": 2})
    g({"type": "effect_add", "id": naxor["id"], "name": "Verflucht", "runden": 0})
    g({"type": "countdown_setzen", "text": "Schiff bricht", "runden": 2})
    # Gesunder Spieler sieht seinen Effekt oben (vorher verschluckte „✓ Gesund"
    # die ganze Zeile).
    hs[1].reiter("kampf")
    hs[1].warte_bis("() => [...document.querySelectorAll('.kopf-zustand .ef-pl')].some(e => e.textContent.includes('Schutz'))", frist=8000)
    for _ in range(3):
        g({"type": "new_round"})
    st = sl.state()
    k = next(c for c in st["combatants"] if c["id"] == korgo["id"])
    assert not k.get("effekte"), k.get("effekte")
    assert st["countdown"]["runden"] == 0
    hs[0].warte_bis("() => document.body.innerText.includes('jetzt!')", frist=8000)
    for h in hs:
        h.kein_waagrechtes_scrollen("Countdown jetzt")

    # Flüstern an zwei, Nachricht an den Beamer (TV zeigt sie), wieder weg.
    g({"type": "message", "target": [hs[0].js("App.myPlayerId"), hs[1].js("App.myPlayerId")],
       "text": "Psst – der Lotse lügt", "bennies": 1})
    hs[1].warte_bis("() => document.body.innerText.includes('der Lotse lügt')", frist=8000)
    hs[2].page.wait_for_timeout(500)
    assert "der Lotse lügt" not in hs[2].text()
    g({"type": "message", "target": "beamer", "text": "Die Barriere glüht"})
    tv.warte_bis("() => document.body.innerText.includes('Die Barriere glüht')", frist=8000)
    g({"type": "clear_tv_image"})
    tv.warte_bis("() => !document.body.innerText.includes('Die Barriere glüht')", frist=8000)
    for h in hs: _weg(h)

    # Kurze Zug-Uhr: SL gibt frei, Handy geht offline, Uhr läuft ab -> nächster.
    g({"type": "set_timer", "seconds": 2})
    g({"type": "set_active", "id": korgo["id"]})
    hs[1].ctx.set_offline(True)
    g({"type": "release"})
    sl.warte_bis("(id) => App.state.activeId !== id || App.state.phase === 'gate'", korgo["id"], frist=8000)
    hs[1].ctx.set_offline(False)
    hs[1].warte_bis("() => App.state && App.state.phase !== 'running' || App.state.activeId !== '%s'" % korgo["id"], frist=15000)

    # Auto-Freigabe durch eine Runde (Uhr ab, SL tippt weiter).
    g({"type": "set_timer", "seconds": 30})
    g({"type": "set_auto_release", "on": True})
    g({"type": "new_round"})
    g({"type": "release"})
    for _ in range(15):
        if not sl.state().get("activeId"):
            break
        g({"type": "confirm_turn"})
    g({"type": "set_auto_release", "on": False})

    # Effekt mit Runden + Kampf beenden: weg; ohne Ablauf bleibt.
    g({"type": "effect_add", "id": tessa["id"], "name": "Schutz", "runden": 3})
    g({"type": "end_combat"})
    st = sl.state()
    t = next(c for c in st["combatants"] if c["id"] == tessa["id"])
    n = next(c for c in st["combatants"] if c["id"] == naxor["id"])
    assert not t.get("effekte"), t.get("effekte")
    assert [e["name"] for e in n.get("effekte", [])] == ["Verflucht"]
    for h in hs + [tv]:
        h.page.wait_for_timeout(300)
    for h in hs:
        h.kein_waagrechtes_scrollen("nach Kampfende")
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log, log[-3000:]
