"""📲 „Als App aufs Handy": Streifen einmal, Anleitung iPhone/Android (09.11.2026)."""


def test_streifen_einmal_und_anleitung(tisch):
    tisch.sl()
    h = tisch.handy("Mira")
    # Das Test-Chromium ist weder iPhone noch Android - Gerät vorgeben.
    h.js("() => { window.alsAppGeraet = () => 'ios'; alsAppStreifenPruefen(); }")
    h.warte_bis("() => document.getElementById('als-app-streifen')")
    h.klick(".als-app-los")
    assert "Zum Home-Bildschirm" in h.text()
    h.klick(".als-app-reiter[data-geraet=android]")
    assert "Zum Startbildschirm hinzufügen" in h.text()
    h.page.keyboard.press("Escape")
    # Nach „So geht's" nie wieder.
    assert h.js("() => localStorage.getItem('alsAppHinweisZu')") == "1"
    h.js("() => alsAppStreifenPruefen()")
    assert not h.js("() => !!document.getElementById('als-app-streifen')")


def test_kein_knopf_und_streifen_beim_sl(tisch):
    sl = tisch.sl()
    sl.js("() => { window.alsAppGeraet = () => 'ios'; alsAppStreifenPruefen(); }")
    assert not sl.js("() => !!document.getElementById('als-app-streifen')")
    assert not sl.page.locator("[data-act=als-app]").is_visible()
    assert tisch.alle_fehler() == []


DDG = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
       "Version/4.0 Chrome/131.0 Mobile DuckDuckGo/5 Safari/537.36")
CHROME = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
          "Chrome/131.0 Mobile Safari/537.36")


def _als(seite, ua):
    seite.page.add_init_script(f"Object.defineProperty(navigator, 'userAgent', {{get: () => {ua!r}}});")
    seite.page.reload()
    seite.warte_bis("() => App.state && App.role === 'player'")


def test_falscher_browser_warnt_nur_dort(tisch):
    """Variante B (Kalle 29.11.2026): DuckDuckGo/Kamera-Browser bekommen auf der
    Beitrittsseite „In Chrome öffnen" - Chrome selbst nichts."""
    tisch.sl()
    ddg = tisch.handy_offen("iphone", "DDG")
    _als(ddg, DDG)
    assert "Ente kann nicht App" in ddg.text() and "Samsung Internet" in ddg.text()
    assert ddg.page.locator("[data-act=in-chrome]").is_visible()
    ddg.klick("[data-act=adresse-kopieren]")
    chrome = tisch.handy_offen("iphone", "Chrome")
    _als(chrome, CHROME)
    assert not chrome.page.locator(".browser-warnung").count()
    assert not tisch.alle_fehler()


def test_vollbild_schalter_und_knopf_am_android(tisch):
    """Variante C: Vollbild nimmt die Adressleiste weg (ohne HTTPS bleibt sie
    sonst in jedem Android-Browser)."""
    tisch.sl()
    h = tisch.handy("Tessa")
    _als(h, CHROME)
    h.warte_bis("() => App.joined && App.myPlayerId")
    h.js("() => alsAppAnleitung('android')")
    h.klick("[data-act=vollbild-an]")
    assert h.js("localStorage.getItem('vollbild')") == "1"
    h.warte_bis("() => !document.querySelector('.app-dialog-hg')")
    h.klick("#skin-gear")
    schalter = h.page.locator("[data-act=toggle-vollbild]")
    assert schalter.is_checked()
    h.klick(".es-schalter-zeile:has([data-act=toggle-vollbild])")
    assert h.js("localStorage.getItem('vollbild')") == "0"
    assert not tisch.alle_fehler()


def test_kein_vollbild_am_iphone(tisch):
    tisch.sl()
    h = tisch.handy("Mira")
    h.klick("#skin-gear")
    assert not h.page.locator("[data-act=toggle-vollbild]").count()
