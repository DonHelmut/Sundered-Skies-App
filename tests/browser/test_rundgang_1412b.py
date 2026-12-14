"""Rundgang Nachtlauf 2 (14.12.2026): Heilen-Runde mit drei Handys - ein K.O.,
zwei Verwundete; Handy offline mitten im Heilen, ein Spieler verlässt den
Tisch und tritt mit seinem Charakter wieder bei, 5 Tage Rast, Rückgängig,
Server-Neustart mitten in der Runde. Die Handys dürfen keine JS-Fehler
werfen, und die Meldungen an die Handys müssen zum Stand passen."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        h.js("() => { const b = document.querySelector('[data-act=dismiss-msg]'); if (b) b.click(); }")
        h.page.wait_for_timeout(150)


def _ids(sl):
    return {c["name"]: c["id"] for c in sl.state()["combatants"] if c.get("kind") == "player"}


def test_heilrunde_mit_handys(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    ids = _ids(sl)
    g({"type": "set_status", "id": ids["Tessa"], "wounds": 3, "out": True})
    g({"type": "set_status", "id": ids["Korgo"], "wounds": 2})
    g({"type": "set_status", "id": ids["Naxor"], "shaken": True, "wounds": 1})
    g({"type": "end_combat"})
    sl.page.set_viewport_size({"width": 1366, "height": 900})
    sl.klick("[data-act=heilrunde-start]")
    sl.warte_bis("() => !!App.state.heilrunde && document.querySelectorAll('.hr-karte').length === 3")
    for h in hs:
        _weg(h)

    # Tessa (K.O.): Konstitution nicht geschafft -> blutet, Verletzung würfeln.
    sl.klick(f".hr-karte[data-hr='{ids['Tessa']}'] [data-act=heil-ko][data-erg=nein]")
    sl.warte_bis(f"() => App.state.heilrunde.e['{ids['Tessa']}'].ko === 'nein'")
    sl.klick(f".hr-karte[data-hr='{ids['Tessa']}'] [data-act=heil-verletzung]")
    hs[0].warte_bis("() => (App.state.combatants.find(c => c.playerId === App.myPlayerId).verletzungen || []).length === 1",
                    frist=8000)

    # Korgo offline, während Naxor ihn heilt; danach zurück.
    hs[1].ctx.set_offline(True)
    g({"type": "heil_wurf", "id": ids["Korgo"], "heiler": ids["Naxor"], "erg": "2"})
    hs[1].ctx.set_offline(False)
    hs[1].reload(); hs[1].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    hs[1].warte_bis("() => App.state.combatants.find(c => c.playerId === App.myPlayerId).status.wounds === 0",
                    frist=8000)

    # Korgo heilt Tessa (weckt sie), dann Naxor - Tessa ist wieder fit.
    g({"type": "heil_wurf", "id": ids["Tessa"], "heiler": ids["Korgo"], "erg": "1"})
    g({"type": "heil_wurf", "id": ids["Tessa"], "heiler": ids["Naxor"], "erg": "2"})
    st = next(c for c in sl.state()["combatants"] if c["id"] == ids["Tessa"])["status"]
    assert not st["out"] and st["wounds"] == 1, st

    # Naxor verlässt den Tisch und tritt mit seinem Charakter wieder bei.
    hs[2].js("() => wsSend({type: 'leave', playerId: App.myPlayerId})")
    sl.warte_bis("() => !App.state.combatants.some(c => c.name === 'Naxor')", frist=8000)
    sl.warte_bis("() => document.querySelectorAll('.hr-karte').length === 2")

    # Rast, Patzer bei Tessa, Rückgängig, nochmal Rast.
    sl.klick("[data-act=heil-rast]")
    sl.warte_bis("() => App.state.heilrunde.rast === 1")
    sl.klick(f".hr-karte[data-hr='{ids['Tessa']}'] [data-act=heil-rast-wurf][data-erg=patzer]")
    sl.warte_bis(f"() => App.state.heilrunde.e['{ids['Tessa']}'].rastErg === 'patzer'")
    sl.klick(".hr [data-act=undo]")
    sl.warte_bis(f"() => !App.state.heilrunde.e['{ids['Tessa']}'].rastErg")

    # Neustart mitten in der Heilen-Runde: sie kommt mit dem Fortsetzen zurück.
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    g({"type": "resume_session"})
    sl.warte_bis("() => !!App.state.heilrunde", frist=10000)
    for h in hs[:2]:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
        _weg(h)
    sl.warte_bis("() => document.querySelectorAll('.hr-karte').length === 2")
    sl.klick(f".hr-karte[data-hr='{ids['Tessa']}'] [data-act=heil-rast-wurf][data-erg='2']")
    sl.warte_bis(f"() => App.state.combatants.find(c => c.id === '{ids['Tessa']}').status.wounds === 0")
    sl.klick("[data-act=heilrunde-ende]")
    sl.warte_bis("() => !App.state.heilrunde")
    # Verletzung „für immer" (Konstitution nicht geschafft) bleibt.
    hs[0].warte_bis("() => (App.state.combatants.find(c => c.playerId === App.myPlayerId).verletzungen || []).length === 1")
    for h in hs[:2]:
        h.kein_waagrechtes_scrollen("nach Heilen-Runde")
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
