"""Rundgang Nachtlauf 2 (16.12.2026): Geld, 👥 Notizen und eigene Notizen mit
drei Handys, während ein Handy im WLAN-Aussetzer tippt - einmal kommt die
Leitung zurück, einmal startet dazu der Server neu (Fortsetzen).
Gefunden: Was in den ~12 s getippt wurde, bis der Herzschlag die tote
Leitung bemerkt, lag nur im Socket-Puffer und war danach still weg
(„10 Funken in die Kasse", neue Notiz). Jetzt nachgereicht, der Server
verwirft Doppeltes über die Kennung „aid"."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _kasse(sl):
    return sl.js("App.state.gruppenkasse.stand.funken")


def test_aussetzer_geld_notizen(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    t, k, _n = hs
    ids = [sl.js("(n) => App.state.roster.find(r => r.name === n).id", x) for x in ("Tessa", "Korgo", "Naxor")]
    g({"type": "geld", "was": "geben", "art": "funken", "anzahl": 100, "ziele": ids + ["gruppe"]})
    t.warte_bis("() => App.state.meinGeld && App.state.meinGeld.stand.funken === 100")
    for h in hs:
        _weg(h)

    # 1) Aussetzer: Tessa tippt in die noch „offene" Leitung, Korgo schreibt
    # derweil. Der Herzschlag merkt es -> beides wartet -> kommt genau einmal an.
    t.ctx.set_offline(True)
    t.js("() => gmAction({type:'geld', was:'einlegen', art:'funken', anzahl:10})")
    t.js("() => gmAction({type:'gruppen_notiz', op:'neu', eintrag:{id:'gx1', text:'Kiste mit Gold', thema:'Beute'}})")
    k.js("() => gmAction({type:'gruppen_notiz', op:'loeschen', id:'g1'})")
    t.warte_bis("() => document.body.dataset.verbindung !== 'online'", frist=25000)
    assert t.js("App.warteschlange.length") == 2
    t.ctx.set_offline(False)
    t.warte_bis("() => document.body.dataset.verbindung === 'online'", frist=20000)
    sl.warte_bis("() => App.state.gruppenkasse.stand.funken === 110", frist=8000)
    t.page.wait_for_timeout(1500)
    assert _kasse(sl) == 110
    assert t.js("App.state.meinGeld.stand.funken") == 90
    assert [e["id"] for e in sl.state()["gruppenNotizen"]] == ["gx1"]

    # 2) Aussetzer + Server-Neustart: Eingaben gehen vor dem Fortsetzen
    # (Geld/Notizen) und bleiben nach dem Fortsetzen.
    t.ctx.set_offline(True)
    t.page.wait_for_timeout(500)
    t.js("() => gmAction({type:'geld', was:'einlegen', art:'funken', anzahl:10})")
    t.js("""() => gmAction({type:'notizen_setzen', eintraege:[{id:'n1', text:'Der Wirt lügt', thema:'nsc'},
        {id:'n3', text:'Offline geschrieben'}]})""")
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    t.ctx.set_offline(False)
    t.warte_bis("() => App.joined && App.state && App.state.meinGeld && App.state.meinGeld.stand.funken === 80",
                frist=30000)
    t.warte_bis("() => (App.state.meineNotizen || []).some(e => e.text === 'Offline geschrieben')")
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    for h in hs:
        h.warte_bis("() => App.joined && App.state && App.state.combatants.some(c => c.playerId === App.myPlayerId)",
                    frist=20000)
    t.page.wait_for_timeout(1000)
    assert _kasse(sl) == 120
    assert t.js("App.state.meinGeld.stand.funken") == 80
    assert t.js("(App.state.meineNotizen||[]).map(e => e.text)") == ["Der Wirt lügt", "Offline geschrieben"]

    # 3) Alle Reiter am Handy: nichts zu breit, keine Fehler.
    for h in hs:
        _weg(h)
        for r in ("kampf", "gruppe", "notizen", "geld", "bogen"):
            h.reiter(r)
            h.kein_waagrechtes_scrollen(r)
    assert not tisch.alle_fehler(), tisch.alle_fehler()
