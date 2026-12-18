"""Rundgang Nachtlauf 1 (19.12.2026): 🛟 Sicherung zurückholen und 🌙 Abend
beenden mitten im Abend, während zwei Handys offen sind - eins im Würfel-Bogen,
eins im Notizen-Register. Danach Server-Neustart + Fortsetzen und ein drittes
Handy, das über die Porträtkarten einsteigt."""
from hilfe import voller_tisch


def _sicherungen(tisch):
    return tisch.server.json("api/sicherungen")["liste"]


def test_sicherung_zurueck_mitten_im_abend(tisch):
    sl, hs = voller_tisch(tisch)
    tessa, korgo = hs
    # Erste Sicherung per „Abend beenden" (ohne Kampf beenden).
    sl.js("() => fetch('/api/sicherungen/jetzt', {method: 'POST'})")
    sl.warte_bis("() => true")
    sl.page.wait_for_timeout(800)
    assert _sicherungen(tisch), "keine Sicherung"
    # Danach ändert sich viel: neue Notizen, Charakter gelöscht, Kasse.
    tessa.js("""() => gmAction({type: 'notizen_setzen', eintraege: [
        {id: 'n9', text: 'Nach der Sicherung', thema: 'orte'}]})""")
    mira = next(r for r in sl.state()["roster"] if r["name"] == "Mira")
    tisch.gm({"type": "roster_delete", "id": mira["id"]})
    # Handys stehen in Bogen und Notizen (erst die Briefe lesen).
    for h in hs:
        for _ in range(5):
            if not h.page.locator(".br-gelesen:visible").count():
                break
            h.page.locator(".br-gelesen:visible").first.click()
            h.page.wait_for_timeout(400)
    tessa.reiter("bogen")
    korgo.reiter("notizen")
    # SL holt die Sicherung über die echte Oberfläche zurück.
    sl.js("() => { sicherungenZeigen(); }")
    sl.warte_bis("() => !!document.querySelector('[data-act=sicherung-zurueck]')")
    sl.klick("[data-act=sicherung-zurueck]")
    sl.dialog_knopf("Zurückholen")
    sl.warte_bis("() => App.state.roster.some(r => r.name === 'Mira')")
    for h in hs:
        h.page.wait_for_timeout(600)
        h.kein_waagrechtes_scrollen("nach Zurückholen")
    # Figuren der Handys sind noch da und spielbar.
    for h in hs:
        assert h.js("() => App.state.combatants.some(c => c.playerId === App.myPlayerId)")
    # Abend beenden über den Knopf (Kampf beenden + Sicherung).
    sl.js("() => { abendBeenden(); }")
    sl.dialog_knopf("Abend beenden")
    sl.warte_bis("() => !App.state.combatants.some(c => c.kind === 'npc')")
    sl.page.wait_for_timeout(800)
    assert any(e.get("abend") for e in _sicherungen(tisch))
    # Neustart + Fortsetzen.
    tisch.server.neustart()
    sl.page.reload()
    sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    knopf = sl.page.locator("[data-act=resume]")
    if knopf.count():
        knopf.first.click()
    for h in hs:
        h.warte_bis("() => App.joined && App.state.combatants.some(c => c.playerId === App.myPlayerId)",
                    frist=20000)
    # Drittes Handy wählt Mira über die Porträtkarten.
    neu = tisch.handy_offen("klein", "Drittes")
    neu.warte_bis("() => !!document.querySelector('[data-act=join-als]')", frist=10000)
    neu.kein_waagrechtes_scrollen("Porträtkarten")
    neu.page.locator("[data-act=join-als]", has_text="Mira").first.click()
    neu.warte_bis("() => App.joined && App.myPlayerId && App.state.combatants.some("
                  "c => c.playerId === App.myPlayerId && c.name === 'Mira')", frist=15000)
    assert not tisch.alle_fehler(), tisch.alle_fehler()
