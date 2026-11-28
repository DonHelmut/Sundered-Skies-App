"""Prüfung 28.11.2026 (2.0.28–2.0.31 im echten Ablauf durchgespielt: SL +
mehrere Handys, „Fortsetzen?" offen, Neustart, Update von alter Version).
Was dabei auffiel, steht hier als Test."""
import base64

from hilfe import voller_tisch

# 1×1-PNG fürs Hochladen.
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==")


def _nach_neustart(tisch, server, sl, handys):
    server.neustart()
    sl.reload()
    sl.warte_bis("() => App.state && App.state.hasSavedSession", frist=15000)
    for h in handys:
        h.reload()
        h.warte_bis("() => App.state && App.state.serverNow && App.joined", frist=15000)
        h.page.wait_for_timeout(500)
        # „Was bisher geschah" und Nachrichten aus dem Weg.
        for _ in range(8):
            h.js("() => document.querySelectorAll('.zurueck-knopf, [data-act=dismiss-msg]').forEach(b => b.click())")
            h.page.wait_for_timeout(150)


def _mein_char(h):
    return h.js("""(() => { const c = App.state.combatants.find(x => x.playerId === App.myPlayerId);
        return App.state.roster.find(r => r.id === c.characterId); })()""")


def test_bild_und_steckbrief_entwurf_ueber_das_fortsetzen(tisch, server, tmp_path):
    """Bild im Steckbrief vor dem „Fortsetzen" wählen ging verloren (set_image
    stand hinter der Sperre). Und drückte der SL „Fortsetzen", während jemand
    seinen Steckbrief tippte, ging die Seite zu (neue Figuren-IDs) - Text weg."""
    sl, (tessa, korgo) = voller_tisch(tisch)
    _nach_neustart(tisch, server, sl, (tessa, korgo))
    bild = tmp_path / "tessa.png"
    bild.write_bytes(PNG)
    tessa.reiter("gruppe")
    tessa.klick(".gr-karte:has(.gr-siegel)")
    tessa.klick("[data-act=steck-bearbeiten]")
    tessa.page.set_input_files(".st-seite [data-act=pick-char-image]", str(bild))
    tessa.warte_bis("() => !!document.querySelector('.st-held img')")
    tessa.page.locator("[data-steck=volk]").fill("Elfe")
    tessa.page.locator("[data-steck=geschichte]").fill("Halb geschrieben …")

    sl.locator("[data-act=resume]").first.click()
    sl.warte_bis("() => !App.state.hasSavedSession && App.state.round > 0")
    tessa.warte_bis("() => !App.state.hasSavedSession")
    tessa.page.wait_for_timeout(300)
    # Die Nachricht aus dem alten Kampf kommt zurück (ungelesen) - wegtippen.
    tessa.js("() => document.querySelectorAll('[data-act=dismiss-msg]').forEach(b => b.click())")
    # Seite noch offen, Entwurf noch da, Bild noch da.
    assert tessa.page.locator("[data-steck=geschichte]").input_value() == "Halb geschrieben …"
    assert tessa.page.locator(".st-held img").count() == 1
    tessa.klick(".st-knoepfe [data-act=steck-speichern]")
    tessa.warte_bis("() => { const c = App.state.combatants.find(x => x.playerId === App.myPlayerId);"
                    " const r = App.state.roster.find(x => x.id === c.characterId);"
                    " return r.steckbrief && r.steckbrief.geschichte === 'Halb geschrieben …' && !!c.image; }")
    # Korgo sieht das Bild in der Gruppe.
    korgo.js("() => document.querySelectorAll('[data-act=dismiss-msg]').forEach(b => b.click())")
    korgo.page.wait_for_timeout(200)
    korgo.js("() => document.querySelectorAll('[data-act=dismiss-msg]').forEach(b => b.click())")
    korgo.reiter("gruppe")
    korgo.warte_bis("() => document.querySelectorAll('.gr-karte img').length === 1")

    # Und nach dem nächsten Neustart + Fortsetzen ist alles noch da.
    _nach_neustart(tisch, server, sl, (tessa, korgo))
    sl.locator("[data-act=resume]").first.click()
    tessa.warte_bis("() => !App.state.hasSavedSession && !!App.state.combatants.find(x => x.playerId === App.myPlayerId).image")
    r = _mein_char(tessa)
    assert r["steckbrief"]["volk"] == "Elfe" and r["image"]


def test_zurueck_beim_bearbeiten_behaelt_den_text(tisch):
    """„‹ Zurück" und die Zurück-Geste beim Bearbeiten warfen alles weg -
    Steckbrief („Zurück" = Abbrechen), Notiz und Bogen (Geste verließ die App)."""
    tisch.sl()
    h = tisch.handy("Tessa")
    h.reiter("gruppe")
    h.klick(".gr-karte:has(.gr-siegel)")
    h.klick("[data-act=steck-bearbeiten]")
    h.page.locator("[data-steck=satz]").fill("Fliegt gern.")
    h.page.go_back()
    h.warte_bis("() => !!document.querySelector('.st-satz')")
    assert "Fliegt gern." in h.page.locator(".st-satz").inner_text()
    assert _mein_char(h)["steckbrief"]["satz"] == "Fliegt gern."
    # „Abbrechen" verwirft weiterhin.
    h.klick("[data-act=steck-bearbeiten]")
    h.page.locator("[data-steck=satz]").fill("Doch nicht.")
    h.klick(".st-knoepfe [data-act=steck-abbrechen]")
    assert "Fliegt gern." in h.page.locator(".st-satz").inner_text()
    h.klick(".st-seite [data-act=gruppe-zu]")
    h.warte_bis("() => !document.querySelector('.st-seite')")

    # Notiz bearbeiten, Zurück-Geste = Fertig; die App bleibt offen.
    h.js("() => gmAction({type: 'notizen_setzen', eintraege: [{id: 'n1', text: 'Seil kaufen\\nbeim Hafen', thema: 'Leute'}]})")
    h.warte_bis("() => (App.state.meineNotizen || []).length === 1")
    h.reiter("notizen")
    h.klick(".notiz-kachel[data-thema=Leute]")
    h.klick("li.karte[data-id=n1] .zt")
    h.klick("li.karte.auf [data-act=notiz-stift]")
    h.page.locator("#notiz-edit").fill("Seil und Haken kaufen")
    h.page.go_back()
    h.warte_bis("() => App.state.meineNotizen[0].text.includes('Seil und Haken kaufen') && !App.notizEdit")
    assert h.js("App.joined")

    # Bogen: Zurück-Geste speichert.
    h.reiter("bogen")
    h.klick("[data-act=bogen-bearbeiten]")
    h.page.locator(".bogen-form input.wuerfel-feld").first.fill("W8")
    h.page.go_back()
    h.warte_bis("() => !App.bogenEntwurf && JSON.stringify(App.state.combatants.find(x => x.playerId === App.myPlayerId).bogen || {}).includes('W8')")
    assert h.js("App.joined")


def test_andere_ohne_steckbrief(tisch):
    tisch.sl()
    a = tisch.handy("Tessa")
    tisch.handy("Korgo", "klein")
    a.reiter("gruppe")
    a.klick(".gr-karte:not(:has(.gr-siegel))")
    assert "Noch kein Steckbrief" in a.page.locator(".st-seite").inner_text()


def test_geld_brief_sammelt_was_kurz_nacheinander_kommt(tisch):
    """SL gibt Schicksal, Dreher, Funken kurz nacheinander: vorher ersetzte
    jeder Brief den letzten, man las nur „+150 Funken"."""
    sl = tisch.sl()
    h = tisch.handy("Tessa")
    cid = h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).characterId")
    for art, n in (("schicksal", 2), ("dreher", 30), ("funken", 150)):
        sl.js("(a) => gmAction(a)", {"type": "geld", "was": "geben", "ziele": [cid], "art": art, "anzahl": n})
    h.warte_bis("() => App.state.meinGeld.stand.funken === 150")
    h.page.wait_for_timeout(1500)
    text = " ".join(h.page.locator(".gm-brief").inner_text().split())
    assert "+2 Schicksal" in text and "+30 Dreher" in text and "+150 Funken" in text
    assert h.page.locator(".gm-brief").count() == 1
    # SL-Liste: ohne Fater keine „0" davor, Zahl steht vor dem Symbol.
    zeile = sl.page.locator(".g-sl-zeile", has_text="Tessa").inner_text()
    assert " ".join(zeile.split()).endswith("2 30 150")
