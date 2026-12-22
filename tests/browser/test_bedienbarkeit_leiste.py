"""Bedienbarkeit 25.11.2026 (Kalle: „alles gut" zu 1–3):
1 Freigeben/Weiter stehen immer an derselben Stelle, „ist dran" statt Platz-Zahl.
2 ⋯ der Aktionsleiste schwebt mit Wörtern und schiebt nichts; ↶ Zurück, ⏳ Countdown.
3 ⋯-Feld an der Zeile mit Überschriften, Entfernen abgesetzt."""
import os
from pathlib import Path

from hilfe import voller_tisch

BILDER = os.environ.get("SWI_BEDIENBARKEIT_BILDER")


def _bild(seite, name, **kw):
    if BILDER:
        Path(BILDER).mkdir(parents=True, exist_ok=True)
        seite.screenshot(path=str(Path(BILDER) / name), **kw)


def test_leiste_feste_plaetze_und_woerter(tisch):
    sl, _ = voller_tisch(tisch)
    sl.page.set_viewport_size({"width": 1366, "height": 768})
    st = sl.state()
    spieler = next(c for c in st["combatants"] if c["name"] == "Tessa")
    gegner = next(c for c in st["combatants"] if c["name"] == "Pirat 1")

    # 1 Freigeben/Weiter: gleiche Stelle, egal wer dran ist
    orte = {}
    for wer in (spieler, gegner):
        tisch.gm({"type": "set_active", "id": wer["id"]})
        sl.warte_bis("(i) => App.state.activeId === i", wer["id"])
        # Die Leiste wartet auf laufende Karten-Animationen (pendingRender). Nur
        # 300 ms zu warten las je nach Karten noch die Leiste der vorigen Figur.
        sl.warte_bis("(n) => (document.querySelector('.al-name') || {}).textContent === n", wer["name"], frist=10000)
        orte[wer["name"]] = sl.js("""() => ['release', 'skip-turn'].map(a =>
            Math.round(document.querySelector(`.al-haupt [data-act=${a}]`).getBoundingClientRect().x))""")
        # Im Gegnerzug fällt „ist dran" unter 1500 px weg, damit die Namen ganz
        # bleiben (2.0.84) - dort sagt es die Karte.
        assert sl.page.locator(".al-ist-dran").is_visible() == (wer is spieler)
        _bild(sl, f"1_leiste_{wer['name'].replace(' ', '')}.png", clip={"x": 0, "y": 700, "width": 1366, "height": 68})
    assert orte["Tessa"] == orte["Pirat 1"], orte
    assert sl.page.locator(".al-platz").count() == 0

    # 2 Wörter statt Zeichen, ⋯ schiebt nichts
    assert "Zurück" in sl.page.locator("[data-act=undo]").inner_text()
    assert "Countdown" in sl.page.locator("[data-act=countdown]").inner_text()
    assert sl.page.locator(".combatant").filter(has_text="Tessa").locator(".wc-stern[title*=Wildcard]").count() == 1
    tisch.gm({"type": "set_active", "id": spieler["id"]})
    sl.warte_bis("(i) => App.state.activeId === i", spieler["id"])
    x = "() => Math.round(document.querySelector('[data-act=treffer-wahl]').getBoundingClientRect().x)"
    vorher = sl.js(x)
    sl.klick("[data-act=leiste-mehr]")
    sl.warte_bis("() => !!document.querySelector('.al-mehr-menue')")
    assert sl.js(x) == vorher
    text = sl.page.locator(".al-mehr-menue").inner_text()
    for wort in ("Angeschlagen", "K.O.", "Neue Karte", "Kampf-Einstellungen"):
        assert wort in text, text
    _bild(sl, "2_mehr.png")
    sl.klick(".al-mehr-menue [data-act=st-shaken]")
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).status.shaken", spieler["id"])
    assert sl.page.locator(".al-mehr-menue").count() == 1      # bleibt offen
    sl.page.mouse.click(750, 650)                              # leere Fläche
    sl.warte_bis("() => !document.querySelector('.al-mehr-menue')")
    # Kampf-Einstellungen aus dem ⋯-Menü: das Menü geht zu und verdeckt das
    # Fenster nicht mehr (Kalle 04.12.2026)
    sl.klick("[data-act=leiste-mehr]")
    sl.klick(".al-mehr-menue [data-act=leiste-einstellungen]")
    sl.warte_bis("() => !!document.querySelector('.al-einstellungen')")
    assert sl.page.locator(".al-mehr-menue").count() == 0
    sl.klick("[data-act=leiste-mehr]")                          # ⋯ wieder: Fenster zu
    sl.warte_bis("() => !document.querySelector('.al-einstellungen')")
    sl.klick("[data-act=treffer-wahl]")                        # Treffer: Menü zu
    sl.warte_bis("() => !document.querySelector('.al-mehr-menue')")
    sl.klick("[data-act=treffer-wahl]")

    # 3 ⋯-Feld an der Zeile
    sl.page.locator(".combatant").filter(has_text="Korgo").locator(".actions [data-act=zustand-umschalten]").click()
    sl.warte_bis("() => !!document.querySelector('.kontext-menue')")
    ueber = sl.js("() => [...document.querySelectorAll('.kontext-menue .km-ueber')].map(e => e.textContent)")
    assert ueber[:3] == ["Treffer – wie schlimm?", "Zustand", "Bennies"], ueber
    assert sl.page.locator(".kontext-menue .km-weg [data-act=remove-combatant]").count() == 1
    _bild(sl, "3_zeile.png")
    assert tisch.alle_fehler() == []


def test_beitritt_name_zuerst_kasse_anders_gleiche_woerter(tisch):
    """4 Spielername als Chip unter der Charakterwahl, 5 Gruppenkasse sieht
    anders aus als die Börse, 6 SL-Panels heißen wie am Handy."""
    sl, hs = voller_tisch(tisch)
    neu = tisch.handy_offen("se", "Neu")
    # Seit den Porträtkarten (17.12.2026) steht der Name als kleiner Chip
    # UNTER der Wahl (optional, wirkte oben wie eine Hürde); Tipp öffnet das Feld.
    neu.warte_bis("() => !!document.querySelector('.join-titel')")
    neu.klick("[data-act=join-name]")
    neu.warte_bis("() => document.activeElement && document.activeElement.id === 'joinname'")
    _bild(neu, "4_beitritt.png", full_page=True)

    h = hs[0]
    for _ in range(3):
        if h.page.locator("[data-act=dismiss-msg]").count():
            h.klick("[data-act=dismiss-msg]")
            h.page.wait_for_timeout(300)
    h.reiter("geld")
    assert h.page.locator(".g-kasse").count() == 0
    h.klick("[data-act=geld-konto][data-k=gruppe]")
    h.warte_bis("() => !!document.querySelector('.g-truhe.g-kasse')")
    assert "gehört allen" in h.page.locator(".g-kasse-kopf").inner_text().lower()
    h.kein_waagrechtes_scrollen("Gruppenkasse")
    _bild(h, "5_kasse.png")

    titel = sl.js("() => [...document.querySelectorAll('details.section > summary')].map(s => s.textContent).join(' | ')")
    for wort in ("Geld", "Aufnahme", "Chronik der Abende"):
        assert wort in titel, titel
    assert "Vermögen" not in titel and "Aufnahme & Protokoll" not in titel
    assert tisch.alle_fehler() == []
