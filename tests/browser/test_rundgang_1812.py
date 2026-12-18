"""Rundgang Nachtlauf 1 (18.12.2026): die Neuheiten aus 2.0.75 (Briefe vom
Spielleiter, Porträtkarten, Notizen-Register, Würfel-Bogen) am KLEINEN Handy
(320 px) mit zwei Spielern, mit sperrigen Werten: lange Briefe im eigenen
Zug, Flüstern an jemanden, der danach geht, Waffen mit langem Schaden.
Gefunden: (1) Im eigenen Zug stand „Verstanden" neben dem Brief - der Text
bekam keine 100 px, ein Wort je Zeile, und bei mehreren Briefen deckte die
Leiste „Angreifen" zu. (2) „mit ?" auf dem Brief, sobald ein Mitwisser
gegangen war. (3) Schaden „St+W4+W6+W8+2" oder „6W10" brach nicht um und
schob die ganze Seite seitwärts; „Str" (englischer Bogen) blieb Text."""
from hilfe import voller_tisch

LANG = "Der Kapitän lügt, achtet auf seine Hände und den Ring. " * 8

BOGEN = {"parade": "", "robustheit": "", "panzer": "", "tempo": "6", "rennen": "",
         "attribute": {"ge": "W8", "ve": "W6", "wi": "W6", "st": "W10", "ko": "W8"},
         "fertigkeiten": [{"name": "Kämpfen", "wert": "W12+2"},
                          {"name": "Überlebenskunst in feindlichen Himmeln", "wert": "W10+2"},
                          {"name": "Allgemeinwissen", "wert": "W12+1"}, {"name": "Einschüchtern", "wert": "W8"}],
         "waffen": [{"name": "Riesiger zweihändiger Kettenhammer", "art": "nah", "fertigkeit": "",
                     "schaden": "St+W4+W6+W8+2", "info": "AP 4, Schwer"},
                    {"name": "Kanone", "art": "fern", "fertigkeit": "Artillerie", "schaden": "6W10", "info": ""},
                    {"name": "Faust", "art": "nah", "fertigkeit": "", "schaden": "Str+W4", "info": ""}],
         "talente": [], "handicaps": [], "ausruestung": []}


def _weg(h):
    for _ in range(6):
        b = h.page.locator("[data-act=dismiss-msg]")
        if not b.count():
            return
        try:
            b.first.click(timeout=1000)
        except Exception:
            pass
        h.page.wait_for_timeout(250)


def test_neuheiten_am_kleinen_handy(tisch):
    sl, (t, k) = voller_tisch(tisch, handys=(("Tessa", "klein"), ("Korgo", "klein")))
    g = tisch.gm
    pt, pk = t.js("App.myPlayerId"), k.js("App.myPlayerId")
    _weg(t)
    _weg(k)

    # 1) Drei lange Briefe im eigenen Zug: Leiste oben, höchstens halber
    # Bildschirm, „Verstanden" sichtbar, „Angreifen" frei.
    tid = t.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    g({"type": "set_active", "id": tid})
    g({"type": "release"})
    t.warte_bis("(id) => App.state.activeId === id", tid)
    t.page.wait_for_timeout(2500)   # „Du bist dran" vorbei lassen
    for i in range(3):
        g({"type": "message", "target": [pt, pk], "text": f"{i}: {LANG}"})
    t.warte_bis("() => document.querySelectorAll('.msg-overlay.leiste .br-brief').length === 3", frist=8000)
    lage = t.js("""() => { const c = document.querySelector('.msg-overlay.leiste .msg-card').getBoundingClientRect();
        const v = document.querySelector('[data-act=dismiss-msg]').getBoundingClientRect();
        const b = document.querySelector('.msg-overlay.leiste .br-text').getBoundingClientRect();
        return {unten: c.bottom, knopf: v.bottom, text: b.width, h: innerHeight}; }""")
    assert lage["unten"] <= lage["h"] * 0.6, lage
    assert lage["knopf"] <= lage["unten"] + 1, lage
    assert lage["text"] > 180, lage
    t.kein_waagrechtes_scrollen("Briefe im Zug")
    t.klick("[data-act=dismiss-msg]")
    t.warte_bis("() => !document.querySelector('.msg-overlay')")

    # 2) Korgo geht - auf Tessas Briefen kein „mit ?".
    _weg(k)
    k.js("() => doLeave()")
    sl.warte_bis("(p) => !App.state.players.some(x => x.id === p)", pk)
    t.reiter("msgs")
    t.warte_bis("() => document.querySelectorAll('.br-post .br-brief.gefl').length >= 3")
    assert "?" not in " ".join(t.page.locator(".br-mit").all_inner_texts())

    # 3) Würfel-Bogen mit sperrigem Schaden bricht um, „Str" wird Würfel.
    t.js("(b) => gmActionOrPlayer({type:'sheet_update', id: myCombatant().id, bogen: b})", BOGEN)
    t.warte_bis("() => myCombatant().bogen && myCombatant().bogen.tempo === '6'")
    t.reiter("bogen")
    for r in ("werte", "kampf"):
        t.klick(f"[data-act=bogen-reiter][data-reiter={r}]")
        t.page.wait_for_timeout(300)
        t.kein_waagrechtes_scrollen(f"Bogen {r}")
        assert t.js("() => innerWidth") == 320
        zu = t.js("""() => [...document.querySelectorAll('.wb-waffe, .wb-attr, .wb-fert')]
            .filter(e => e.scrollWidth > e.clientWidth + 1).map(e => [e.className, e.scrollWidth, e.clientWidth])""")
        assert zu == [], r
    faust = t.page.locator(".wb-waffe").nth(2)
    assert faust.locator(".wb-teil").nth(1).locator("text").all_text_contents() == ["10", "4"]
    assert tisch.alle_fehler() == []
