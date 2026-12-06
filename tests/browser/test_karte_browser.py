"""🗺 Himmelskarte (Kalle 06.12.2026): SL reist am Laptop von Ort zu Ort, die
Handys sehen die Route im Reiter „Gruppe" und tippen Orte an."""
from hilfe import voller_tisch, panel_auf

BILDER = None   # zum Ansehen: Ordner angeben, dann entstehen dort Screenshots


def _weg_mit_nachrichten(h):
    for _ in range(3):
        h.js("() => { const b = document.querySelector('[data-act=dismiss-msg]'); if (b) b.click(); }")
        h.page.wait_for_timeout(300)


def test_karte_sl_und_handy(tisch):
    sl, hs = voller_tisch(tisch)
    h = hs[0]
    _weg_mit_nachrichten(h)
    h.reiter("gruppe")
    h.warte_bis("() => !!document.querySelector('.gr-grid')")
    # Noch kein Halt: keine Karte am Handy.
    assert not h.js("() => !!document.querySelector('.hm-wrap')")
    # Ein Ort mit Steckbrief, von einem Handy als 👥 Notiz angelegt.
    h.js("""() => gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: {id: 'ort-kupfer',
      text: 'Kupferklippe\\nHafenzoll 2 Dreher.', thema: 'Orte',
      felder: [['Exportschlager', 'Kupferdraht'], ['Was wir dort tun können', 'Schiff reparieren'], ['Leute', 'Meisterin Orla']]}})""")
    sl.warte_bis("() => App.state.gruppenNotizen.some(e => e.id === 'ort-kupfer')")

    sl.page.set_viewport_size({"width": 1400, "height": 1000})
    panel_auf(sl, "karte")
    sl.warte_bis("() => !!document.querySelector('.hm-sl .hm-svg')")
    # Weiterreisen: vorhandener Ort aus der Liste …
    sl.klick("[data-act=karte-reise-auf]")
    sl.klick("[data-act=karte-reisen][data-id=ort-kupfer]")
    sl.warte_bis("() => App.state.karte.route.length === 1")
    # … und ein neuer per Name (wird 👥 Orte-Notiz).
    sl.klick("[data-act=karte-reise-auf]")
    sl.page.fill("#karte-neu", "Sturmrast")
    sl.page.press("#karte-neu", "Enter")
    sl.warte_bis("() => App.state.karte.route.length === 2")
    sturm = sl.js("() => App.state.gruppenNotizen.find(e => e.text === 'Sturmrast').id")
    assert sl.js("() => App.state.gruppenNotizen.find(e => e.text === 'Sturmrast').thema") == "Orte"
    # Insel ziehen: neuer Platz geht an den Server.
    alt = sl.js(f"() => App.state.karte.orte['{sturm}']")
    box = sl.page.locator(f"[data-karte-zieh='{sturm}'] path").first.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    sl.page.mouse.move(x, y)
    sl.page.mouse.down()
    sl.page.mouse.move(x + 30, y + 20, steps=5)
    sl.page.mouse.up()
    sl.warte_bis(f"(alt) => JSON.stringify(App.state.karte.orte['{sturm}']) !== JSON.stringify(alt)", alt)

    # Handy: Karte mit 2 Halten, Schiff in Sturmrast.
    h.warte_bis("() => !!document.querySelector('.hm-wrap .hm-svg')")
    unten = h.page.inner_text(".hm-unter")
    assert "Sturmrast" in unten and "2. Halt" in unten
    assert h.js("() => document.querySelectorAll('.hm-wrap .hm-insel').length") == 2
    if BILDER:
        h.page.set_viewport_size({"width": 390, "height": 1500})
        h.js("() => window.scrollTo(0, document.querySelector('.hm-wrap').getBoundingClientRect().top + scrollY - 120)")
        h.page.wait_for_timeout(400)
        h.page.screenshot(path=f"{BILDER}/handy.png")
    # Ort antippen: Steckbrief als Blatt, Leute als Verweis-Chip möglich.
    h.js("() => document.querySelector(\"[data-act=karte-ort][data-id=ort-kupfer]\").dispatchEvent(new MouseEvent('click', {bubbles: true}))")
    h.warte_bis("() => !!document.querySelector('.hm-bogen')")
    text = h.page.inner_text(".hm-bogen")
    for teil in ("Kupferklippe", "1. Halt", "Kupferdraht", "Schiff reparieren", "Meisterin Orla", "Hafenzoll"):
        assert teil in text, teil
    if BILDER:
        h.page.screenshot(path=f"{BILDER}/bogen.png")
    # Zur Notiz: Reiter Notizen, Eintrag offen.
    h.klick("[data-act=karte-notiz]")
    h.warte_bis("() => App.handyReiter === 'notizen' && !document.querySelector('.hm-bogen')")
    h.warte_bis("() => !!document.querySelector('.panel.notizen li.karte.auf[data-id=ort-kupfer]')")
    # Zurück-Geste schließt das Blatt (nicht die App).
    h.reiter("gruppe")
    h.js("() => document.querySelector(\"[data-act=karte-ort][data-id=ort-kupfer]\").dispatchEvent(new MouseEvent('click', {bubbles: true}))")
    h.warte_bis("() => !!document.querySelector('.hm-bogen')")
    h.page.wait_for_timeout(200)
    h.page.go_back()
    h.warte_bis("() => !document.querySelector('.hm-bogen')")
    if BILDER:
        sl.page.screenshot(path=f"{BILDER}/sl.png")
    # Letzter Halt zurück.
    sl.klick("[data-act=karte-zurueck]")
    sl.warte_bis("() => App.state.karte.route.length === 1")
    h.warte_bis("() => document.querySelector('.hm-unter') && document.querySelector('.hm-unter').innerText.includes('Kupferklippe')")
    # 🎛 aus: Karte und Panel weg.
    tisch.gm({"type": "set_funktionen", "werte": {"karte": False}})
    h.warte_bis("() => !document.querySelector('.hm-wrap')")
    sl.warte_bis("() => !document.querySelector('.hm-sl')")
    assert not tisch.alle_fehler()
