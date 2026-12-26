"""Zugband (22.12.2026): in Bogen, Geld, Notizen … Karte des Aktiven und wie
viele noch vor einem sind. Mit BILDER=ordner legt der Test Bilder ab."""
import os
from pathlib import Path

from hilfe import KONTRAST_JS, voller_tisch

BILDER = os.environ.get("BILDER")
HOEHE = "() => document.querySelector('.dran-leiste').getBoundingClientRect().height"
BAND = "() => (document.querySelector('.zugband') || {}).innerText || ''"


def _bild(h, name):
    if BILDER:
        Path(BILDER).mkdir(parents=True, exist_ok=True)
        h.page.wait_for_timeout(500)
        h.page.screenshot(path=str(Path(BILDER) / name))


def _weg(h):
    for _ in range(4):
        b = h.page.locator("[data-act=dismiss-msg], .br-gelesen")
        if b.count():
            try:
                b.first.click(timeout=1000)
            except Exception:  # noqa: BLE001
                pass
        h.page.wait_for_timeout(250)


def test_zugband_in_den_reitern(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    h = hs[0]
    g = tisch.gm
    _weg(h)
    h.reiter("bogen")
    # Aktiv ist Zufall: ein anderer als Tessa muss dran sein, sonst gibt es kein Band.
    ich = h.js("() => myCombatant().id")
    andere = [c["id"] for c in sl.state()["combatants"] if not c.get("benched") and c["id"] != ich]
    g({"type": "set_active", "id": andere[0]})
    # Eigene Karte noch zu: Band schon da (26.12.2026), aber ohne Zahl - sonst
    # verriete sie den Platz.
    h.warte_bis("() => !!document.querySelector('.zugband')")
    assert h.page.locator(".zb-leer").count() == 1
    assert "noch verdeckt" in h.js(BAND) and " vor dir" not in h.js(BAND)
    assert h.js(KONTRAST_JS, ".zugband") == []
    hoehe = h.js(HOEHE)
    h.js("() => gmActionOrPlayer({type: 'reveal', id: myCombatant().id})")
    reihe = [c["id"] for c in sl.state()["combatants"] if not c.get("benched")]
    platz = reihe.index(ich)
    # Karten sind Zufall: Hat Tessa die beste, steht niemand vor ihr - dann
    # prüft der Test nur Höhe und Aussehen, sonst auch die Zahl.
    g({"type": "set_active", "id": reihe[1] if platz == 0 else reihe[0]})
    h.warte_bis("() => !!document.querySelector('.zugband') && !document.querySelector('.zb-leer')", frist=10000)
    for r in ("bogen", "geld", "notizen", "msgs", "gruppe"):
        h.reiter(r)
        h.warte_bis("() => !!document.querySelector('.zugband')")
        assert h.js(HOEHE) == hoehe, "Band ist höher als die Textzeile"
        h.kein_waagrechtes_scrollen(r)
    assert h.js(KONTRAST_JS, ".zugband") == []
    _bild(h, "band.png")
    if platz > 1:
        assert f"noch {platz} vor dir" in " ".join(h.js(BAND).split())
        g({"type": "set_active", "id": reihe[platz - 1]})
        h.warte_bis("() => /gleich du/.test((document.querySelector('.zugband') || {}).innerText || '')")
        _bild(h, "gleich.png")
    # Kampf-Reiter behält die Zug-Leiste.
    h.reiter("kampf")
    h.warte_bis("() => !document.querySelector('.zugband') && !!document.querySelector('.zl-handy')")
    # Selbst dran: wieder der goldene Balken.
    h.reiter("bogen")
    g({"type": "set_active", "id": ich})
    g({"type": "release"})
    h.warte_bis("() => !document.querySelector('.zugband')")
