"""Steckbrief und Bogen am Handy speichern, solange beim SL noch „Fortsetzen?"
offen ist (Kalle 28.11.2026: „konnte den Steckbrief nicht ausfüllen und
speichern" – bei einem anderen Spieler auch den Bogen nicht). Der Server
verwarf beides still: das Handy sagte „Gespeichert", danach war es leer."""
from hilfe import voller_tisch


def test_steckbrief_und_bogen_vor_dem_fortsetzen(tisch, server):
    sl, (tessa, korgo) = voller_tisch(tisch)
    server.neustart()
    sl.reload()
    sl.warte_bis("() => App.state && App.state.hasSavedSession", frist=15000)
    for h in (tessa, korgo):
        h.reload()
        h.warte_bis("() => App.state && App.state.serverNow && App.joined", frist=15000)
        # „Was bisher geschah" geht nach dem Neuladen von selbst auf.
        h.page.wait_for_timeout(500)
        h.js("() => document.querySelectorAll('.zurueck-knopf').forEach(b => b.click())")

    # Tessa: Steckbrief über den Reiter „Gruppe" ausfüllen.
    tessa.reiter("gruppe")
    mine = tessa.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    tessa.klick(f".gr-karte[data-id='{mine}']")
    tessa.klick("[data-act=steck-bearbeiten]")
    tessa.page.locator("[data-steck=volk]").fill("Elfe")
    tessa.page.locator("[data-steck=satz]").fill("Fliegt gern.")
    tessa.klick("[data-act=steck-speichern]")
    tessa.warte_bis("""() => { const c = App.state.combatants.find(x => x.playerId === App.myPlayerId);
        const r = App.state.roster.find(x => x.id === c.characterId);
        return r && r.steckbrief && r.steckbrief.volk === 'Elfe'; }""")
    assert "Fliegt gern." in tessa.text()

    # Korgo: Bogen ausfüllen und speichern.
    korgo.reiter("bogen")
    korgo.klick("[data-act=bogen-bearbeiten]")
    feld = korgo.page.locator(".bogen-form input.wuerfel-feld").first
    feld.fill("W8")
    korgo.klick("[data-act=bogen-speichern]")
    korgo.warte_bis("() => JSON.stringify(App.state.combatants.find(x => x.playerId === App.myPlayerId).bogen || {}).includes('W8')")

    # Fortsetzen: der alte Kampf kommt zurück, Bogen und Steckbrief bleiben.
    assert sl.js("App.state.hasSavedSession")
    sl.locator("[data-act=resume]").first.click()
    sl.warte_bis("() => !App.state.hasSavedSession && App.state.round > 0")
    korgo.warte_bis("() => !App.state.hasSavedSession && JSON.stringify(App.state.combatants.find(x => x.playerId === App.myPlayerId).bogen || {}).includes('W8')")
    tessa.warte_bis("""() => { const c = App.state.combatants.find(x => x.playerId === App.myPlayerId);
        const r = App.state.roster.find(x => x.id === c.characterId);
        return !App.state.hasSavedSession && r.steckbrief.satz === 'Fliegt gern.'; }""")
