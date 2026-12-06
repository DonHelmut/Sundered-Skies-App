"""👥 Unser Schiff (Kalle 04.12.2026): SL stellt am Laptop ein, die Handys
sehen die Karte im Reiter „Gruppe"."""
from hilfe import voller_tisch

BILDER = None   # zum Ansehen: Ordner angeben, dann entstehen dort Screenshots


def _weg_mit_nachrichten(h):
    for _ in range(3):
        h.js("() => { const b = document.querySelector('[data-act=dismiss-msg]'); if (b) b.click(); }")
        h.page.wait_for_timeout(300)


def test_schiff_sl_und_handy(tisch):
    sl, hs = voller_tisch(tisch)
    h = hs[0]
    _weg_mit_nachrichten(h)
    # Ohne Namen gibt es noch kein Schiff am Handy.
    h.reiter("gruppe")
    h.warte_bis("() => !!document.querySelector('.gr-grid')")
    assert not h.js("() => !!document.querySelector('.ls-karte')")
    # SL: Panel da, Name tippen, Werte per Feld und per +.
    sl.page.set_viewport_size({"width": 1400, "height": 1000})
    sl.warte_bis("() => !!document.querySelector('details[data-sec=schiff] .ls-sl')")
    sl.page.fill("[data-act=schiff-text][data-feld=name]", "Sturmkrähe")
    sl.page.press("[data-act=schiff-text][data-feld=name]", "Tab")
    sl.page.fill("[data-act=schiff-text][data-feld=art]", "Leichter Kreuzer")
    sl.page.press("[data-act=schiff-text][data-feld=art]", "Tab")
    for feld, wert in (("robustheit", 18), ("panzer", 5), ("tempo", 30), ("proviant", 12),
                       ("crew", 5), ("crewMax", 8), ("lagerGross", 2), ("lagerKlein", 6)):
        sel = f"[data-act=schiff-zahl][data-feld={feld}]"
        sl.page.fill(sel, str(wert))
        sl.page.press(sel, "Tab")
    sl.warte_bis("() => App.state.schiff.lagerKlein === 6 && App.state.schiff.name === 'Sturmkrähe'")
    sl.klick("[data-act=schiff-plus][data-feld=haelt][data-schritt='1']")
    sl.warte_bis("() => App.state.schiff.haelt === 4")
    # Schaden: zweiter Kreis = 2 Treffer, noch mal drauf = 1.
    sl.klick("[data-act=schiff-schaden][data-n='2']")
    sl.warte_bis("() => App.state.schiff.schaden === 2")
    # D: das Handy zeigt den Treffer kurz groß - und er verschwindet von selbst.
    h.warte_bis("() => !!document.querySelector('.ls-moment')")
    assert "Treffer!" in h.page.inner_text(".ls-moment")
    if BILDER:
        h.page.wait_for_timeout(600)
        h.page.screenshot(path=f"{BILDER}/moment.png")
    h.warte_bis("() => !document.querySelector('.ls-moment')", frist=6000)
    # Teil: Antrieb beschädigt über die kleine Auswahl.
    sl.klick("[data-act=schiff-teil-auf][data-teil=antrieb]")
    sl.klick("[data-act=schiff-teil][data-teil=antrieb][data-zustand=beschaedigt]")
    sl.warte_bis("() => App.state.schiff.teile.antrieb === 'beschaedigt' && !document.querySelector('.ls-wahl')")
    sl.klick("[data-act=schiff-teil-auf][data-teil=huelle]")
    sl.klick("[data-act=schiff-teil][data-teil=huelle][data-zustand=beschaedigt]")
    sl.warte_bis("() => App.state.schiff.teile.huelle === 'beschaedigt'")
    # Handy zeigt alles, ohne Knöpfe.
    h.warte_bis("() => !!document.querySelector('.ls-karte')")
    text = h.page.inner_text(".ls-karte")
    for teil in ("Sturmkrähe", "Robustheit", "18", "Panzer 5", "30", "von 8", "12", "Antrieb", "beschädigt", "groß", "klein"):
        assert teil in text, teil
    assert h.js("() => document.querySelectorAll('.ls-karte .ls-pip').length") == 4
    assert h.js("() => document.querySelectorAll('.ls-karte .ls-pip.voll').length") == 2
    # Werte stellt nur der SL ein. Die Knöpfe unter „Am Schiff" sind 👥 Notizen (eigentum.js).
    assert not h.js("() => !!document.querySelector('.ls-karte button:not([data-act^=eig-]), .ls-karte input')")
    if BILDER:
        h.page.set_viewport_size({"width": 390, "height": 1700})
        h.js("() => window.scrollTo(0, document.querySelector('.ls-wrap').getBoundingClientRect().top + scrollY - 120)")
        h.page.wait_for_timeout(500)
        h.page.screenshot(path=f"{BILDER}/handy.png")
        sl.js("() => window.scrollTo(0, document.querySelector('details[data-sec=schiff]').getBoundingClientRect().top + scrollY - 70)")
        sl.page.wait_for_timeout(500)
        sl.page.screenshot(path=f"{BILDER}/sl.png")
    # Wrack: Schiff kippt, Knopf leuchtet.
    sl.klick("[data-act=schiff-schaden][data-n='5']")
    h.warte_bis("() => !!document.querySelector('.ls-karte .ls-wrack.an')")
    # 🎛 aus: Panel und Karte weg.
    tisch.gm({"type": "set_funktionen", "werte": {"schiff": False}})
    sl.warte_bis("() => !document.querySelector('details[data-sec=schiff]')")
    h.warte_bis("() => !document.querySelector('.ls-karte')")
    assert not tisch.alle_fehler()
