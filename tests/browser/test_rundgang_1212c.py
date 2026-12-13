"""Rundgang Nachtlauf 3 (12.12.2026): Horde mit Gruppenkarte (gleiche
Statisten teilen EINE Karte) + SL-Gruppen + Nahkampf mit 2 Handys. Der Erste
der Horde wird pausiert/entfernt, während die Horde dran ist; Gruppe zieht in
den Nahkampf, wird aufgelöst; Lasso-Auswahl im Board; alle pausiert und
zurück. Gefunden (Server-Zufall, test_gruppen_zufall): Karte des Ersten lag im
Stapel UND vor den anderen; nach „alle pausiert + austeilen" war ein Spieler
ohne Karte dran."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def test_horde_mit_gruppenkarte(tisch, server):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    for h in hs: _weg(h)
    g({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    g({"type": "add_npc", "name": "Ork", "count": 4})
    sl.warte_bis("() => App.state.combatants.filter(c => /^Ork \\d/.test(c.name)).length === 4")
    g({"type": "new_round", "runde": sl.state()["round"]})
    st = sl.state()
    orks = [c for c in st["combatants"] if c["name"].startswith("Ork ")]
    assert len({c["card"]["id"] for c in orks}) == 1
    erster = next(c for c in orks if not c.get("karteGeteilt"))
    karte = erster["card"]["id"]

    # Horde ist dran, der Erste fällt und wird entfernt.
    g({"type": "set_active", "id": erster["id"]}); g({"type": "release"})
    g({"type": "apply_hit", "id": erster["id"], "steigerungen": 2})
    g({"type": "remove_combatant", "id": erster["id"]})
    st = sl.state()
    rest = [c for c in st["combatants"] if c["name"].startswith("Ork ")]
    assert all(c["card"]["id"] == karte for c in rest)
    assert sum(not c.get("karteGeteilt") for c in rest) == 1
    assert karte not in {k["id"] for k in st.get("discard", [])}

    # SL-Gruppe aus den Orks, in den Nahkampf, Spieler dazu, auflösen.
    ids = [c["id"] for c in rest]
    g({"type": "group_create", "name": "Horde", "ids": ids})
    gid = sl.state()["groups"][-1]["id"]
    g({"type": "group_move", "group": gid, "zone": 0})
    ich = [h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id") for h in hs]
    g({"type": "set_zone_many", "ids": ich, "zone": 0})
    for h in hs:
        h.warte_bis("() => document.querySelectorAll('.band-melee .zone-token').length >= 5", frist=10000)
        h.kein_waagrechtes_scrollen("Horde im Nahkampf")
    g({"type": "group_delete", "group": gid})
    g({"type": "confirm_turn"})

    # Alle pausiert, austeilen, alle zurück, freigeben: keiner ohne Karte dran.
    for c in sl.state()["combatants"]:
        g({"type": "bench", "id": c["id"], "on": True})
    g({"type": "deal_current"})
    g({"type": "unbench_all"})
    g({"type": "release"})
    st = sl.state()
    if st["phase"] == "running":
        assert next(c for c in st["combatants"] if c["id"] == st["activeId"]).get("card")
    g({"type": "new_round", "runde": st["round"]})
    g({"type": "release"})
    for h in hs:
        h.page.reload(); h.page.wait_for_timeout(1500); _weg(h)
        h.kein_waagrechtes_scrollen("nach neuer Runde")
    sl.page.wait_for_timeout(500)
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
