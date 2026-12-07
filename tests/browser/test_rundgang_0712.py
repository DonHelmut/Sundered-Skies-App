"""Rundgang Nachttest 07.12.2026: ein ganzer Abend mit SL + 3 Handys - Geld,
Fater, Schiff, Karte, alle Reiter/Panels, Kampf, Treffer, ein Handy offline,
Neuladen, Server-Neustart mit Fortsetzen, Kampf beenden. Kein JS-Fehler,
kein Fehler im Server-Log, Stand nach dem Neustart gleich."""
import json
from hilfe import voller_tisch, panel_auf

def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)

def _alle_reiter(h):
    if h.locator(".protokoll-hg").count():      # „Was bisher geschah" geht nach dem Kampf von selbst auf
        h.js("() => { Prot.offen = false; render(); }")
    ks = h.js("() => [...document.querySelectorAll('[data-act=handy-reiter]')].map(b => b.dataset.reiter)")
    for k in ks:
        h.reiter(k)
        h.page.wait_for_timeout(250)
        h.kein_waagrechtes_scrollen(k)
    return ks

def test_abend(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    st = sl.state()
    rid = {r["name"]: r["id"] for r in st["roster"]}
    # Geld: SL gibt, Spieler bezahlen/einlegen, Fater
    g({"type": "geld", "was": "geben", "ziele": [rid["Tessa"], rid["Korgo"], "gruppe"], "art": "dreher", "anzahl": 5})
    g({"type": "geld", "was": "geben", "ziele": [rid["Tessa"]], "art": "fater", "anzahl": 2, "wofuer": "Wrack"})
    hs[0].js("() => gmAction({type:'geld', was:'einlegen', art:'dreher', anzahl:2})")
    hs[1].js("() => gmAction({type:'geld', was:'bezahlen', art:'dreher', anzahl:1, wofuer:'Bier'})")
    hs[0].js("() => gmAction({type:'geld', was:'einlegen', art:'fater', anzahl:1})")
    sl.warte_bis("() => App.state.gruppenkasse && JSON.stringify(App.state.gruppenkasse).includes('fater')")
    # Schiff + Karte
    g({"type": "schiff", "werte": {"name": "Sturmvogel", "robustheit": 12}})
    g({"type": "karte", "op": "neu", "name": "Kupferklippe"})
    g({"type": "karte", "op": "neu", "name": "Sturmrast"})
    # Alle Reiter auf allen Handys
    for h in hs: _alle_reiter(h)
    # Alle SL-Panels öffnen
    for sec in sl.js("() => [...new Set([...document.querySelectorAll('[data-sec]')].map(e => e.dataset.sec))]"):
        try: panel_auf(sl, sec)
        except Exception: pass
    # Kampf: Runde, alle decken auf, Züge durch
    g({"type": "set_auto_release", "on": True})
    g({"type": "new_round"})
    for h in hs:
        h.js("() => gmActionOrPlayer({type: 'reveal', id: myCombatant().id})")
    for _ in range(14):
        st = sl.state()
        if not st.get("activeId"): break
        g({"type": "confirm_turn", "fuer": st["activeId"]})
    cid = {c["name"]: c["id"] for c in sl.state()["combatants"]}
    g({"type": "apply_hit", "id": cid["Tessa"]})
    g({"type": "apply_hit", "id": cid["Korgo"]})
    g({"type": "apply_hit", "id": cid["Korgo"]})
    hs[1].page.wait_for_timeout(1500)
    g({"type": "new_round"})
    # Verbindung weg / wieder da
    hs[2].ctx.set_offline(True); hs[2].page.wait_for_timeout(3000)
    g({"type": "apply_hit", "id": cid["Naxor"]})
    hs[2].ctx.set_offline(False)
    try:
        hs[2].warte_bis("(v) => JSON.stringify(App.state.combatants.map(c => [c.id, c.wounds, c.shaken])) === v", json.dumps([[c["id"], c.get("wounds"), c.get("shaken")] for c in sl.state()["combatants"]]).replace(" ", ""), frist=20000)
    except Exception:
        raise AssertionError((sl.state()["combatants"], hs[2].js("() => [App.state.combatants.map(c => [c.name, c.wounds, c.shaken]), App.verbunden, document.body.innerText.slice(0,300)]")))
    # Handy neu laden
    hs[0].reload(); hs[0].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _alle_reiter(hs[0])
    vorher = sl.state()
    # Server-Neustart, Fortsetzen
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    sl.js("() => gmAction({type:'resume_session'})")
    sl.warte_bis("() => !App.state.resumeAvailable", frist=10000)
    for h in hs:
        h.warte_bis("() => App.joined && App.myPlayerId && App.state && App.state.combatants.some(c => c.playerId === App.myPlayerId)", frist=25000)
    nach = sl.state()
    assert nach["karte"] == vorher["karte"]
    assert nach["schiff"]["name"] == "Sturmvogel"
    assert json.dumps(nach["gruppenkasse"]["stand"]) == json.dumps(vorher["gruppenkasse"]["stand"])
    assert [(c["name"], c.get("wounds"), c.get("shaken")) for c in nach["combatants"]] == \
           [(c["name"], c.get("wounds"), c.get("shaken")) for c in vorher["combatants"]]
    for h in hs: _alle_reiter(h)
    sl.page.locator("[data-act=kampf-beenden]").first.click()
    try:
        sl.dialog_knopf("beenden")
    except Exception:
        pass
    sl.page.wait_for_timeout(1500)
    if sl.page.locator("[data-act=heilrunde-start]:not([disabled])").count():
        sl.page.locator("[data-act=heilrunde-start]").first.click()
        sl.page.wait_for_timeout(1500)
    for h in hs: _alle_reiter(h)
    sl.page.wait_for_timeout(800)
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
