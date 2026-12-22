"""Vorschläge vom 22.12.2026 (2.0.84): Zonen im leeren Platz, dunkle Leiste mit
Karten, ruhige Zeilen, Anfragen als Blatt.

Mit BILDER=ordner legt der Test Bildschirmfotos ab."""
import os
from pathlib import Path

import pytest

from hilfe import KONTRAST_JS, voller_tisch

BILDER = os.environ.get("BILDER")
STANDARD = """() => localStorage.setItem('panelAnordnung', JSON.stringify({links: ['requests'], rechts: ['combat'],
  leiste: ['zones','message','geld','schiff','karte','bibliothek','connect','aufnahme','protokolle'], v: 2}))"""


def _bild(s, name):
    if BILDER:
        Path(BILDER).mkdir(parents=True, exist_ok=True)
        s.page.wait_for_timeout(500)
        s.page.screenshot(path=str(Path(BILDER) / name))


def _weg(s):
    for _ in range(5):
        b = s.page.locator("[data-act=dismiss-msg]")
        if b.count():
            try:
                b.first.click(timeout=1000)
            except Exception:  # noqa: BLE001
                pass
        s.page.wait_for_timeout(250)


def _figur(sl, name):
    return next(c["id"] for c in sl.state()["combatants"] if c["name"] == name)


def _standard_anordnung(sl):
    sl.js(STANDARD)
    sl.page.reload()
    sl.warte_bis("() => App.state && App.role === 'gm' && !!document.querySelector('.aktionsleiste')")


def test_laptop_zonen_leiste_zeilen(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    g = tisch.gm
    for r in sl.state()["requests"]:
        g({"type": "resolve_request", "id": r["id"], "apply": False})
    for name, zone in (("Tessa", 0), ("Pirat 1", 0), ("Pirat 2", 1), ("Möwe", 2)):
        g({"type": "set_zone", "id": _figur(sl, name), "zone": zone})
    _standard_anordnung(sl)
    p = sl.page
    # 1 Zonen füllen den leeren Platz, ohne Schließen-Knopf; rechts rückt nichts
    assert p.locator(".schublade[data-schublade=zones]").count() == 1
    assert p.locator("[data-act=schublade-zu]").count() == 0
    kampf = "() => { const r = document.querySelector('details[data-sec=combat]').getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width)]; }"
    vorher = sl.js(kampf)
    p.locator(".sl-knopf[data-sec=geld]").click()
    sl.warte_bis("() => !!document.querySelector('.schublade[data-schublade=geld]')")
    assert p.locator(".schublade[data-schublade=zones]").count() == 0
    assert sl.js(kampf) == vorher
    p.locator("[data-act=schublade-zu]").click()
    sl.warte_bis("() => !!document.querySelector('.schublade[data-schublade=zones]')")
    assert sl.js(kampf) == vorher
    # Engster Fall für die Leiste: Gegner dran, Waffe und „Daneben" stehen mit drin
    g({"type": "set_active", "id": _figur(sl, "Piratenkapitän")})
    sl.warte_bis("() => document.querySelector('.al-name').textContent.includes('Piratenkap')")
    # Namen ganz lesbar, nichts ragt über den Rand
    for breite in (1920, 1400, 1366):
        p.set_viewport_size({"width": breite, "height": 900})
        p.wait_for_timeout(400)
        _bild(sl, f"sl_{breite}.png")
        kurz = sl.js("""() => [...document.querySelectorAll('.zkt-zelle:not(.kompakt) .tname')]
          .filter(e => { const r = e.getBoundingClientRect(), z = e.closest('.zkt-zelle').getBoundingClientRect();
            return e.scrollWidth > e.clientWidth + 1 || r.left < z.left - 1 || r.right > z.right + 1; })
          .map(e => e.textContent + ' ' + Math.round(e.getBoundingClientRect().width) + '/' + e.closest('.zkt-zelle').clientWidth)""")
        assert not kurz, (breite, kurz)
        # Auch im Gegnerzug (Waffe steht in der Leiste) bleiben beide Namen ganz
        assert sl.js("""() => [...document.querySelectorAll('.al-name, .al-naechster, .al-naechster b')]
          .every(e => e.scrollWidth <= e.clientWidth + 1)"""), breite
        assert sl.js("() => { const z = document.querySelector('.zkt'); return z.scrollWidth <= z.clientWidth + 1; }")
        sl.kein_waagrechtes_scrollen(str(breite))
    # 2 Leiste: Karte von jetzt und danach, dunkel und lesbar
    assert p.locator(".aktionsleiste .al-karte.jetzt svg").count() == 1
    assert p.locator(".aktionsleiste .al-karte.danach svg").count() == 1
    schlecht = [k for k in sl.js(KONTRAST_JS) or [] if "al-" in str(k) or "aktionsleiste" in str(k)]
    assert not schlecht, schlecht
    # 3 Zeilen: Stern statt Kasten, kein „danach" mehr in der Liste
    zeile = p.locator(".combatant").filter(has_text="Tessa").first
    assert zeile.locator(".wc-stern").count() == 1
    assert "WILDCARD" not in zeile.inner_text().upper() and p.locator(".naechster-tag").count() == 0
    # Schwebende Fenster der Leiste bleiben lesbar
    p.locator("[data-act=leiste-mehr]").click()
    p.wait_for_selector(".al-mehr-menue")
    _bild(sl, "sl_mehr.png")
    p.locator("[data-act=leiste-mehr]").click()
    p.locator("[data-act=treffer-wahl]").click()
    p.wait_for_selector(".al-treffer")
    _bild(sl, "sl_treffer.png")
    p.locator(".al-treffer [data-act=treffer-wahl]").click()
    # Nach dem Kampf ist der Platz wieder frei
    g({"type": "end_combat"})
    sl.warte_bis("() => !document.querySelector('.schublade')")


@pytest.mark.parametrize("groesse", ["iphone", "klein"])
def test_handy_anfragen_blatt(tisch, groesse):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", groesse), ("Korgo", "iphone")))
    h, g = hs[0], tisch.gm
    _weg(h)
    andere = _figur(sl, "Korgo")
    g({"type": "set_active", "id": andere})
    h.js("() => gmActionOrPlayer({type: 'reveal'})")
    h.page.wait_for_timeout(600)
    # Blatt: nichts in der Seite rückt, alle Knöpfe sichtbar
    lage = "() => Math.round(document.querySelector('[data-act=toggle-req-mode]').getBoundingClientRect().y + scrollY)"
    hoehe = "() => document.documentElement.scrollHeight"
    vorher = [h.js(lage), h.js(hoehe)]
    h.klick("[data-act=toggle-req-mode]")
    h.warte_bis("() => !!document.querySelector('.req-blatt')")
    h.page.wait_for_timeout(400)
    assert [h.js(lage), h.js(hoehe)] == vorher
    draussen = h.js("""() => [...document.querySelectorAll('.req-raster button')].filter(b => {
      const r = b.getBoundingClientRect(); return r.top < 0 || r.bottom > innerHeight || r.height < 40; }).map(b => b.textContent.trim())""")
    assert not draussen, draussen
    _bild(h, f"blatt_{groesse}.png")
    # Zurück-Geste schließt nur das Blatt
    h.page.go_back()
    h.warte_bis("() => !document.querySelector('.req-blatt') && !!document.querySelector('.handy-reiter')")
    # Anfragen schickt und schließt
    n = len(sl.state()["requests"])
    h.klick("[data-act=toggle-req-mode]")
    h.page.locator(".req-raster button", has_text="Wunde").first.click()
    h.warte_bis("() => !document.querySelector('.req-blatt')")
    sl.warte_bis("(n) => App.state.requests.length === n + 1", n)
