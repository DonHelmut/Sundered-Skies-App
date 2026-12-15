"""Nachtlauf 2 (15.12.2026): halb Getipptes gehört dem Charakter, nicht dem
Handy. Tessa hatte den Bogen offen (Parade 9, Talent Schnell, Glück) und eine
Notiz angefangen, tippte „Spiel verlassen" und trat als Korgo bei: der
Bearbeiten-Modus stand noch da, „✓ Speichern" schrieb Tessas Werte und Talente
auf Korgo."""


def _korgo(sl):
    return next(c for c in sl.state()["combatants"] if c["name"] == "Korgo")


def test_entwurf_bleibt_beim_alten_charakter(tisch):
    sl = tisch.sl()
    h = tisch.handy("Tessa")
    tisch.gm({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    sl.warte_bis("() => App.state.roster.some(r => r.name === 'Korgo')")

    # Bogen über den echten Knopf öffnen, dann Werte in den Entwurf.
    h.reiter("bogen")
    h.page.locator("[data-act=bogen-bearbeiten]").first.click()
    h.warte_bis("() => !!App.bogenEntwurf")
    h.js("""() => { App.bogenEntwurf.parade = '9';
        App.talentEntwurf = {talents: ['schnell'], gluck: true, grosses_gluck: false};
        App.notizEdit = {id: 'nX', neu: true, gruppe: false, thema: '', titel: 'Tessas Geheimnis',
                         koerper: '', felder: []};
        App.notizenLokal = [{id: 'n1', text: 'Nur Tessa weiß das', thema: '', erledigt: false}]; }""")

    h.js("() => doLeave()")
    h.warte_bis("() => !!document.querySelector('[data-act=join-modus][data-modus=liste]')")
    h.klick("[data-act=join-modus][data-modus=liste]")
    h.page.locator(".join-char", has_text="Korgo").click()
    h.warte_bis("() => App.state.combatants.some(c => c.playerId === App.myPlayerId && c.name === 'Korgo')",
                frist=15000)
    h.page.wait_for_timeout(300)
    assert h.js("() => [App.bogenEntwurf, App.talentEntwurf, App.notizEdit, App.notizenLokal]") == [None] * 4
    h.reiter("bogen")
    assert h.page.locator("[data-act=bogen-speichern]").count() == 0
    k = _korgo(sl)
    assert not (k.get("bogen") or {}).get("parade") and not k.get("talents") and not k.get("gluck")
    assert "Nur Tessa" not in h.text()
    assert tisch.alle_fehler() == []


def test_entwurf_bleibt_beim_neuladen(tisch):
    """Gegenprobe: derselbe Charakter behält seinen Entwurf über ein Neuladen."""
    tisch.sl()
    h = tisch.handy("Tessa")
    h.reiter("bogen")
    h.page.locator("[data-act=bogen-bearbeiten]").first.click()
    h.warte_bis("() => !!App.bogenEntwurf")
    h.js("() => { App.bogenEntwurf.parade = '7'; }")
    h.reload()
    h.warte_bis("() => App.joined && App.state && App.state.combatants.some(c => c.playerId === App.myPlayerId)",
                frist=15000)
    h.page.wait_for_timeout(300)
    assert h.js("() => App.bogenEntwurf && App.bogenEntwurf.parade") == "7"
    assert tisch.alle_fehler() == []
