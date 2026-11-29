"""DAU-Test (Kalle 29.11.2026: „dümmste anzunehmende Nutzer"): was am Tisch
wirklich passiert - Handy im Hintergrund, Android wirft den Tab aus dem
Speicher, beim Zurückkommen lädt die Seite neu. Halb Getipptes muss bleiben."""


def _neu_laden(h):
    # Wie Android: erst Hintergrund (visibilitychange), dann Neuladen.
    h.page.reload()
    h.warte_bis("() => App.state && App.joined && App.myPlayerId && App.state.combatants.some(c => c.playerId === App.myPlayerId)")


def test_entwuerfe_ueberstehen_neuladen(tisch):
    tisch.sl()
    h = tisch.handy("Tessa")
    # Neue Notiz halb getippt: wird beim Verstecken gespeichert (seit 1.5.x).
    h.reiter("notizen")
    h.fill("#notiz-neu", "Der Wirt hat einen Schlüssel")
    _neu_laden(h)
    h.warte_bis("() => (App.state.meineNotizen || []).some(n => n.text === 'Der Wirt hat einen Schlüssel')")
    # Bogen mitten im Bearbeiten.
    h.reiter("bogen")
    h.klick("[data-act=bogen-bearbeiten]")
    h.fill("[data-bogen=parade]", "7")
    _neu_laden(h)
    h.warte_bis("() => document.querySelector('[data-bogen=parade]') && document.querySelector('[data-bogen=parade]').value === '7'")
    h.klick("[data-act=bogen-speichern]")
    h.warte_bis("() => !App.bogenEntwurf")
    # Steckbrief mitten im Bearbeiten.
    h.reiter("gruppe")
    h.klick(".gr-karte:has(.gr-siegel)")
    h.klick("[data-act=steck-bearbeiten]")
    h.fill("[data-steck=volk]", "Mensch")
    _neu_laden(h)
    h.warte_bis("() => document.querySelector('[data-steck=volk]') && document.querySelector('[data-steck=volk]').value === 'Mensch'")
    h.klick("[data-act=steck-speichern]")
    h.warte_bis("() => !App.steckEntwurf")
    # Gespeichert + neu geladen: kein alter Entwurf taucht wieder auf.
    _neu_laden(h)
    assert h.js("!App.bogenEntwurf && !App.steckEntwurf")
    assert not tisch.alle_fehler()


def test_entwurf_nicht_beim_anderen_spieler(tisch):
    """Verlässt jemand den Tisch und tritt neu bei, bekommt der neue Charakter
    nicht den halben Bogen des alten."""
    tisch.sl()
    h = tisch.handy("Tessa")
    h.reiter("bogen")
    h.klick("[data-act=bogen-bearbeiten]")
    h.fill("[data-bogen=parade]", "9")
    h.js("entwuerfeSichern()")
    h.js("localStorage.setItem('playerId', 'plr-anderer')")
    h.page.reload()
    h.warte_bis("() => App.state && App.role === 'player'")
    assert h.js("!App.bogenEntwurf")
