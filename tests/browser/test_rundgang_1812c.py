"""Rundgang Nachtlauf 3 (18.12.2026): Kampfhilfen „Schaden eintippen" +
Gruppenkarte mit 2 Handys - Angriff vom Handy, Schaden im Angriffs-Fenster,
Treffer-Auswahl mit 🧮. Gefunden: ergab der Schaden mehr als drei
Steigerungen (22 gegen Robustheit 6), stand „+4 Steigerungen" als Vorschlag
da, aber kein Knopf passte - nur bis +3. Eine Wild Card ohne Wunden blieb so
mit 3 Wunden stehen, statt auszufallen."""
from hilfe import voller_tisch


def _schaden(sl, wert):
    sl.js("""(v) => { const el = document.getElementById('angriff-schaden'); el.value = v;
        el.dispatchEvent(new Event('input', {bubbles: true})); }""", str(wert))
    sl.page.wait_for_timeout(300)
    return sl.js("""() => ({v: (document.querySelector('.ap-vorschlag') || {}).textContent || '',
        mark: [...document.querySelectorAll('.ap-knopf.vorschlag .ad-k-titel')].map(b => b.textContent.trim())})""")


def test_schaden_ueber_drei_steigerungen(tisch):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    g({"type": "set_kampfhilfe", "name": "schadenRechnen", "on": True})
    g({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    g({"type": "bestiary_upsert", "name": "Bootsmann", "isWildCard": True, "parade": 6, "robustheit": 7})
    sl.warte_bis("() => App.state.bestiary.some(b => b.name === 'Bootsmann')")
    boots = next(b for b in sl.state()["bestiary"] if b["name"] == "Bootsmann")
    g({"type": "add_npc_from_bestiary", "id": boots["id"]})
    g({"type": "add_npc_from_bestiary", "id": next(b for b in sl.state()["bestiary"] if b["name"] == "Pirat")["id"], "count": 1})
    g({"type": "new_round", "runde": sl.state()["round"]})
    sl.page.wait_for_timeout(2500)          # Austeil-Zeremonie vorbei
    st = sl.state()
    # Gruppenkarte: alle Piraten (Statisten, gleicher Name) teilen eine Karte.
    piraten = [c for c in st["combatants"] if c["name"].startswith("Pirat ")]
    assert len(piraten) == 3 and len({c["card"]["id"] for c in piraten}) == 1, piraten
    ziel = next(c["id"] for c in st["combatants"] if c["name"] == "Bootsmann")

    tessa = hs[0]
    cid = tessa.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    g({"type": "set_active", "id": cid})
    g({"type": "release"})
    tessa.warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", cid)
    tessa.js("(z) => gmAction({type: 'request', kind: 'attack', detail: {targetId: z}, label: '⚔'})", ziel)
    sl.warte_bis("() => !!document.querySelector('.angriff-popup-hg')")

    assert _schaden(sl, 6)["mark"] == ["Kein Schaden"]
    assert _schaden(sl, 7)["mark"] == ["Erfolg"]
    assert _schaden(sl, 19)["mark"] == ["+3"]
    for wert in (23, 31):
        r = _schaden(sl, wert)
        assert r["mark"] == ["+4"], (wert, r)
    sl.klick(".ap-knopf.vorschlag")
    sl.warte_bis("(z) => App.state.combatants.find(c => c.id === z).status.out", ziel)
    tessa.warte_bis("() => !App.state.requests.some(r => r.kind === 'attack')")

    # Treffer-Auswahl mit 🧮: die Meldung nennt, was wirklich eingetragen wird.
    # (nicht der, der gerade dran ist - der steht nicht in der Auswahl)
    pirat = next(c["id"] for c in piraten if c["id"] != sl.state()["activeId"])
    sl.js("() => { App.trefferWahl = true; render(); }")
    sl.warte_bis("() => !!document.getElementById('treffer-schaden')")
    sl.page.fill("#treffer-schaden", "30")
    sl.klick(f".treffer-zeile [data-act='treffer-auf'][data-id='{pirat}'][data-n='s']")
    sl.warte_bis("(z) => App.state.combatants.find(c => c.id === z).status.out", pirat)
    assert "+ 6" not in sl.text()
    assert not tisch.alle_fehler()
