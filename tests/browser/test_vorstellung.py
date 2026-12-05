"""🎙 Hallo-Runde (Kalle 04.12.2026, Variante B „Tischrunde"; vorher
Vorstellungsrunde 23.11.2026, Variante D): SL tippt einen Namen, eine Uhr
läuft (sonst 7 s) und endet von selbst, die Person sitzt dann abgehakt um die
Draufsicht. „+ Gast" für jemanden außerhalb der Initiative; sind alle
bekannt, zeigt die Klappe „✓ feste Plätze"."""
import os
import time

from hilfe import voller_tisch
from test_aufnahme_pause import FAKE_MIKRO, _aufnahme_panel_auf

BILD = os.environ.get("VORSTELLUNG_BILD")


def _offen(sl):
    return sorted(sl.page.eval_on_selector_all(
        ".hallo-offen [data-act=aufn-stimme]", "xs => xs.map(x => x.dataset.figur)"))


def test_hallo_runde_mit_uhr_gast_bis_feste_plaetze(tisch):
    sl, _ = voller_tisch(tisch)
    sl.js(FAKE_MIKRO)
    sl.js("() => { Hallo.dauer = 1500; }")
    _aufnahme_panel_auf(sl)
    sl.klick("[data-act=aufn-start]")
    sl.warte_bis("() => Aufn.rec && Aufn.rec.state === 'recording'")
    sl.warte_bis("() => !!document.querySelector('.aufn-stimmen[open]')")
    assert _offen(sl) == ["Korgo", "Spielleiter", "Tessa"]
    if BILD:
        sl.page.locator("details[data-sec=aufnahme]").screenshot(path=BILD.replace(".png", "_fehlt.png"))

    # Uhr läuft und endet von selbst: abgehakt am Tisch, nicht mehr unten.
    sl.klick(".hallo-offen [data-act=aufn-stimme][data-figur=Spielleiter]")
    sl.warte_bis("() => !!document.querySelector('.hallo-sitz.an[data-figur=Spielleiter] .hallo-uhr')")
    sl.warte_bis("() => !!document.querySelector('.hallo-sitz.ok[data-figur=Spielleiter]')", frist=5000)
    assert Aufn_hallo(sl)["Spielleiter"]["fertig"]
    # Den Laufenden nochmal tippen beendet ihn sofort.
    sl.js("() => { Hallo.dauer = 60000; }")
    sl.klick(".hallo-offen [data-act=aufn-stimme][data-figur=Tessa]")
    sl.warte_bis("() => !!document.querySelector('.hallo-sitz.an[data-figur=Tessa]')")
    if BILD:
        # So sieht es mit Connex aus: Bogen und Platz zeigen zur Ecke des Hallos.
        sl.js("() => { Hallo.winkel = 120; halloNeuZeichnen(); }")
        time.sleep(1.2)
        sl.page.locator("details[data-sec=aufnahme]").screenshot(path=BILD.replace(".png", "_laeuft.png"))
    sl.klick(".hallo-sitz.an[data-figur=Tessa]")
    sl.warte_bis("() => !!document.querySelector('.hallo-sitz.ok[data-figur=Tessa]')")
    sl.js("() => { Hallo.dauer = 1500; }")
    sl.klick(".hallo-offen [data-act=aufn-stimme][data-figur=Korgo]")
    sl.warte_bis("() => !!document.querySelector('.hallo-sitz.ok[data-figur=Korgo]')", frist=5000)
    assert "von" not in sl.page.locator(".aufn-stimmen summary").inner_text()
    assert _offen(sl) == []

    sl.klick("[data-act=aufn-gast]")
    sl.page.locator(".app-dialog-hg input").fill("Lena")
    sl.dialog_knopf("Hallo sagen")
    sl.warte_bis("() => !!document.querySelector('.hallo-sitz.ok[data-figur=Lena]')", frist=5000)
    assert "✓ feste Plätze" in sl.page.locator(".aufn-stimmen summary").inner_text()
    # Vier Plätze, keiner liegt auf dem anderen.
    boxen = sl.page.eval_on_selector_all(".hallo-sitz", "xs => xs.map(x => { const r = x.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })")
    assert len(boxen) == 4
    for i, a in enumerate(boxen):
        for b in boxen[i + 1:]:
            ueber = a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
            assert not ueber, boxen
    sl.kein_waagrechtes_scrollen("Hallo-Runde")
    if BILD:
        sl.page.locator(".aufn-stimmen").scroll_into_view_if_needed()
        time.sleep(0.6)
        sl.page.locator("details[data-sec=aufnahme]").screenshot(path=BILD)
    sl.js("() => aufnahmeBeenden()")
    sl.warte_bis("() => !Aufn.rec", frist=15000)
    assert tisch.alle_fehler() == []


def Aufn_hallo(sl):
    return sl.js("() => Aufn.status.aktiv.hallo")
