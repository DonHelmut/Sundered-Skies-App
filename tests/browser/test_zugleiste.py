"""Zug-Leiste (Kalle 03.12.2026, Vorschlag A): Kartenreihe „wer ist dran"
beim SL unter dem Kopf und am Handy statt der Textzeile.

Kalles Bedingungen: erst nach dem Austeilen zeigen, weicher Übergang statt
starr, und sie darf nicht stören (nichts rückt beim Erscheinen)."""
from test_design import _aufdecken, _kampf_am_handy, _warte_bis_ruhig

BILDER = None   # zum Ansehen: Pfad setzen, dann legt der Test Bildschirmfotos ab


def _foto(seite, name):
    if BILDER:
        seite.wait_for_timeout(900)          # Einblenden abwarten
        seite.screenshot(path=f"{BILDER}/{name}.png")


def test_sl_leiste_erst_nach_austeilen_und_weich(tisch):
    sl, h = _kampf_am_handy(tisch)
    # Vor dem ersten Austeilen: keine Leiste.
    assert sl.js("() => !document.querySelector('#zugleiste')")
    tisch.gm({"type": "new_round", "runde": 0})
    # Platz steht sofort (sonst rücken die Tafeln später), die Reihe ist aber
    # unsichtbar, solange die Karten hereinfliegen.
    sl.warte_bis("() => !!document.querySelector('#zugleiste .zl-fenster.zl-warten')")
    oben = sl.js("() => document.querySelector('.grid2').getBoundingClientRect().top")
    sl.warte_bis("() => !!document.querySelector('#zugleiste .zl-fenster:not(.zl-warten) .zl-z.jetzt')", frist=8000)
    assert sl.js("() => document.querySelector('.grid2').getBoundingClientRect().top") == oben, "Leiste schiebt die Tafeln"
    st = sl.state()
    aktiv = st["activeId"]
    assert sl.js("() => document.querySelector('.zl-z.jetzt').dataset.rkey") == f"zl:{aktiv}"
    _foto(sl, "sl_runde1")

    # Zugwechsel: dieselben Knoten (weicher Übergang statt Neuaufbau).
    sl.js("() => { window.__zl = document.querySelector('.zl-z.jetzt'); }")
    reihe = [c["id"] for c in st["combatants"] if c.get("card") and not c.get("benched")]
    naechster = reihe[reihe.index(aktiv) + 1]
    tisch.gm({"type": "set_active", "id": naechster})
    sl.warte_bis(f"() => document.querySelector('.zl-z.jetzt').dataset.rkey === 'zl:{naechster}'")
    assert sl.js("() => window.__zl.isConnected && window.__zl.classList.contains('vorbei')"), \
        "Karte wurde neu gebaut statt weich zu wechseln"
    assert sl.js("() => getComputedStyle(document.querySelector('.zl-karte')).transitionDuration") != "0s"

    # Neue Runde: blendet aus und nach dem Austeilen wieder ein.
    tisch.gm({"type": "new_round", "runde": sl.state()["round"]})
    sl.warte_bis("() => !!document.querySelector('#zugleiste .zl-fenster.zl-warten')")
    sl.warte_bis("() => !document.querySelector('#zugleiste .zl-fenster.zl-warten')", frist=8000)
    assert sl.js("() => document.querySelector('.zl-runde b').textContent") == "2"


def test_handy_leiste_nach_dem_aufdecken_ohne_ruecken(tisch):
    sl, h = _kampf_am_handy(tisch)
    tisch.gm({"type": "new_round", "runde": 0})
    h.locator("#bigcard").wait_for()
    _warte_bis_ruhig(h)
    # Vor dem eigenen Aufdecken: Text, keine Karten (die verrieten die Plätze).
    assert h.js("() => !!document.querySelector('.zl-handy') && !document.querySelector('.zl-handy .zl-z')")
    hoehe = h.js("() => document.querySelector('.zl-handy').getBoundingClientRect().height")
    karte = h.js("() => document.querySelector('#bigcard').getBoundingClientRect().top + scrollY")
    # Seit 25.12.2026 ist die Leiste ohne Reihe schlank (46 px): Aufdecken
    # streckt sie genau einmal auf 82 px, die Karte rückt um genau diesen Rest.
    assert hoehe == 46
    _aufdecken(h)
    h.warte_bis("() => !!document.querySelector('.zl-handy .zl-fenster:not(.zl-warten) .zl-z')", frist=10000)
    _warte_bis_ruhig(h)
    h.wait_for_timeout(500)
    assert h.js("() => document.querySelector('.zl-handy').getBoundingClientRect().height") == 82
    assert h.js("() => document.querySelector('#bigcard').getBoundingClientRect().top + scrollY") == karte + 36, "Aufdecken schiebt die Karte mehr als die Leiste wächst"
    # Eigene Karte heißt „Du", fremde noch verdeckte Spieler bleiben Rückseiten hinten.
    assert h.js("() => document.querySelector('.zl-z.du .zl-name').textContent") == "Du"
    assert h.js("() => [...document.querySelectorAll('.zl-z')].every(e => !e.classList.contains('spaeter') || !e.nextElementSibling || e.nextElementSibling.classList.contains('spaeter'))")
    h.kein_waagrechtes_scrollen("Zug-Leiste")
    _foto(h, "handy_offen")
    # Andere Reiter: wieder die schmale Textzeile.
    h.reiter("bogen")
    h.warte_bis("() => !document.querySelector('.zl-handy') && !!document.querySelector('.dran-leiste')")


def test_handy_leiste_freigegeben_sagt_du_bist_dran(tisch):
    """Rundgang 09.12.2026: nach „Freigeben" stand in der Kampf-Leiste bis zum
    Aufdecken weiter „Du bist dran, gleich geht's los" - die Uhr lief schon."""
    sl, h = _kampf_am_handy(tisch)
    tisch.gm({"type": "new_round", "runde": 0})
    h.locator("#bigcard").wait_for()
    _warte_bis_ruhig(h)
    mein = h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    tisch.gm({"type": "set_active", "id": mein})
    h.warte_bis("() => /gleich geht/.test(document.querySelector('.zl-handy .zl-text').textContent)")
    tisch.gm({"type": "release"})
    h.warte_bis("() => App.state.phase === 'running'")
    h.warte_bis("() => /Du bist dran!/.test(document.querySelector('.zl-handy .zl-text').textContent)")
    assert "gleich" not in h.js("() => document.querySelector('.zl-handy .zl-text').textContent")


def test_nummer_als_marke_und_name_passt(tisch):
    """Nachtlauf-Vorschlag 14.12.2026: „Wolkenpirat 3" stand als „Wolkenpira…"
    in der Leiste. Jetzt Name + Messing-Marke mit der Nummer; lange Namen
    zeigen den Rufnamen bzw. werden gestaucht statt abgeschnitten."""
    sl = tisch.sl()
    h = tisch.handy("Flix")
    g = tisch.gm
    g({"type": "roster_upsert", "name": "Razgar von Jendrichingen", "isWildCard": True})
    g({"type": "add_from_roster", "id": sl.state()["roster"][-1]["id"]})
    g({"type": "bestiary_upsert", "name": "Wolkenpirat", "isWildCard": False, "parade": 5, "robustheit": 6})
    g({"type": "add_npc_from_bestiary", "id": sl.state()["bestiary"][0]["id"], "count": 3})
    g({"type": "new_round", "runde": 0})
    sl.warte_bis("() => document.querySelectorAll('#zugleiste .zl-fenster:not(.zl-warten) .zl-nr').length >= 3", frist=8000)
    nummern = sl.js("() => [...document.querySelectorAll('#zugleiste .zl-z:not(.spaeter) .zl-nr')].map(n => n.textContent).sort()")
    assert nummern == ["1", "2", "3"]
    namen = sl.js("() => [...document.querySelectorAll('#zugleiste .zl-z:not(.spaeter) .zl-name')].map(n => n.textContent)")
    assert "Razgar" in namen and "Wolkenpirat" in namen
    assert not any(n.endswith(("1", "2", "3")) for n in namen), namen
    # Kein Name läuft in den Nachbarn: Breite (nach Stauchen) im Platz der Karte.
    zu_breit = sl.js("""() => [...document.querySelectorAll('#zugleiste .zl-z:not(.spaeter) .zl-name')]
        .filter(n => n.getBoundingClientRect().width > n.parentElement.getBoundingClientRect().width * 1.25 + 14)
        .map(n => n.textContent)""")
    assert zu_breit == []
    # Handy: Marken an Gegnern, eigene Karte „Du" ohne Marke.
    for c in sl.state()["combatants"]:
        if not c.get("revealed"):
            g({"type": "reveal", "id": c["id"]})
    h.warte_bis("() => document.querySelectorAll('.zl-handy .zl-nr').length >= 3", frist=8000)
    assert h.js("() => !document.querySelector('.zl-handy .zl-z.du .zl-nr')")
    h.kein_waagrechtes_scrollen("Zug-Leiste mit Marken")
    assert not tisch.alle_fehler()


def test_handy_leiste_bleibt_nach_erster_karte_hoch(tisch):
    """Schlank nur vor der ersten offenen Karte des Kampfes: in der nächsten
    Runde (Text beim Austeilen) springt die Leiste nicht wieder auf 46 px."""
    sl, h = _kampf_am_handy(tisch)
    tisch.gm({"type": "new_round", "runde": 0})
    h.locator("#bigcard").wait_for()
    _warte_bis_ruhig(h)
    _aufdecken(h)
    h.warte_bis("() => !!document.querySelector('.zl-handy .zl-fenster:not(.zl-warten) .zl-z')", frist=10000)
    tisch.gm({"type": "new_round", "runde": 0})
    h.warte_bis("() => !!document.querySelector('#bigcard')")
    h.wait_for_timeout(800)
    assert not h.js("() => document.querySelector('.zl-handy').classList.contains('schlank')")
    assert h.js("() => document.querySelector('.zl-handy').getBoundingClientRect().height") == 82
