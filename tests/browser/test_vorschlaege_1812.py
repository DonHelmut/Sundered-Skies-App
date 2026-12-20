"""Vorschlag 18.12.2026 (Kalle: C): Angriffs-Fenster als Duell-Karte.

Dunkle Messing-Karte statt cremefarbenem Kasten, Angreifer ⚔ Ziel als
Medaillons, Parade/Robustheit als Schilde, Schadens-Leiter mit Nadel und
sechs Kacheln in einer Reihe - jede zeigt die Folge (Wunden-Punkte, neue
glimmen, AUS-Stempel), der Vorschlag leuchtet.
Mit BILDER=<Ordner> entstehen nebenbei Screenshots (gebaut/)."""
import os
from pathlib import Path

from conftest import Seite
from hilfe import KONTRAST_JS

BILDER = os.environ.get("BILDER")


def _bild(s, name):
    if not BILDER:
        return
    Path(BILDER).mkdir(parents=True, exist_ok=True)
    s.page.wait_for_timeout(500)
    s.page.screenshot(path=str(Path(BILDER) / name))


def _schaden(sl, v):
    sl.js("""(v) => { const el = document.getElementById('angriff-schaden'); el.value = v;
        el.dispatchEvent(new Event('input', {bubbles: true})); el.blur(); }""", str(v))
    sl.page.wait_for_timeout(400)


def _kacheln(sl):
    return sl.js("""() => [...document.querySelectorAll('.ad-kachel')].map(k => ({
        t: k.querySelector('.ad-k-titel').textContent.trim(),
        vor: k.classList.contains('vorschlag'),
        aus: !!k.querySelector('.ad-aus'),
        voll: k.querySelectorAll('.ad-folge i.voll').length,
        neu: k.querySelectorAll('.ad-folge i.neu').length,
        hoehe: Math.round(k.getBoundingClientRect().top)}))""")


def test_duell_karte(tisch):
    ctx = tisch.browser.new_context(viewport={"width": 1366, "height": 768},
                                    device_scale_factor=2 if BILDER else 1, locale="de-DE")
    sl = Seite(ctx, ctx.new_page(), "SL")
    tisch.seiten.append(sl)
    sl.goto(tisch.url)
    sl.warte_bis("() => App.state && App.role === 'gm'")
    tisch._sl = sl
    hs = [tisch.handy(n, "iphone") for n in ("Tessa", "Korgo")]
    g = tisch.gm
    g({"type": "set_kampfhilfe", "name": "schadenRechnen", "on": True})
    g({"type": "bestiary_upsert", "name": "Bootsmann Krell", "isWildCard": True,
       "parade": 6, "robustheit": 8, "panzer": 2})
    sl.warte_bis("() => App.state.bestiary.length === 1")
    g({"type": "add_npc_from_bestiary", "id": sl.state()["bestiary"][0]["id"]})
    g({"type": "add_npc", "name": "Wolkenpirat", "count": 2})
    g({"type": "new_round", "runde": sl.state()["round"]})
    sl.page.wait_for_timeout(2500)
    st = sl.state()
    ziel = next(c["id"] for c in st["combatants"] if c["name"] == "Bootsmann Krell")
    g({"type": "set_status", "id": ziel, "wounds": 1})
    tessa = hs[0]
    cid = tessa.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    g({"type": "set_active", "id": cid})
    g({"type": "release"})
    tessa.warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", cid)
    tessa.js("(z) => gmAction({type: 'request', kind: 'attack', detail: {targetId: z}, label: '⚔'})", ziel)
    sl.warte_bis("() => !!document.querySelector('.ad-karte')")

    # Duell: beide Namen, Schilde mit Parade/Robustheit (Panzer klein).
    txt = sl.js("() => document.querySelector('.ad-karte').innerText")
    assert "Tessa" in txt.title() or "TESSA" in txt, txt
    schilde = sl.js("() => [...document.querySelectorAll('.ad-schild')].map(s => s.textContent)")
    assert schilde[0].endswith("6") and "8" in schilde[1] and "(2)" in schilde[1], schilde

    # 17 gegen R 8 → +2; Wild Card mit 1 Wunde: +2 → 3 Wunden (1 voll, 2 neu),
    # +3 → 4. Wunde = AUS. Alle sechs Kacheln in einer Reihe.
    _schaden(sl, 17)
    k = _kacheln(sl)
    assert [x["t"] for x in k] == ["Daneben", "Kein Schaden", "Erfolg", "+1", "+2", "+3"], k
    assert [x["t"] for x in k if x["vor"]] == ["+2"], k
    assert len({x["hoehe"] for x in k}) == 1, k
    assert k[4]["voll"] == 1 and k[4]["neu"] == 2 and not k[4]["aus"], k
    assert k[5]["aus"] and not k[3]["aus"], k
    assert sl.js("() => !!document.querySelector('.ad-kerbe.an') && !!document.querySelector('.ad-nadel')")
    _bild(sl, "1_duell_17.png")

    # Lesbar im dunklen Look (≥ 3:1) - auch auf der Kachel mit Vorschlag.
    assert sl.js(KONTRAST_JS, ".ad-karte") == []

    # Über +3 Steigerungen: letzte Kachel wird +4 und leuchtet.
    _schaden(sl, 25)
    k = _kacheln(sl)
    assert k[5]["t"] == "+4" and k[5]["vor"] and k[5]["aus"], k
    _bild(sl, "2_duell_25_aus.png")

    # Zug-Ende-Schalter steuert weiter App.angriffZugEnde.
    vorher = sl.js("() => App.angriffZugEnde")
    sl.klick(".ad-schalter")
    sl.warte_bis("(v) => App.angriffZugEnde === !v", vorher)

    # Ohne Kampfhilfe: Duell + Kacheln, keine Leiter.
    g({"type": "set_kampfhilfe", "name": "schadenRechnen", "on": False})
    sl.warte_bis("() => !document.querySelector('.ad-leiter') && document.querySelectorAll('.ad-kachel').length === 6")
    _bild(sl, "3_ohne_schaden.png")

    # Kachel trägt ein: +1 → 2 Wunden am Ziel, Fenster zu.
    sl.klick(".ad-kachel[data-stg='1']")
    sl.warte_bis("(z) => App.state.combatants.find(c => c.id === z).status.wounds === 2", ziel)
    sl.warte_bis("() => !document.querySelector('.ad-karte')")
