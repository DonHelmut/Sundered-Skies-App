"""Vorschlag 20.12.2026 (Kalle: B): Talent-Fächer beim Aufdecken.

Mit Sehr Kühler Kopf/Kühler Kopf/Zögerlich/Schnell fächern alle gezogenen
Karten auf einmal auf, die schwächeren bekommen ein Messing-Siegel (✕ bzw.
≤5) und fallen weg, die behaltene wächst auf den Platz der großen Karte.
Vorher liefen die verworfenen Karten nacheinander über die Karte (bis ~7 s).
Ein Joker bekommt keinen Fächer, sondern seine volle Show.
Mit BILDER=<Ordner> entstehen nebenbei Screenshots (gebaut/)."""
import os
from pathlib import Path

BILDER = os.environ.get("BILDER")
MEIN = "App.state.combatants.find(c => c.playerId === App.myPlayerId)"


def _bild(s, name, ms=None):
    if not BILDER:
        return
    Path(BILDER).mkdir(parents=True, exist_ok=True)
    if ms is not None:
        # Fächer an einer festen Stelle anhalten, damit das Bild stimmt.
        s.page.evaluate("(t) => document.getAnimations().forEach(a => { const z = a.effect && a.effect.target;"
                        " if (z && z.closest && z.closest('.tf-hg')) { a.pause(); a.currentTime = t; } })", ms)
    s.page.screenshot(path=str(Path(BILDER) / name))


def _austeilen_bis(tisch, sl, h, passt):
    for _ in range(150):
        tisch.gm({"type": "new_round", "runde": sl.state()["round"]})
        h.warte_bis(f"() => !!{MEIN}.card")
        draw = h.js(f"{MEIN}.draw") or []
        if passt(draw):
            return draw
    raise AssertionError("passende Ziehung kam nie")


def _talente(h, liste):
    h.js(f"(tl) => gmAction({{type: 'talents_update', id: {MEIN}.id, talents: tl,"
         " gluck: false, grosses_gluck: false})", liste)
    h.warte_bis(f"(tl) => JSON.stringify({MEIN}.talents) === JSON.stringify(tl)", liste)


def _aufdecken(h):
    h.warte_bis("() => !(App.revealLockUntil > Date.now()) && !!document.querySelector('.flip.await-tap')",
                frist=8000)
    h.klick(".flip.await-tap")


def test_talent_faecher(tisch):
    sl = tisch.sl()
    groesse = "iphone"
    if BILDER:
        # Scharfe Bilder: eigenes Handy mit deviceScaleFactor 2.
        from conftest import Seite
        ctx = tisch.browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                        is_mobile=True, has_touch=True, locale="de-DE")
        ctx.add_cookies([{"name": "swi_test_rolle", "value": "spieler", "url": tisch.url}])
        tisch.gm({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
        h = Seite(ctx, ctx.new_page(), "Tessa")
        tisch.seiten.append(h)
        h.goto(tisch.url)
        h.warte_bis("() => App.state && App.role === 'player'")
        h.page.wait_for_timeout(600)
        h.page.locator("[data-act=join-als]:has-text('Tessa')").first.click(timeout=20000)
        h.warte_bis(f"() => !!App.myPlayerId && !!{MEIN}")
    else:
        h = tisch.handy("Tessa", groesse)
    klein = tisch.handy("Korgo", "klein")
    tisch.gm({"type": "add_npc", "name": "Wolkenpirat", "count": 3})
    _talente(h, ["sehr_kuehler_kopf", "schnell"])

    # Drei Auswahl-Karten ohne Joker, bei Pech dazu Schnell-Nachzieher (≤5 auf
    # allen drei ist selten - darauf zu warten machte den Test wacklig).
    draw = _austeilen_bis(tisch, sl, h, lambda d: len(d) >= (4 if BILDER else 3) and not any(k["rank"] == "JOKER" for k in d))
    n = len(draw)
    _aufdecken(h)
    h.warte_bis("(n) => document.querySelectorAll('.tf-hg .tf-karte').length === n", n, frist=3000)
    f = h.js("""() => ({
        bleibt: document.querySelectorAll('.tf-karte.bleibt').length,
        weg: document.querySelectorAll('.tf-karte.weg').length,
        siegel: [...document.querySelectorAll('.tf-siegel')].map(s => s.textContent),
        plakette: document.querySelector('.tf-plakette').textContent,
        alteSchilder: document.querySelectorAll('.discard-tag, .discard-ghost').length,
        breit: document.documentElement.scrollWidth <= innerWidth + 1})""")
    assert f["bleibt"] == 1 and f["weg"] == n - 1, f
    assert f["siegel"].count("≤5") == n - 3 and f["siegel"].count("✕") == 2, f
    assert f["plakette"] == "Sehr Kühler Kopf" + (" · Schnell" if n > 3 else ""), f
    assert f["alteSchilder"] == 0 and f["breit"], f
    _bild(h, "1_faecher.png", 1050)
    _bild(h, "2_bleibt.png", 1600)
    # Nach ~3 s: Fächer weg, die echte Karte liegt offen und sichtbar da.
    h.warte_bis("() => !document.querySelector('.tf-hg')", frist=5000)
    h.warte_bis("() => { const f = document.querySelector('#bigcard .flip');"
                " return f && f.classList.contains('revealed') && getComputedStyle(f).visibility === 'visible'; }",
                frist=3000)
    cid = h.js(MEIN + ".id")
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).revealed", cid)
    if BILDER:
        h.page.wait_for_timeout(2500)   # Joker-Lohn o. Ä. von Korgos Zügen abklingen lassen
    _bild(h, "3_danach.png")
    assert h.js(f"{MEIN}.card.id") in [k["id"] for k in draw]

    # Kleines Handy mit Kühler Kopf: der Fächer bleibt im Bild (kein Seitwärts-Scrollen).
    _talente(klein, ["kuehler_kopf"])
    _austeilen_bis(tisch, sl, klein, lambda d: len(d) == 2 and not any(k["rank"] == "JOKER" for k in d))
    _aufdecken(klein)
    klein.warte_bis("() => document.querySelectorAll('.tf-hg .tf-karte').length === 2", frist=3000)
    klein.page.wait_for_timeout(1100)
    rand = klein.js("""() => [...document.querySelectorAll('.tf-karte')].map(k => {
        const r = k.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; })""")
    assert all(l >= -4 and r <= 324 for l, r in rand), rand
    assert klein.js("document.querySelector('.tf-plakette').textContent") == "Kühler Kopf"

    # Joker: kein Fächer, volle Show (Joker-Moment).
    _austeilen_bis(tisch, sl, klein, lambda d: len(d) == 2 and any(k["rank"] == "JOKER" for k in d))
    _aufdecken(klein)
    klein.page.wait_for_timeout(1200)
    assert not klein.js("!!document.querySelector('.tf-hg')")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
