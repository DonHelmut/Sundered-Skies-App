"""23.12.2026 (Kalle: 1, 2, 3, 5): Notizen-Themen in einer Reihe, leerer Fater
klein ohne Erklärtext, schlanke Aufdecken-Leiste, „Anordnung zurücksetzen" im Menü."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        b = h.page.locator("[data-act=dismiss-msg], .br-gelesen")
        if b.count():
            try:
                b.first.click(timeout=1000)
            except Exception:  # noqa: BLE001
                pass
        h.page.wait_for_timeout(250)


def test_handy_aenderungen(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    h = hs[0]
    _weg(h)
    # 1: alle leeren Themen in EINER Reihe (auch bei 320 px)
    h.reiter("notizen")
    h.warte_bis("() => !!document.querySelector('.nd-leiste')")
    reihen = h.js("() => new Set([...document.querySelectorAll('.nd-leer')].map(e => Math.round(e.getBoundingClientRect().top))).size")
    assert reihen == 1
    # 2: kein Erklärtext, leerer Fater flach
    h.reiter("geld")
    h.warte_bis("() => !!document.querySelector('.g-zeile[data-art=fater]')")
    assert "Schicksal" not in h.js("() => document.body.innerText")
    assert h.js("() => document.querySelector('.g-zeile.g-null[data-art=fater]') !== null")
    # 3: Aufdecken-Leiste schlank in Nicht-Kampf-Reitern, im Kampf groß
    leiste = "() => (document.querySelector('.daumen-leiste') || {className: ''}).className"
    if "daumen-leiste" in h.js(leiste):
        assert "schlank" in h.js(leiste)
        h.reiter("kampf")
        assert "schlank" not in h.js(leiste)
    assert not h.fehler, h.fehler


def test_sl_anordnung_im_menue(tisch):
    sl, hs = voller_tisch(tisch)
    sl.js("""() => localStorage.setItem('panelAnordnung', JSON.stringify({
      links: ['message', 'geld', 'zones', 'bibliothek', 'connect', 'aufnahme', 'protokolle', 'schiff'],
      rechts: ['combat'], leiste: [] }))""")
    sl.page.reload()
    sl.warte_bis("() => !!document.querySelector('.kopf-menue summary')", frist=10000)
    assert sl.js("() => !document.querySelector('.sl-kopf > div > [data-act=anordnung-zuruecksetzen]')")
    sl.klick(".kopf-menue summary")
    assert sl.js("() => !!document.querySelector('.kopf-menue [data-act=anordnung-zuruecksetzen]')")
    assert not sl.fehler, sl.fehler
