"""Seitenhiebe (Kalle 29.11.2026): selten, zufällig, nie im Logbuch."""

WHATSAPP = ("Mozilla/5.0 (Linux; Android 10; SM-A505F; wv) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Version/4.0 Chrome/131.0 Mobile Safari/537.36 WhatsApp/2.24")


def _immer(seite):
    # Würfel immer „ja", erster Spruch der Liste, Tagessperre leer.
    seite.js("() => { window.spruchZufall = () => 0; localStorage.removeItem('spruch-figur'); localStorage.removeItem('spruch-sl'); }")


def test_figur_spruch_beim_einwaehlen(tisch):
    tisch.sl()
    h = tisch.handy_offen("iphone", "Naxor")
    _immer(h)
    knopf = h.page.locator("[data-act=join-modus][data-modus=neu]")
    if knopf.count():
        knopf.first.click()
    h.fill("#joinneu", "Naxor")
    h.klick("[data-act=join-neu]")
    h.warte_bis("() => (document.getElementById('toast') || {}).textContent?.includes('Würfel zittern')", frist=6000)
    # Gleicher Tag: kein zweites Mal.
    assert h.js("() => spruchHeuteSchon('figur')")
    assert not tisch.alle_fehler()


def test_unbekannte_figur_kein_spruch(tisch):
    tisch.sl()
    h = tisch.handy_offen("iphone", "Tessa")
    assert h.js("() => figurSpruch('Tessa')") == ""
    # Zufällig aus der Liste – nicht auf den Anfang prüfen, sonst fällt der
    # Test bei Sprüchen wie „Drakin eingewählt …" zufällig durch.
    assert h.js("() => SPRUECHE.figur.razgar.includes(figurSpruch('Razgar von Jendrichingen'))")


def test_abend_starten_mit_hieb(tisch):
    sl = tisch.sl()
    _immer(sl)
    sl.js("() => { abendStarten(); }")   # nicht abwarten - das Fenster bleibt offen
    sl.warte_bis("() => !!document.querySelector('.app-dialog-hg')")
    assert "Maultaschen-Kritik" in sl.page.locator(".app-dialog-hg").inner_text()
    sl.dialog_knopf("Abbrechen")
    sl.warte_bis("() => !document.querySelector('.app-dialog-hg')")
    # Würfel „nein": kein Zusatz.
    sl.js("() => { window.spruchZufall = () => 0.9; abendStarten(); }")
    sl.warte_bis("() => !!document.querySelector('.app-dialog-hg')")
    assert "Maultaschen" not in sl.page.locator(".app-dialog-hg").inner_text()
    sl.dialog_knopf("Abbrechen")


def test_whatsapp_eigener_hieb(tisch):
    tisch.sl()
    h = tisch.handy_offen("iphone", "WA")
    h.page.add_init_script(f"Object.defineProperty(navigator, 'userAgent', {{get: () => {WHATSAPP!r}}});")
    h.page.reload()
    h.warte_bis("() => App.state && App.role === 'player'")
    assert "WhatsApp ist Chat" in h.text()
    assert h.page.locator("[data-act=in-chrome]").is_visible()
