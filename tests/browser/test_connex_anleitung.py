"""Connex-Anleitung (Kalle 02.12.2026, Variante B): Kapseln stumm → nur ein
Knopf in der Sitzplatz-Zeile, die drei Schritte mit Bildern im Fenster."""
import time

from test_aufnahme_pause import _aufnahme_panel_auf

STUMM = {"connex": True, "kapseln": False, "stumm": True, "treiber": False, "laden": None, "seite": "", "lizenz": ""}


def test_kapseln_stumm_knopf_oeffnet_bild_anleitung(tisch):
    sl = tisch.sl(1400, 900)
    _aufnahme_panel_auf(sl)
    html = sl.js("(e) => aufnSitzHtml({ richtung: { einrichtung: e } })", STUMM)
    assert "4 Kapseln stumm" in html and 'data-act="aufn-sitz-connex"' in html
    assert "Logo 5 s" not in html            # keine Erklärsätze mehr in der Zeile
    sl.js("() => { window._sitz = []; aufnSprache = (u, b) => _sitz.push(b.aktion); }")
    sl.js("() => { aufnSitzConnex(); }")  # nicht auf das Fenster warten
    sl.warte_bis("() => document.querySelectorAll('.app-dialog-hg .cx-schritt').length === 3")
    texte = sl.js("() => [...document.querySelectorAll('.cx-schritt')].map(e => e.textContent)")
    assert "Logo pulsiert" in texte[0] and "5 s" in texte[1] and "ruhig" in texte[2]
    assert sl.js("() => document.querySelectorAll('.cx-schritt svg').length") == 3
    # Nebeneinander, nicht umgebrochen (am SL-Laptop).
    ys = sl.js("() => [...document.querySelectorAll('.cx-schritt')].map(e => Math.round(e.getBoundingClientRect().top))")
    assert len(set(ys)) == 1
    sl.dialog_knopf("Erneut prüfen")
    time.sleep(0.3)
    assert sl.js("() => _sitz") == ["pruefen"]
