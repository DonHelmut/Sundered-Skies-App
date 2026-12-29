"""Rundgang Nachtlauf 3 (13.12.2026): Bibliothek und Begegnungen mitten im
Abend mit 3 Handys - SL benennt Charaktere um, stellt Wild Card auf Statist
(mit 3 Wunden), löscht den Charakter eines verbundenen Handys aus der Liste,
setzt eine Begegnung „ersetzen" ein, während ein Angriff vom Handy offen ist,
holt Verstärkung. Handys laden neu, nichts darf hängen oder Fehler werfen.
Gefunden: Wild Card -> Statist mit 3 Wunden blieb stehen (Statisten sind bei
der 3. Wunde raus) - jetzt K.O. wie bei set_status."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _ich(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId)")


def test_bibliothek_mitten_im_abend(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    tessa, korgo, naxor = (_ich(h) for h in hs)

    # Umbenennen in der Charakterliste -> Handy zeigt den neuen Namen.
    g({"type": "roster_upsert", "id": tessa["characterId"], "name": "Tessa die Kühne", "isWildCard": True})
    hs[0].warte_bis("() => document.body.innerText.includes('Tessa die Kühne')", frist=8000)

    # Wild Card mit 3 Wunden -> Statist: raus, Handy zeigt das ohne Fehler.
    g({"type": "set_status", "id": korgo["id"], "wounds": 3})
    g({"type": "roster_upsert", "id": korgo["characterId"], "name": "Korgo", "isWildCard": False})
    st = sl.state()
    k = next(c for c in st["combatants"] if c["id"] == korgo["id"])
    assert k["status"]["out"] and k["status"]["wounds"] == 0, k["status"]   # Regelbuch: 1. Wunde
    hs[1].page.wait_for_timeout(500)
    hs[1].kein_waagrechtes_scrollen("Statist K.O.")

    # Angriff vom Handy offen, dann SL setzt Begegnung „ersetzen" ein.
    gegner = next(c for c in st["combatants"] if c["kind"] == "npc" and not c.get("ally"))
    hs[2].js("(z) => gmAction({type: 'request', kind: 'attack', detail: {zielId: z, ziel: z}, label: '⚔'})", gegner["id"])
    sl.page.wait_for_timeout(500)
    enc = st["encounters"][0]
    g({"type": "start_encounter", "id": enc["id"], "ersetzen": True})
    st = sl.state()
    ids = {c["id"] for c in st["combatants"]}
    assert all(r.get("combatantId") in ids for r in st["requests"])
    assert gegner["id"] not in ids

    # Charakter eines verbundenen Handys aus der Liste löschen, Handy lädt neu.
    g({"type": "roster_delete", "id": naxor["characterId"]})
    hs[2].reload(); hs[2].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _weg(hs[2])
    assert hs[2].js("!!App.state.combatants.find(c => c.playerId === App.myPlayerId)")

    # Verstärkung + Begegnung dazu mitten in der Runde, dann Runde durchspielen.
    npc = next(c for c in sl.state()["combatants"] if c["kind"] == "npc")
    g({"type": "npc_verstaerkung", "id": npc["id"], "count": 2})
    g({"type": "add_encounter", "id": enc["id"]})
    for _ in range(12):
        g({"type": "release"}); g({"type": "confirm_turn"})
    g({"type": "new_round"})
    st = sl.state()
    assert st["activeId"] != korgo["id"]
    for h in hs:
        h.page.wait_for_timeout(300)
        h.kein_waagrechtes_scrollen("nach Begegnung")
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log, log[-3000:]
