"""Werktags-Vorschläge B + C (Kalle 04.12.2026): Zustände mit Ablauf,
Betäubt-Probe am Handy, Schriftgröße am Handy."""
from hilfe import voller_tisch


def _weg_mit_nachrichten(h):
    for _ in range(3):
        h.js("() => { const b = document.querySelector('[data-act=dismiss-msg]'); if (b) b.click(); }")
        h.page.wait_for_timeout(300)


def test_betaeubt_probe_und_ablauf(tisch):
    sl, hs = voller_tisch(tisch)
    h = hs[0]
    _weg_mit_nachrichten(h)
    st = sl.state()
    tessa = next(c for c in st["combatants"] if c["name"] == "Tessa")
    p1 = next(c for c in st["combatants"] if c["name"] == "Pirat 1")
    tisch.gm({"type": "set_timer", "seconds": 600})
    # Verwundbar beim SL: Chip mit Uhr.
    tisch.gm({"type": "set_status", "id": p1["id"], "vulnerable": True})
    sl.warte_bis("() => !!document.querySelector('.order .zs-ablauf')")
    # Tessa betäubt und dran -> Handy fragt Konstitution.
    tisch.gm({"type": "set_status", "id": tessa["id"], "stunned": True})
    h.js("(id) => gmAction({type: 'reveal', id})", tessa["id"])
    tisch.gm({"type": "set_active", "id": tessa["id"]})
    tisch.gm({"type": "release"})
    h.warte_bis("() => !!document.querySelector('[data-act=betaeubt-probe][data-geschafft=\"1\"]')", frist=8000)
    assert "Konstitution" in h.page.inner_text(".daumen-leiste")
    sl.warte_bis("() => !!document.querySelector('.aktionsleiste [data-act=betaeubt-probe]')")
    h.page.wait_for_timeout(2500)          # „Du bist dran"-Moment abwarten
    _weg_mit_nachrichten(h)
    h.klick("[data-act=betaeubt-probe][data-geschafft=\"1\"]")
    sl.warte_bis("(id) => { const c = App.state.combatants.find(x => x.id === id); "
                 "return !c.status.stunned && c.status.vulnerable; }", tessa["id"])
    h.warte_bis("() => !document.querySelector('[data-act=betaeubt-probe]')")
    assert not tisch.alle_fehler()


def test_schrift_gross_am_handy(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "se"),))
    h = hs[0]
    _weg_mit_nachrichten(h)
    h.klick("#skin-gear")
    h.klick("[data-act=schrift][data-schrift=sehrgross]")
    h.warte_bis("() => document.documentElement.classList.contains('schrift-sehrgross')")
    assert h.js("() => localStorage.getItem('schrift')") == "sehrgross"
    h.klick("[data-act=einst-zu]")
    for r in ["kampf", "bogen", "geld", "notizen", "msgs", "gruppe"]:
        h.reiter(r)
        h.page.wait_for_timeout(300)
        h.kein_waagrechtes_scrollen(f"Schrift sehr groß, Reiter {r}")
    # Bleibt nach dem Neuladen.
    h.page.reload()
    h.warte_bis("() => App.state && document.documentElement.classList.contains('schrift-sehrgross')")
    h.klick("#skin-gear")
    h.klick("[data-act=schrift][data-schrift=normal]")
    h.warte_bis("() => !document.documentElement.className.includes('schrift-')")
    assert not tisch.alle_fehler()


def test_schrift_markierung_und_zurueck(tisch):
    """Kalle 04.12.2026: nach dem Tippen blieb „Normal" markiert, und in den
    Einstellungen fehlte ein Zurück-Knopf (das ✕ scrollte weg)."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    _weg_mit_nachrichten(h)
    h.klick("#skin-gear")
    h.klick("[data-act=schrift][data-schrift=gross]")
    an = h.js("() => [...document.querySelectorAll('#spieler-menue [data-act=schrift].an')].map(b => b.dataset.schrift)")
    assert an == ["gross"]
    # Zurück-Knopf sichtbar, auch ganz unten im Blatt.
    h.js("() => { const m = document.querySelector('#skinbar .skin-menu'); m.scrollTop = m.scrollHeight; }")
    h.page.wait_for_timeout(300)
    k = h.page.locator("#spieler-menue .zurueck-knopf")
    assert k.is_visible() and "Zurück" in k.inner_text()
    frei = h.js("""() => { const b = document.querySelector('#spieler-menue .zurueck-knopf').getBoundingClientRect();
        const e = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        return !!(e && e.closest('.zurueck-knopf')); }""")
    assert frei
    k.click()
    h.warte_bis("() => !document.querySelector('#skinbar.open')")
    assert not tisch.alle_fehler()
