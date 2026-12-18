"""Rundgang Nachtlauf 2 (18.12.2026): SL am kleinen Laptop, Kampf nur per
Tastatur. Gefunden: Leertaste/Enter/W/T/H liefen weiter, während ein Fenster
den Kampf verdeckte (🎛 „Was nutzen wir heute?", 📖 Anleitung, Tastenkürzel,
Charakterbogen, Chronik, Angriffs-Fenster) - der SL las oder klickte im
Fenster, drückte die Leertaste und gab dahinter unsichtbar den nächsten Zug
frei bzw. beendete den Zug mit offenem Angriff. Bei der Heilen-Runde war es
schon einmal so (13.12.2026)."""
from hilfe import voller_tisch

ZUST = "() => JSON.stringify([App.state.activeId, App.state.phase, App.state.round, " \
       "App.state.combatants.map(c => c.status)])"


def _taste_tut_nichts(sl, taste, wo):
    vor = sl.js(ZUST)
    sl.page.keyboard.press(taste)
    sl.page.wait_for_timeout(500)
    assert sl.js(ZUST) == vor, f"{taste} hinter {wo} hat den Kampf verändert"


def _zu(sl):
    sl.page.keyboard.press("Escape")
    sl.page.wait_for_timeout(300)


def test_tasten_ruhen_hinter_fenstern(tisch):
    sl, hs = voller_tisch(tisch)
    sl.page.set_viewport_size({"width": 1280, "height": 720})
    sl.page.wait_for_timeout(2500)          # Austeil-Zeremonie vorbei
    fenster = {
        "🎛": "() => { App.modusFenster = true; render(); }",
        "📖": "() => { App.anleitung = 'start'; render(); }",
        "Tastenkürzel": "() => { App.tastenHilfe = true; render(); }",
        "Charakterbogen": "() => { App.bogenAnsicht = {id: App.state.combatants[0].id, quelle: 'kampf'}; render(); }",
    }
    for wo, auf in fenster.items():
        sl.js(auf)
        sl.page.wait_for_timeout(300)
        for t in (" ", "Enter", "w", "t", "h"):
            _taste_tut_nichts(sl, t, wo)
        _zu(sl)
        assert not sl.js("() => !!document.querySelector('.modus-hg, .tasten-hilfe-hg, .bogen-ansicht-hg')"), wo

    # Ohne Fenster geht die Leertaste wie immer.
    vor = sl.js(ZUST)
    sl.page.keyboard.press(" ")
    sl.warte_bis("(v) => JSON.stringify([App.state.activeId, App.state.phase, App.state.round, "
                 "App.state.combatants.map(c => c.status)]) !== v", vor)

    # Angriff vom Handy: das Fenster liegt über allem - die Leertaste
    # beendet nicht dahinter den Zug, solange der Angriff offen ist.
    tessa = hs[0]
    cid = tessa.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    ziel = sl.js("App.state.combatants.find(c => c.name === 'Möwe').id")
    tisch.gm({"type": "set_active", "id": cid})
    tisch.gm({"type": "release"})
    tessa.warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", cid)
    tessa.js("(z) => gmAction({type: 'request', kind: 'attack', detail: {targetId: z}, label: '⚔'})", ziel)
    sl.warte_bis("() => !!document.querySelector('.angriff-popup-hg')")
    for t in (" ", "Enter", "w", "t"):
        _taste_tut_nichts(sl, t, "Angriffs-Fenster")
    assert sl.js("() => App.state.requests.some(r => r.kind === 'attack')")
    assert not tisch.alle_fehler(), tisch.alle_fehler()


def test_kampf_knoepfe_im_schmalen_panel(tisch):
    """Laptop 1024 px (oder 1280 mit Windows-Zoom): „Kampf beenden" ragte über
    den Panel-Rand und war nicht mehr zu klicken (Zeile bricht absichtlich nie
    um). Jetzt nur Zeichen statt Text, wenn es nicht passt."""
    sl, hs = voller_tisch(tisch)
    moewe = next(c for c in sl.state()["combatants"] if c["name"] == "Möwe")
    tisch.gm({"type": "apply_hit", "id": moewe["id"], "steigerungen": 4})     # „… weg" kommt dazu
    sl.warte_bis("() => !!document.querySelector('[data-act=kampf-beenden]')")
    rand = """() => { const k = document.querySelector('.kampf-knoepfe');
        const b = k.querySelector('[data-act=kampf-beenden]').getBoundingClientRect();
        return [b.right <= k.getBoundingClientRect().right + 1, k.classList.contains('eng')]; }"""
    for breite, eng in ((1920, False), (1024, True), (1920, False)):
        sl.page.set_viewport_size({"width": breite, "height": 800})
        sl.page.wait_for_timeout(400)
        drin, ist_eng = sl.js(rand)
        assert drin, f"{breite} px: Kampf beenden ragt aus dem Panel"
        assert ist_eng == eng, breite
    sl.page.set_viewport_size({"width": 1024, "height": 800})
    sl.page.wait_for_timeout(400)
    sl.klick("[data-act=kampf-beenden]")
    sl.warte_bis("() => !!document.querySelector('.app-dialog-hg')")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
