"""Rundgang 01.12.2026 (SL + 3 Handys durchgeklickt), zwei Fehler am Handy:

1. „Du bist 4. von 6 · du kommst als Nächstes" stand auch bei dem, der seinen
   Zug schon hatte (und bei dem, der abwartet).
2. Nach dem Neuladen kam der letzte Treffer/die letzte Heilung noch einmal groß
   - der erste Stand kommt vor dem Beitritt, ohne die Meldungen an mich.
"""


def _naechster_spieler_zug(tisch, sl, by):
    """Gegner überspringen, bis ein Spieler dran ist; gibt dessen Handy zurück."""
    for _ in range(12):
        st = sl.state()
        c = next(x for x in st["combatants"] if x["id"] == st["activeId"])
        if c.get("playerId") in by:
            return by[c["playerId"]], c
        tisch.gm({"type": "confirm_turn", "fuer": st["activeId"]})
    raise AssertionError("kein Spieler kam dran")


def test_platz_zeile_nach_eigenem_zug(tisch):
    sl = tisch.sl()
    hs = [tisch.handy("Tessa"), tisch.handy("Korgo")]
    by = {h.js("App.myPlayerId"): h for h in hs}
    tisch.gm({"type": "bestiary_upsert", "name": "Pirat", "isWildCard": False})
    pir = next(b for b in sl.state()["bestiary"] if b["name"] == "Pirat")
    tisch.gm({"type": "add_npc_from_bestiary", "id": pir["id"], "count": 3})
    tisch.gm({"type": "set_auto_release", "on": False})
    tisch.gm({"type": "new_round"})
    for h in hs:
        h.js("() => gmActionOrPlayer({type: 'reveal', id: myCombatant().id})")
    h, c = _naechster_spieler_zug(tisch, sl, by)
    tisch.gm({"type": "confirm_turn", "fuer": c["id"]})
    sl.warte_bis("(id) => App.state.activeId !== id", c["id"])
    try:
        h.warte_bis("() => /schon dran/.test((document.querySelector('.mein-platz') || {}).textContent || '')")
    except Exception:
        raise AssertionError(h.page.locator(".mein-platz").first.inner_text())
    assert tisch.alle_fehler() == []


def test_treffer_kommt_nach_neuladen_nicht_nochmal(tisch):
    sl = tisch.sl()
    h = tisch.handy("Tessa")
    cid = next(c["id"] for c in sl.state()["combatants"] if c["name"] == "Tessa")
    tisch.gm({"type": "apply_hit", "id": cid})
    h.warte_bis("() => !!document.querySelector('.treffer-moment')")
    h.page.wait_for_timeout(3000)
    h.page.reload()
    h.warte_bis("() => App.joined && App.myPlayerId && App.state")
    h.page.wait_for_timeout(1500)
    assert not h.js("() => !!document.querySelector('.treffer-moment, .kampf-toast')"), \
        "letzter Treffer kam nach dem Neuladen nochmal"
    # Neue Meldungen kommen weiter an
    tisch.gm({"type": "apply_heal", "id": cid})
    h.warte_bis("() => !!document.querySelector('.kampf-toast')")
    assert tisch.alle_fehler() == []
