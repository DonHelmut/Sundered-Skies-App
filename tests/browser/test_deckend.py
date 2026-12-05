"""Schwebende Fenster decken (Kalle 05.12.2026): das ▾-Fenster „In den Kampf"
in der Bibliothek war fast durchsichtig – die Zeilen darunter schienen durch,
man sah die Optionen nicht. Ursache war die dunkle Schiff-Palette (2.0.41),
die --flaeche auf 5 % Deckkraft setzte; alles Schwebende malt sich damit.

Geprüft wird mit DURCHSICHTIG_JS (hilfe.py): jedes schwebende Fenster mit
Bedienelementen muss eine deckende Farbe oder einen Verlauf haben – in jedem
Skin, in Schublade und Spalte, nach jedem Knopf am SL-Laptop und am Handy."""
import pytest

from hilfe import DURCHSICHTIG_JS, KONTRAST_JS, kriechen, panel_auf, voller_tisch

SKINS = ["pergament", "sand", "skies", "blood", "dark", "glutstein", "nebelmeer"]


def _bibliothek_alle_aufklapper(sl):
    """Jeden Reiter der Bibliothek, darin jedes ▾ und ⋯ öffnen und prüfen."""
    funde = []
    for reiter in sl.js("() => [...document.querySelectorAll('[data-act=bib-reiter]')].map(b => b.dataset.reiter)"):
        sl.klick(f"[data-act=bib-reiter][data-reiter={reiter}]")
        for art in ("kampf", "menue"):
            knopf = sl.page.locator(f"[data-act=bib-pop][data-art={art}]")
            if not knopf.count():
                continue
            knopf.first.click()
            sl.warte_bis("() => !!document.querySelector('.bib-pop')")
            sl.page.wait_for_timeout(200)   # Einblenden abwarten
            funde += [(reiter, art, f) for f in sl.js(DURCHSICHTIG_JS)]
            sl.page.keyboard.press("Escape")
            sl.page.mouse.click(5, 890)
    return funde


@pytest.mark.parametrize("skin", SKINS)
def test_bibliothek_aufklapper_decken(tisch, skin):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    sl.js("(s) => { applySkin(s); localStorage.setItem('panelAnordnung', JSON.stringify(STANDARD_ANORDNUNG)); render(); }", skin)
    # In der Schublade (Standard seit 2.0.41) …
    sl.klick(".sl-knopf[data-sec=bibliothek]")
    sl.warte_bis("() => !!document.querySelector('.schublade[data-schublade=bibliothek] .panel-body')")
    funde = _bibliothek_alle_aufklapper(sl)
    # … und angeheftet in der Spalte.
    sl.klick("[data-act=schublade-anheften]")
    panel_auf(sl, "bibliothek")
    funde += _bibliothek_alle_aufklapper(sl)
    assert not funde, funde
    assert not sl.fehler, sl.fehler


def test_sl_alles_durchklicken_deckend(tisch):
    """Jede Schublade auf, dann jeden Knopf drücken: nirgends ein Fenster, durch
    das man hindurchsieht (Kopf-Menü, Rückfragen, Popover …)."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    sl.js("() => { localStorage.setItem('panelAnordnung', JSON.stringify(STANDARD_ANORDNUNG)); render(); }")
    funde = []
    for sec in sl.js("() => STANDARD_ANORDNUNG.leiste"):
        sl.js("(s) => { App.schublade = s; render(); }", sec)
        kriechen(sl, max_klicks=60, durchsicht_pruefen=True)
        funde += sl.durchsichtig_nach
    assert not funde, funde[:5]


@pytest.mark.parametrize("groesse", ["iphone", "tablet"])
def test_handy_alles_durchklicken_deckend(tisch, groesse):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", groesse), ("Korgo", "iphone")))
    kriechen(hs[0], annehmen=True, durchsicht_pruefen=True)
    assert not hs[0].durchsichtig_nach, hs[0].durchsichtig_nach[:5]


@pytest.mark.parametrize("skin", SKINS)
def test_dunkle_panels_lesbar(tisch, skin):
    """„Neuer Gegner" & Co. in der dunklen Bibliothek: war hell-auf-hell
    (Pergament-Kasten, helle Schrift). Jede Schublade und jedes Formular darin
    muss lesbar sein – Kontrast mindestens 3:1."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    sl.js("(s) => { applySkin(s); localStorage.setItem('panelAnordnung', JSON.stringify(STANDARD_ANORDNUNG)); render(); }", skin)
    funde = []
    for sec in sl.js("() => STANDARD_ANORDNUNG.leiste"):
        sl.js("(s) => { App.schublade = s; render(); }", sec)
        sl.page.wait_for_timeout(250)
        funde += [(sec, f) for f in sl.js(KONTRAST_JS, ".schublade")]
    sl.js("() => { App.schublade = 'bibliothek'; render(); }")
    for reiter in sl.js("() => [...document.querySelectorAll('[data-act=bib-reiter]')].map(b => b.dataset.reiter)"):
        sl.klick(f"[data-act=bib-reiter][data-reiter={reiter}]")
        # „Neu …" öffnet das Formular (bei Kämpfen der Baukasten).
        sl.js("""() => { const b = document.querySelector(
          '.schublade [data-act$="-new"], .schublade [data-act=new-char], .schublade [data-act=kb-neu]');
          if (b) b.click(); }""")
        sl.page.wait_for_timeout(300)
        funde += [(reiter, f) for f in sl.js(KONTRAST_JS, ".schublade")]
    # Angeheftet in der Spalte – dunkel nur im Pergament-Skin (dort war der
    # Fehler). Die anderen Skins sind dort ihr eigenes Design (z. B. heller
    # Text auf türkisem Hauptknopf, knapp unter 3:1) – das bleibt.
    if skin == "pergament":
        sl.klick("[data-act=schublade-anheften]")
        panel_auf(sl, "bibliothek")
        sl.page.wait_for_timeout(300)
        funde += [("spalte", f) for f in sl.js(KONTRAST_JS, "details[data-sec=bibliothek]")]
    assert not funde, funde[:8]
    assert not sl.fehler, sl.fehler
