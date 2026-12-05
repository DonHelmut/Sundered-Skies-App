"""Mimi (29.11.2026): versteckte Streunerin mit Vertrauen statt Schalter.

Geprüft wird der Weg, den ein Spieler wirklich geht: Mimi lugt herein,
antippen = erwischt (Vertrauen steigt), dann Menü und Versorgen. Dazu
Wegschicken per langem Druck, der Geheimtipp (5× auf den eigenen Namen) und
dass Mimi sich nur per transform bewegt (sonst ruckelt es am Handy)."""
from hilfe import voller_tisch


def _wegklicken(h):
    for _ in range(3):
        if h.page.locator("[data-act=dismiss-msg]").count():
            h.klick("[data-act=dismiss-msg]")
            h.page.wait_for_timeout(300)


def test_mimi_besuch_erwischen_versorgen(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _wegklicken(h)
    assert h.js("document.querySelectorAll('.mimi').length") == 0       # versteckt
    assert h.js("window.mimiVertrauen().stufe") == 0
    h.js("() => window.mimiBesuchJetzt()")
    h.warte_bis("() => !!document.querySelector('.mimi.mi-sit')", frist=4000)
    # Position nur per transform, nie left/top.
    st = h.js("(() => { const c = document.querySelector('.mimi'); return [c.style.left, c.style.top, c.style.transform]; })()")
    assert st[0] == "" and st[1] == "" and "translate3d" in st[2]
    h.page.locator(".mimi").click(force=True)
    h.warte_bis("() => window.mimiVertrauen().vertrauen === 2")
    h.page.wait_for_timeout(2500)                                       # läuft herein
    h.page.locator(".mimi").click(force=True)
    h.warte_bis("() => !!document.querySelector('.mimi-menue button[data-mimi=futter]')")
    # Geschmack ist Laune - Zufall festhalten, damit sie frisst.
    h.js("() => { window._r = Math.random; Math.random = () => 0.9; }")
    h.page.locator(".mimi-menue button[data-mimi=futter]").dispatch_event("click")
    # +1, oder +3 falls Futter gerade ihr Wunsch war (Bedürfnisse würfelt der Abend).
    h.warte_bis("() => window.mimiVertrauen().vertrauen >= 3")
    h.js("() => { Math.random = window._r; }")
    # Lange drücken schickt sie für heute weg.
    h.page.wait_for_timeout(2600)
    box = h.page.locator(".mimi").bounding_box()
    h.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    h.page.mouse.down()
    h.page.wait_for_timeout(900)
    h.page.mouse.up()
    h.warte_bis("() => !document.querySelector('.mimi')", frist=12000)
    assert h.js("JSON.parse(localStorage.getItem('mimi')).weg") == h.js("new Date(Date.now() - 6 * 3600000).toDateString()")
    assert not tisch.alle_fehler()


def test_mimi_ruf_freie_kopfleiste_nicht_bild(tisch):
    # Rufen geht auch über die freie Kopfleiste; Tipps aufs Bild zählen nicht
    # (dort öffnet sich die Fotomediathek - Kalle 05.12.).
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _wegklicken(h)
    h.js("() => { window.mimiVertrauen(100); Math.random = () => 0.01; }")
    for _ in range(5):
        h.page.locator(".hk-bild").dispatch_event("click")
    h.page.wait_for_timeout(4500)
    assert not h.js("!!document.querySelector('.mimi')")
    for _ in range(5):
        h.page.locator(".handy-kopf").dispatch_event("click")
    h.warte_bis("() => !!document.querySelector('.mimi')", frist=6000)
    assert not tisch.alle_fehler()


def test_mimi_geheimtipp_und_tagesgrenze(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _wegklicken(h)
    h.js("() => { window.mimiVertrauen(100); Math.random = () => 0.01; }")
    for _ in range(5):
        h.page.locator(".hk-name").click()
    h.warte_bis("() => !!document.querySelector('.mimi')", frist=6000)
    # Tagesgrenze: mehr als 10 Vertrauen am Tag gibt es nicht.
    h.js("""() => { window.mimiVertrauen(0); const m = JSON.parse(localStorage.getItem('mimi'));
            m.heute = 9; m.tag = new Date(Date.now() - 6 * 3600000).toDateString(); localStorage.setItem('mimi', JSON.stringify(m)); }""")
    h.page.reload()
    h.warte_bis("() => App.state && App.role === 'player'")
    h.js("() => window.mimiBesuchJetzt()")
    h.warte_bis("() => !!document.querySelector('.mimi.mi-sit')", frist=4000)
    h.page.locator(".mimi").dispatch_event("click")
    h.warte_bis("() => window.mimiVertrauen().vertrauen === 1")
    assert h.js("window.mimiVertrauen().heute") == 10
    assert not tisch.alle_fehler()


def test_mimi_streiche_ohne_fehler(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    for s in (sl, hs[0]):
        s.js("() => window.mimiVertrauen(100)")
        for n in ("want", "fordern", "zoomies", "geschenk", "liegen", "knock", "knopf", "tausch",
                  "pfoten", "licht", "zwinkern", "trinken", "spielen", "streicheln", "niesen", "schauen", "blick", "strecken", "hase", "tatze",
                  "kopfleiste", "kratzen", "schubsen", "funken", "muenze", "kaetzchen"):
            s.js(f"() => window.mimiStreich('{n}')")
            s.page.wait_for_timeout(700)
    # Wandern: SL-Mimi verschwindet, schickt sie einem Spieler.
    sl.js("() => window.mimiStreich('wandern')")
    sl.warte_bis("() => !document.querySelector('.mimi')", frist=15000)
    hs[0].warte_bis("() => !!document.querySelector('.mimi')", frist=8000)
    assert not tisch.alle_fehler()


def test_mimi_streiche_stellen_sich_zurueck(tisch):
    """Münze klauen, Zeile schief schubsen: nach ein paar Sekunden ist alles wie vorher."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _wegklicken(h)
    h.js("() => window.mimiVertrauen(100)")
    h.js("() => window.mimiStreich('muenze')")
    h.warte_bis("() => !!document.querySelector('.muenze.mi-weg')", frist=3000)
    h.warte_bis("() => !document.querySelector('.muenze.mi-weg')", frist=12000)
    # Zur Reihenfolge scrollen (steht am Handy seit 2.0.37 unter den Kampfzonen).
    h.js("() => document.querySelector('#app .combatant').scrollIntoView({block: 'center'})")
    h.js("() => window.mimiStreich('schubsen')")
    h.warte_bis("() => !!document.querySelector('.mi-schief')", frist=3000)
    h.warte_bis("() => !document.querySelector('.mi-schief')", frist=6000)
    assert not tisch.alle_fehler()


def test_mimi_beduerfnisse(tisch):
    """Neuer Abend: Bedürfnisse halb leer; erwischt zeigt sie, was fehlt; geben füllt auf.
    Sinken nur, solange jemand hinschaut (nicht in echter Zeit zwischen Abenden)."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _wegklicken(h)
    h.js("""() => { localStorage.setItem('mimi', JSON.stringify({v: 30, b: {futter: 100, trinken: 100, spielen: 100},
            btag: 'Mon Jan 01 2024'})); }""")
    h.page.reload()
    h.warte_bis("() => App.state && App.role === 'player'")
    h.js("() => { Math.random = () => 0.5; window.mimiBesuchJetzt(); }")    # 0.5: nicht pissig, will alles (35 %)
    h.warte_bis("() => !!document.querySelector('.mimi.mi-sit')", frist=4000)
    h.page.locator(".mimi").dispatch_event("click")
    h.page.wait_for_timeout(4500)
    h.page.locator(".mimi").dispatch_event("click")
    h.warte_bis("() => !!document.querySelector('.mimi-menue button.wunsch')")
    was = h.js("document.querySelector('.mimi-menue button.wunsch').dataset.mimi")
    h.page.locator(".mimi-menue button.wunsch").dispatch_event("click")
    h.warte_bis("(w) => JSON.parse(localStorage.getItem('mimi')).b[w] >= 99", was)
    assert not tisch.alle_fehler()


def test_mimi_pissig_in_ruhe_lassen(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _wegklicken(h)
    h.js("() => { window.mimiVertrauen(30); window.mimiStreich('pissig'); }")
    v0 = h.js("window.mimiVertrauen().vertrauen")
    for _ in range(3):
        h.js("() => window.mimiStreich('futter')")
        h.page.wait_for_timeout(300)
    h.warte_bis("(v) => window.mimiVertrauen().vertrauen === v - 1", v0)
    h.warte_bis("() => !document.querySelector('.mimi')", frist=15000)
    assert not tisch.alle_fehler()
