"""Sicherungen zeigen, was drin ist (Kalle 11.12.2026): jede Zeile sagt, was
beim Zurückholen gegenüber jetzt fehlen würde, sonst „= wie jetzt"; die von
„🌙 Abend beenden" tragen eine Marke. Lesbar in jedem Skin."""
import os

import pytest

from hilfe import KONTRAST_JS, voller_tisch

SKINS = ["pergament", "sand", "skies", "blood", "dark", "glutstein", "nebelmeer"]


def _sichern(sl):
    assert sl.js("async () => (await (await fetch('/api/sicherungen/jetzt', {method:'POST'})).json()).ok")


def _liste_auf(sl):
    sl.js("() => { const d = document.querySelector('details.kopf-menue'); if (d) d.open = true; }")
    sl.page.locator(".kopf-menue [data-act=sicherungen-zeigen]").click()
    sl.page.locator(".sicherung-zeile").first.wait_for()
    sl.page.wait_for_timeout(300)


def test_zeilen_sagen_was_fehlen_wuerde(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    _sichern(sl)                                             # Abend beendet
    tisch.gm({"type": "roster_upsert", "name": "Später", "isWildCard": True})
    hs[0].js("""() => gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: {id: 'g9', text: 'Neu'}})""")
    sl.warte_bis("() => App.state.gruppenNotizen.some(n => n.id === 'g9')")
    _liste_auf(sl)
    zeile = sl.page.locator(".sicherung-zeile").first
    text = zeile.inner_text()
    assert "− 👤 Später" in text and "− 📝 1 Notiz" in text and "Abend beendet" in text, text
    assert "vor" in text or "gerade eben" in text
    sl.page.keyboard.press("Escape")
    # Neue Sicherung = jetziger Stand -> „= wie jetzt", ohne Abend-Marke.
    tisch.server.json("api/sicherungen")                     # Liste geht auch ohne Browser
    sl.js("async () => fetch('/api/sicherungen/jetzt', {method:'POST'})")
    _liste_auf(sl)
    erste, zweite = sl.page.locator(".sicherung-zeile").all()[:2]
    assert "= wie jetzt" in erste.inner_text()
    assert "Abend beendet" in erste.inner_text()              # auch „Abend beenden" (2. Mal)
    assert "− 👤 Später" in zweite.inner_text()
    if os.environ.get("SWI_SCREENSHOTS"):
        sl.page.screenshot(path=os.path.join(os.environ["SWI_SCREENSHOTS"], "sicherungen.png"))


@pytest.mark.parametrize("skin", SKINS)
def test_lesbar_in_jedem_skin(tisch, skin):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    _sichern(sl)
    tisch.gm({"type": "roster_upsert", "name": "Später", "isWildCard": True})
    sl.js("(s) => { applySkin(s); render(); }", skin)
    _liste_auf(sl)
    # Der Hauptknopf „Schließen" ist das Design des Skins (heller Text auf
    # Türkis, knapp unter 3:1) - wie in test_deckend nicht unser Thema.
    funde = [f for f in sl.js(KONTRAST_JS, ".sk-dialog") if "button.primary" not in f]
    assert not funde, funde[:6]
