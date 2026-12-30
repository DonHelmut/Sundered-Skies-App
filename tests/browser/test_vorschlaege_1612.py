"""Vorschläge 16.12.2026 (Kalle: B + C): Notizen als Register und Würfel-Bogen.

B: „Alle" zeigt gefüllte Themen als Register-Zeilen, leere nur als schmale
Messing-Leiste – die Einträge rücken nach oben. C: Bogen-Reiter Werte/Kampf
zeigen Würfel in Würfelform, Waffen als Karte Treffen | Schaden.
Mit BILDER=<Ordner> entstehen nebenbei Screenshots (gebaut/)."""
import os
from pathlib import Path

from hilfe import KONTRAST_JS

BILDER = os.environ.get("BILDER")

BOGEN = {"parade": "", "robustheit": "", "panzer": "2", "tempo": "6", "rennen": "W6",
         "attribute": {"ge": "W8", "ve": "W6", "wi": "W10", "st": "W8", "ko": "W12+1"},
         "fertigkeiten": [{"name": "Kämpfen", "wert": "W10"}, {"name": "Schießen", "wert": "W6"},
                          {"name": "Wahrnehmung", "wert": "W8"}, {"name": "Einschüchtern", "wert": "W6"},
                          {"name": "Steuern", "wert": "W8"}, {"name": "Heimlichkeit", "wert": "W4"}],
         "waffen": [{"name": "Entermesser", "art": "nah", "fertigkeit": "", "schaden": "St+W6", "info": ""},
                    {"name": "Donnerbüchse", "art": "fern", "fertigkeit": "", "schaden": "2W8",
                     "info": "Reichweite 12/24/48"}],
         "talente": ["Kampfreflexe"], "handicaps": ["Loyal"], "ausruestung": ["Seil"]}


def _bild(s, name, sel=None):
    if not BILDER:
        return
    Path(BILDER).mkdir(parents=True, exist_ok=True)
    s.page.wait_for_timeout(400)
    if sel:
        s.page.locator(sel).first.screenshot(path=str(Path(BILDER) / name))
    else:
        s.page.screenshot(path=str(Path(BILDER) / name))


def _weg(s):
    for _ in range(6):
        b = s.page.locator("[data-act=dismiss-msg]")
        if b.count():
            try:
                b.first.click(timeout=1000)
            except Exception:
                pass
        s.page.wait_for_timeout(250)


def test_notizen_register(tisch, server):
    tisch.sl()
    t = tisch.handy("Tessa")
    t.js("""() => gmAction({type: 'notizen_setzen', eintraege: [
      {id: 'e1', text: 'Wirt Halvar\\nLügt über die Fracht', thema: 'Leute'},
      {id: 'e2', text: 'Kapitänin Varra', thema: 'Leute'},
      {id: 'e4', text: 'Hafen Kesh', thema: 'Orte'},
      {id: 'e6', text: 'Seil kaufen'}]})""")
    t.page.wait_for_timeout(600)
    _weg(t)
    t.page.keyboard.press("Escape")
    t.reiter("notizen")
    t.warte_bis("() => !!document.querySelector('.nd-register .nd-zeile[data-thema=Leute]')")
    leute = t.page.locator(".nd-zeile[data-thema=Leute]")
    assert leute.locator(".nd-zahl").inner_text() == "2"
    # Seit 2.0.97 keine Vorschau mehr in der Zeile (stand doppelt unter „Zuletzt geändert“).
    assert t.page.locator(".nd-zeile[data-thema=Leute] .nd-vorschau").count() == 0
    # Leere Themen stehen nur in der Leiste, nicht als Zeile.
    assert t.page.locator(".nd-leiste .nd-leer[data-thema=Beute]").count() == 1
    assert t.page.locator(".nd-zeile[data-thema=Beute]").count() == 0
    # Keine Zeile darf über den Rand laufen (320er Handy ist schmaler, hier 390).
    breit = t.js("() => [...document.querySelectorAll('.nd-zeile, .nd-leer')].filter(e => e.scrollWidth > e.clientWidth + 1).length")
    assert breit == 0
    _bild(t, "B_notizen_register.png")
    # Leeres Thema antippen = Thema öffnen (dort ＋).
    t.klick(".nd-leer[data-thema=Beute]")
    t.warte_bis("() => !document.querySelector('.nd-leiste')")
    _bild(t, "B_beute_angetippt.png")
    # Dunkle Skins: Register + Leiste lesbar.
    for skin in ("dark", "glutstein", "nebelmeer"):
        t.js("""(k) => { App.notizFilter = null; document.body.classList.remove(...SKINS.map(s => 'theme-' + s));
                 document.body.classList.add('theme-' + k); App._letztesHtml = null; render(); }""", skin)
        t.warte_bis("() => !!document.querySelector('.nd-leiste')")
        funde = t.js(KONTRAST_JS, ".nd-leiste") + t.js(KONTRAST_JS, ".nd-register")
        assert not funde, (skin, funde)
    _bild(t, "B_notizen_dunkel.png")
    assert not tisch.alle_fehler(), tisch.alle_fehler()


def test_wuerfel_bogen(tisch, server):
    tisch.sl()
    t = tisch.handy("Korgo")
    t.js("(b) => gmActionOrPlayer({type:'sheet_update', id: myCombatant().id, bogen: b})", BOGEN)
    t.warte_bis("() => myCombatant().bogen && myCombatant().bogen.tempo === '6'")
    _weg(t)
    t.page.keyboard.press("Escape")
    t.reiter("bogen")
    t.klick("[data-act=bogen-reiter][data-reiter=werte]")
    t.warte_bis("() => document.querySelectorAll('.wb-attr .wb-w.gross').length === 5")
    # W12+1: Würfel 12 mit rotem Siegel +1.
    ko = t.page.locator(".wb-a").nth(4)
    assert ko.locator("text").text_content() == "12" and ko.locator(".wb-bonus").inner_text() == "+1"
    assert t.page.locator(".wb-f").count() == 6
    _bild(t, "C_werte.png", "#app .panel:has(.bogen)")
    t.klick("[data-act=bogen-reiter][data-reiter=kampf]")
    t.warte_bis("() => document.querySelectorAll('.wb-waffe').length === 2")
    meds = t.page.locator(".wb-med b").all_inner_texts()
    assert meds[0] == "7"            # 2 + Kämpfen W10/2
    assert meds[1] == "11(2)"         # 2 + (W12+1)/2 + Panzer 2, Panzer klein dahinter
    nah, fern = t.page.locator(".wb-waffe").nth(0), t.page.locator(".wb-waffe").nth(1)
    # Entermesser: Kämpfen W10 + Wild-Würfel, Schaden Stärke W8 + W6.
    assert nah.locator(".wb-teil").nth(0).locator("text").all_text_contents() == ["10", "6"]
    assert nah.locator(".wb-teil").nth(1).locator("text").all_text_contents() == ["8", "6"]
    # Donnerbüchse: 2W8 = zwei Würfel, gegen 4.
    assert fern.locator(".wb-teil").nth(1).locator("text").all_text_contents() == ["8", "8"]
    assert "4" in fern.locator(".wb-gegen").inner_text()
    _bild(t, "C_kampf.png", "#app .panel:has(.bogen)")
    for skin in ("pergament", "glutstein", "dark"):
        t.js("""(k) => { document.body.classList.remove(...SKINS.map(s => 'theme-' + s));
                 document.body.classList.add('theme-' + k); }""", skin)
        funde = t.js(KONTRAST_JS, ".wb-meds") + t.js(KONTRAST_JS, ".wb-waffe")
        assert not funde, (skin, funde)
    _bild(t, "C_kampf_dunkel.png", "#app .panel:has(.bogen)")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
