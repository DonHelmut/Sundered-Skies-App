"""Morgenrunde 15.12.2026 – Kalle: „Alle Vorschläge bauen“.
A Kampfzonen dicht (leere Zonen am Handy als Messing-Kerbe),
B Misch-Moment (Rundenband nach Joker zeigt den gemischten Stapel),
C Ausgeschaltet am Handy (gefallene Karte, kein Aufdecken-Knopf, Aufwachen).
Mit BILDER=<ordner> legt der Test Screenshots ab (für Kalle)."""
import os
from pathlib import Path

from hilfe import voller_tisch

BILDER = os.environ.get("BILDER")


def _bild(h, name):
    if BILDER:
        Path(BILDER).mkdir(parents=True, exist_ok=True)
        h.screenshot(path=str(Path(BILDER) / name))


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _zu_zonen(h):
    h.js("() => { const z = document.querySelector('.zones-target'); window.scrollTo(0, z.getBoundingClientRect().top + scrollY - 160); }")
    h.page.wait_for_timeout(300)


def test_kampfzonen_dicht(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _weg(h)
    h.reiter("kampf")
    h.warte_bis("() => !!document.querySelector('.zones-target.zd-an .zd-kerbe')")
    # Ziele beim Bewegen bleiben große Zeilen, nur leere ohne Ziel werden Kerbe.
    assert len(h.js("() => [...document.querySelectorAll('[data-act=zone-goto]')]")) == 3
    assert not h.js("() => document.querySelector('.zd-kerbe [data-act=zone-goto]')")
    _zu_zonen(h)
    _bild(h, "A_zonen_dicht_dran.png")
    # SL hat die Zonen-Karte (seit 2.0.78): keine Kerbe, 10 Zellen als Ablageziele.
    assert not sl.js("() => document.querySelector('.zd-kerbe')")
    assert sl.js("() => document.querySelectorAll('.zones-target .zkt-zelle[data-zone]').length") == 10
    # Schon bewegt: nur noch besetzte Zonen groß, der Rest Kerbe.
    h.locator("[data-act=zone-goto][data-tz='2']").click()
    h.warte_bis("() => !!document.querySelector('.zone-band.confirming')")
    h.locator("[data-act=zone-goto][data-tz='2']").click()
    h.warte_bis("() => !document.querySelector('[data-act=zone-goto]')")
    voll = h.js("() => document.querySelectorAll('.zones-target .zone-band').length")
    besetzt = h.js("() => document.querySelectorAll('.zones-target .zone-band:not(.empty)').length")
    assert voll == besetzt
    assert "Nahbereich" in h.js("() => document.querySelector('.zones-target').innerText")
    _zu_zonen(h)
    _bild(h, "A_zonen_dicht_bewegt.png")
    h.kein_waagrechtes_scrollen("Zonen dicht")


def test_misch_moment_nach_joker(tisch, server):
    sl = tisch.sl()
    h = tisch.handy("Tessa", "iphone")
    g = tisch.gm
    g({"type": "add_npc", "name": "Pirat", "count": 1})
    g({"type": "new_round", "runde": 0})
    pirat = sl.js("App.state.combatants.find(c => c.kind === 'npc').id")
    for _ in range(80):
        if sl.js("(i) => (App.state.combatants.find(c => c.id === i).card || {}).suit", pirat) == "joker":
            break
        g({"type": "redraw", "id": pirat})
    h.warte_bis("() => App.state.reshuffleNext === true")
    _weg(h)
    runde = sl.state()["round"]
    g({"type": "new_round", "runde": runde})
    h.warte_bis("() => !!document.querySelector('.mi-band')", frist=4000)
    sl.warte_bis("() => !!document.querySelector('.mi-band')", frist=4000)
    assert "NEU GEMISCHT" in h.js("() => document.querySelector('.mi-band').innerText").upper()
    h.js("() => document.getAnimations().forEach(a => { const t = a.effect && a.effect.target; if (t && t.closest && t.closest('.mi-band')) { a.pause(); a.currentTime = 2050; } })")
    _bild(h, "B_misch_moment.png")
    # Nächste Runde ohne Joker davor: schlichtes Band.
    h.warte_bis("() => App.state.reshuffleNext === false")
    if not sl.js("App.state.jokerActive"):
        g({"type": "new_round", "runde": sl.state()["round"]})
        h.warte_bis("() => !!document.querySelector('.runden-band') || App.state.reshuffleNext", frist=4000)


def test_ausgeschaltet_am_handy(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Korgo", "iphone"), ("Tessa", "klein")))
    g = tisch.gm
    h = hs[0]
    _weg(h)
    h.reiter("kampf")
    k = h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    g({"type": "set_status", "id": k, "wounds": 3, "out": True})
    h.warte_bis("() => !!document.querySelector('#bigcard .ko-plakette')")
    assert h.js("() => document.querySelectorAll('#bigcard .ko-wunden i').length") == 3
    assert not h.js("() => document.querySelector('[data-act=daumen-aufdecken]')")
    assert not h.js("() => document.querySelector('#bigcard .tap-hint')")
    h.js("() => document.querySelector('#bigcard').scrollIntoView({block: 'center'})")
    h.page.wait_for_timeout(1800)      # Rundenband vom Austeilen ist durch
    _bild(h, "C_ausgeschaltet.png")
    # Fremde Handys: keine Plakette (nur die eigene große Karte).
    assert not hs[1].js("() => document.querySelector('.ko-plakette')")
    # SL heilt -> Aufwachen: grünes Band, Karte richtet sich auf.
    g({"type": "apply_heal", "id": k})
    h.warte_bis("() => !!document.querySelector('.ko-wach-band')", frist=4000)
    assert "WIEDER AUF DEN BEINEN" in h.js("() => document.querySelector('.ko-wach-band').innerText").upper()
    assert not h.js("() => document.querySelector('#bigcard .ko-plakette')")
    h.page.wait_for_timeout(500)
    _bild(h, "C_wieder_auf_den_beinen.png")
