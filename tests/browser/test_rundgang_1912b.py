"""Rundgang Nachtlauf 2 (19.12.2026): Angriffs-Fenster als Duell-Karte mit
3 Handys - zwei Angriffe gleichzeitig, „Später", Spieler gegen Spieler,
Ziel verschwindet, Angreifer geht, Tippen im Schaden-Feld während ein Handy
etwas schickt, kleiner Laptop. Gefunden: der getippte Schaden blieb nach
„Später" stehen und galt im nächsten Fenster für ein ganz anderes Ziel -
samt vorgewähltem Ergebnis."""
from hilfe import voller_tisch


def _angriff(handy, ziel):
    handy.js("(z) => gmAction({type: 'request', kind: 'attack', detail: {targetId: z}, label: '⚔'})", ziel)


def test_duell_karte_mit_drei_handys(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "se")))
    g = tisch.gm
    g({"type": "set_kampfhilfe", "name": "schadenRechnen", "on": True})
    st = sl.state()
    pir = [c["id"] for c in st["combatants"] if c["name"].startswith("Pirat ")]
    ids = [h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id") for h in hs]
    g({"type": "set_active", "id": ids[0]})
    g({"type": "release"})
    hs[0].warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", ids[0])

    # Zwei Angriffe auf einmal: oben steht „+1".
    _angriff(hs[0], pir[1])
    sl.warte_bis("() => !!document.querySelector('#angriff-schaden')")
    _angriff(hs[1], pir[0])
    sl.warte_bis("() => (document.querySelector('.ad-zahl') || {}).textContent === '+1'")
    erstes = sl.js("document.querySelector('.ad-karte .ap-ziel').textContent")

    # Tippen, während ein anderes Handy etwas schickt: Fokus und Ziffern bleiben.
    sl.page.click("#angriff-schaden")
    sl.page.keyboard.type("1")
    hs[2].js("() => gmAction({type: 'request', kind: 'status', detail: {woundsDelta: 1}, label: '🩸'})")
    sl.page.wait_for_timeout(500)
    sl.page.keyboard.type("4")
    assert sl.js("document.getElementById('angriff-schaden').value") == "14"
    assert sl.js("[...document.querySelectorAll('.ap-knopf.vorschlag')].map(b => b.dataset.stg)") == ["2"]

    # „Später": das nächste Fenster beginnt leer, nichts vorgewählt.
    sl.klick("[data-act=angriff-spaeter]")
    sl.warte_bis("(e) => document.querySelector('.ad-karte .ap-ziel').textContent !== e", erstes)
    assert sl.js("document.getElementById('angriff-schaden').value") == ""
    assert sl.js("document.querySelectorAll('.ap-knopf.vorschlag').length") == 0

    # Kleiner Laptop: die Karte passt ganz in den Bildschirm.
    sl.page.set_viewport_size({"width": 1024, "height": 640})
    sl.page.wait_for_timeout(300)
    oben, unten = sl.js("(() => { const r = document.querySelector('.ad-karte').getBoundingClientRect(); return [r.top, r.bottom]; })()")
    assert oben >= 0 and unten <= 640, (oben, unten)
    sl.klick(".ad-kachel[data-ergebnis=daneben]")
    sl.warte_bis("() => !App.state.requests.some(r => r.kind === 'attack' && !App.angriffSpaeter.has(r.id))")

    # Spieler gegen Spieler: Korgo trifft Tessa, Tessa darf wegstecken.
    g({"type": "set_active", "id": ids[1]})
    g({"type": "release"})
    _angriff(hs[1], ids[0])
    sl.warte_bis("(z) => !!document.querySelector('.ad-karte') && App.state.requests.some(r => r.kind === 'attack' && r.detail.targetId === z && !App.angriffSpaeter.has(r.id))", ids[0])
    sl.warte_bis("() => document.querySelector('.ad-karte .ap-ziel').textContent === 'Tessa'")
    sl.klick(".ad-kachel[data-stg='1']")
    hs[0].warte_bis("() => App.state.combatants.find(c => c.playerId === App.myPlayerId).status.wounds === 1")
    hs[0].warte_bis("() => !!document.querySelector('[data-act=wegstecken-ja]')")

    # Ziel verschwindet bzw. Angreifer geht: das Fenster räumt sich weg.
    g({"type": "set_active", "id": ids[2]})
    g({"type": "release"})
    _angriff(hs[2], pir[0])
    sl.warte_bis("(z) => App.state.requests.some(r => r.kind === 'attack' && r.detail.targetId === z)", pir[0])
    g({"type": "remove_combatant", "id": pir[0]})
    sl.warte_bis("(z) => !App.state.requests.some(r => r.kind === 'attack' && r.detail.targetId === z)", pir[0])
    _angriff(hs[2], pir[1])
    sl.warte_bis("(a) => App.state.requests.some(r => r.kind === 'attack' && r.combatantId === a)", ids[2])
    hs[2].js("() => wsSend({type: 'leave', playerId: App.myPlayerId})")
    sl.warte_bis("(a) => !App.state.requests.some(r => r.kind === 'attack' && r.combatantId === a)", ids[2])
    # Tessas aufgeschobener Angriff steht noch unter „Anfragen" - und kommt
    # beim Öffnen wieder mit leerem Feld.
    sl.klick("[data-act=angriff-oeffnen]")
    sl.warte_bis("(e) => document.querySelector('.ad-karte .ap-ziel').textContent === e", erstes)
    assert sl.js("document.getElementById('angriff-schaden').value") == ""
