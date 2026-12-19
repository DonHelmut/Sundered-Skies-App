"""Rundgang Nachtlauf 3 (19.12.2026): mitten in der Runde umbauen, mit drei
Handys - die Spielerin, die gerade dran ist, pausieren und zurückholen, neue
Karte ziehen (vor und nach dem eigenen Zug), Verstärkung dazu, den aktiven
Gegner entfernen, Ausgeschaltete abräumen. Danach muss für alle klar sein,
wer dran ist, und nur das passende Handy bekommt die Daumen-Leiste.
Gefunden: „🔄 Neu ziehen" im Menü einer pausierten Figur gab ihr eine Karte,
die bis zur nächsten Runde im Stapel fehlte - Pausierte bekommen sonst nie
Karten. Jetzt fehlt der Knopf dort, und der Server lehnt ab."""
from hilfe import voller_tisch


def _st(sl):
    return sl.state()


def _dran_auf_handys(hs, sl):
    """Jedes Handy kennt denselben Aktiven wie der SL; nur das Handy der
    aktiven Figur (bei laufendem Zug) zeigt Zug-Knöpfe."""
    aktiv = _st(sl)["activeId"]
    phase = _st(sl)["phase"]
    for h in hs:
        h.warte_bis("(a) => App.state.activeId === a", aktiv)
        eigen = h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
        knopf = h.js("!!document.querySelector('[data-act=confirm-turn], [data-act=zug-fertig]')")
        if eigen == aktiv and phase == "running":
            pass
        else:
            assert not knopf, (h.name, "Zug-Knopf ohne eigenen Zug", aktiv, phase)


def test_umbauen_mitten_in_der_runde(tisch, server):
    sl, hs = voller_tisch(tisch, (("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "iphone")))
    g = tisch.gm
    g({"type": "new_round", "runde": sl.state()["round"]})
    sl.page.wait_for_timeout(2500)
    ids = {h.name: h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id") for h in hs}

    # 1) Tessa dran, Zug läuft -> SL pausiert sie: der Nächste ist dran,
    # Tessa hat keine Karte mehr, ihr Menü bietet kein „Neu ziehen" an.
    g({"type": "set_active", "id": ids["Tessa"]})
    g({"type": "release"})
    hs[0].warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", ids["Tessa"])
    g({"type": "bench", "id": ids["Tessa"], "on": True})
    sl.warte_bis("(i) => App.state.activeId !== i", ids["Tessa"])
    _dran_auf_handys(hs, sl)
    stapel = len(_st(sl)["deck"]) if "deck" in _st(sl) else None
    sl.js("(i) => { App.kontextMenue = {id: i, x: 400, y: 300}; render(); }", ids["Tessa"])
    sl.warte_bis("() => !!document.querySelector('.km-btn')")
    assert not sl.locator(f".km-btn[data-act=redraw][data-id='{ids['Tessa']}']").count()
    sl.js("() => { App.kontextMenue = null; render(); }")
    g({"type": "redraw", "id": ids["Tessa"]})          # alter Weg: abgelehnt
    sl.page.wait_for_timeout(300)
    assert not sl.js("(i) => App.state.combatants.find(c => c.id === i).card", ids["Tessa"])
    if stapel is not None:
        assert len(_st(sl)["deck"]) == stapel
    g({"type": "bench", "id": ids["Tessa"], "on": False})
    sl.warte_bis("(i) => !App.state.combatants.find(c => c.id === i).benched", ids["Tessa"])

    # 2) Korgo zieht neu, während er dran ist: bleibt dran, Zug läuft weiter.
    g({"type": "set_active", "id": ids["Korgo"]})
    g({"type": "release"})
    hs[1].warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", ids["Korgo"])
    g({"type": "redraw", "id": ids["Korgo"]})
    hs[1].warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'"
                    " && !!App.state.combatants.find(c => c.id === i).card", ids["Korgo"])
    _dran_auf_handys(hs, sl)

    # 3) Verstärkung für einen Piraten, dann den aktiven Piraten entfernen.
    pirat = next(c for c in _st(sl)["combatants"] if c["name"].startswith("Pirat "))
    vorher = len(_st(sl)["combatants"])
    g({"type": "npc_verstaerkung", "id": pirat["id"], "count": 2})
    sl.warte_bis("(n) => App.state.combatants.length === n + 2", vorher)
    g({"type": "set_active", "id": pirat["id"]})
    g({"type": "remove_combatant", "id": pirat["id"]})
    sl.warte_bis("(i) => !App.state.combatants.some(c => c.id === i)", pirat["id"])
    assert _st(sl)["activeId"] != pirat["id"]
    _dran_auf_handys(hs, sl)

    # 4) Alle Gegner aus, abräumen, während einer von ihnen dran ist.
    for c in _st(sl)["combatants"]:
        if c["kind"] == "npc" and not c.get("ally"):
            g({"type": "set_status", "id": c["id"], "out": True})
    feind = next(c for c in _st(sl)["combatants"] if c["kind"] == "npc" and not c.get("ally"))
    g({"type": "set_active", "id": feind["id"]})
    g({"type": "clear_defeated"})
    sl.warte_bis("() => !App.state.combatants.some(c => c.kind === 'npc' && !c.ally)")
    assert _st(sl)["activeId"] in [c["id"] for c in _st(sl)["combatants"]]
    _dran_auf_handys(hs, sl)

    # 5) Neue Runde: jeder, der mitspielt, hat eine Karte, keine doppelt.
    g({"type": "new_round", "runde": sl.state()["round"]})
    sl.page.wait_for_timeout(2500)
    st = _st(sl)
    assert not [c["name"] for c in st["combatants"] if not c.get("benched") and not c.get("card")]
    eigene = [c["card"]["id"] for c in st["combatants"] if c.get("card") and not c.get("karteGeteilt")]
    assert len(eigene) == len(set(eigene))
    _dran_auf_handys(hs, sl)

    # 6) Naxor ist dran, sein Handy fällt aus dem WLAN, der SL pausiert ihn
    # und Korgo zieht neu - dann Laptop zu und wieder auf. Danach sieht jeder
    # denselben Stand, Naxor hat keine Zug-Knöpfe.
    g({"type": "set_active", "id": ids["Naxor"]})
    g({"type": "release"})
    hs[2].warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", ids["Naxor"])
    hs[2].ctx.set_offline(True)
    g({"type": "bench", "id": ids["Naxor"], "on": True})
    g({"type": "redraw", "id": ids["Korgo"]})
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).benched", ids["Naxor"])
    stand = {c["id"]: ((c.get("card") or {}).get("id"), bool(c.get("benched"))) for c in _st(sl)["combatants"]}
    aktiv = _st(sl)["activeId"]
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    hs[2].ctx.set_offline(False)
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    neu = {c["id"]: ((c.get("card") or {}).get("id"), bool(c.get("benched"))) for c in _st(sl)["combatants"]}
    assert neu == stand
    assert _st(sl)["activeId"] == aktiv
    _dran_auf_handys(hs, sl)
    assert not hs[2].js("!!document.querySelector('[data-act=hold], [data-act=handy-angriff]')")
    for h in hs:
        h.kein_waagrechtes_scrollen("nach Neustart")
    assert not tisch.alle_fehler()
