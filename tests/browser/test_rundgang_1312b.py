"""Rundgang Nachtlauf 2 (13.12.2026): Himmelskarte, Orte-Notizen und Schiff
mit drei Handys - Orte werden von Handys umbenannt, umgehängt (anderes
Thema) und gelöscht, während sie auf der Route liegen; ein Handy ist offline,
während der SL weiterreist; Schiff bis zum Wrack und zurück; zum Schluss
Server-Neustart. Die Handys dürfen dabei keine JS-Fehler werfen, und die
Karte darf keine Geister-Orte zeigen."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        h.js("() => { const b = document.querySelector('[data-act=dismiss-msg]'); if (b) b.click(); }")
        h.page.wait_for_timeout(150)


def _ort(h, nid, name):
    h.js(f"""() => gmAction({{type: 'gruppen_notiz', op: 'neu', eintrag: {{id: '{nid}',
      text: '{name}', thema: 'Orte'}}}})""")


def test_karte_orte_schiff_mit_handys(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    for h in hs:
        _weg(h)
        h.reiter("gruppe")
    for i, name in enumerate(("Kupferklippe", "Sturmrast", "Nebelhort")):
        _ort(hs[i], f"ort-{i}", name)
    sl.warte_bis("() => App.state.gruppenNotizen.filter(e => e.thema === 'Orte').length === 3")
    for nid in ("ort-0", "ort-1", "ort-2", "ort-0"):
        g({"type": "karte", "op": "reisen", "id": nid})
    assert sl.state()["karte"]["route"] == ["ort-0", "ort-1", "ort-2", "ort-0"]
    for h in hs:
        h.warte_bis("() => document.querySelectorAll('.hm-wrap .hm-insel').length === 3", frist=8000)

    # Handy 2 benennt den Ort um -> Karte zeigt den neuen Namen.
    hs[1].js("() => gmAction({type: 'gruppen_notiz', op: 'aendern', id: 'ort-1', text: 'Sturmrast-Hafen'})")
    for h in hs:
        h.warte_bis("() => document.querySelector('.hm-wrap').textContent.includes('Sturmrast-Hafen')", frist=8000)

    # Handy 3 hängt den Ort in ein anderes Thema -> er ist kein Ort mehr.
    hs[2].js("() => gmAction({type: 'gruppen_notiz', op: 'aendern', id: 'ort-2', thema: 'Beute'})")
    for h in hs:
        h.warte_bis("() => !document.querySelector('.hm-wrap').textContent.includes('Nebelhort')", frist=8000)
    # Handy 1 offline, SL reist weiter, Handy 2 löscht Sturmrast-Hafen.
    hs[0].ctx.set_offline(True)
    g({"type": "karte", "op": "neu", "name": "Glutsee"})
    hs[1].js("() => gmAction({type: 'gruppen_notiz', op: 'loeschen', id: 'ort-1'})")
    sl.warte_bis("() => !App.state.gruppenNotizen.some(e => e.id === 'ort-1')")
    hs[0].ctx.set_offline(False)
    hs[0].reload(); hs[0].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _weg(hs[0]); hs[0].reiter("gruppe")
    for h in hs:
        h.warte_bis("() => document.querySelector('.hm-wrap') && document.querySelector('.hm-wrap').textContent.includes('Glutsee')", frist=8000)
        txt = h.js("() => document.querySelector('.hm-wrap').textContent")
        assert "Sturmrast" not in txt and "Nebelhort" not in txt, txt
        h.kein_waagrechtes_scrollen("Karte nach Löschen")
    # SL-Panel und Reise-Liste zeigen ebenfalls keine Geister.
    sl.page.set_viewport_size({"width": 1400, "height": 1000})
    from hilfe import panel_auf
    panel_auf(sl, "karte")
    sl.warte_bis("() => !!document.querySelector('.hm-sl .hm-svg')")
    assert "Sturmrast" not in sl.page.inner_text(".hm-sl")
    # Zurück verreisen bis vor den Anfang, dann weiter - nichts wirft.
    for _ in range(8):
        g({"type": "karte", "op": "zurueck"})
    assert sl.state()["karte"]["route"] == []
    g({"type": "karte", "op": "reisen", "id": "ort-0"})
    # Thema zurück auf Orte: Nebelhort taucht als Ort wieder auf (Platz gemerkt).
    hs[2].js("() => gmAction({type: 'gruppen_notiz', op: 'aendern', id: 'ort-2', thema: 'Orte'})")
    g({"type": "karte", "op": "reisen", "id": "ort-2"})
    for h in hs:
        h.warte_bis("() => document.querySelector('.hm-wrap').textContent.includes('Nebelhort')", frist=8000)

    # Schiff: Name, Hält 3, bis zum Wrack, dann repariert.
    g({"type": "schiff", "werte": {"name": "Sturmkrähe", "haelt": 3}})
    for n in (1, 2, 3, 4, 3, 0):
        g({"type": "schiff", "werte": {"schaden": n}})
    for h in hs:
        h.warte_bis("() => !!document.querySelector('.ls-karte')", frist=8000)
        h.kein_waagrechtes_scrollen("Schiff")
    g({"type": "schiff", "werte": {"haelt": 1, "schaden": 1}})
    g({"type": "schiff", "feld": "schaden", "plus": 5})
    assert sl.state()["schiff"]["schaden"] <= 2

    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    # Karte/Schiff wurden vor dem Neustart geändert - das darf den gespeicherten
    # Kampf nicht verworfen haben: Fortsetzen holt ihn zurück.
    assert sl.state()["hasSavedSession"]
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
        _weg(h)
        h.reiter("gruppe")
        h.warte_bis("() => !!document.querySelector('.hm-wrap .hm-svg') && !!document.querySelector('.ls-karte')", frist=8000)
    st = sl.state()
    assert st["karte"]["route"][-1] == "ort-2" and st["schiff"]["name"] == "Sturmkrähe"
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []


def test_heilrunde_leertaste_teilt_nicht_aus(tisch):
    """Heilen-Runde nach dem Kampf: das Panel ersetzt den Kampf. Leertaste/
    Enter teilten trotzdem still eine neue Kampfrunde aus (Tastenkürzel ohne
    aktiven Zug = „Austeilen") - die Handys bekamen Karten, der SL sah nur die
    Heilen-Karten."""
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    ids = {c["name"]: c["id"] for c in sl.state()["combatants"] if c.get("kind") == "player"}
    g({"type": "end_combat"})
    g({"type": "set_status", "id": ids["Tessa"], "wounds": 2})
    sl.page.set_viewport_size({"width": 1366, "height": 768})
    sl.klick("[data-act=heilrunde-start]")
    sl.warte_bis("() => !!App.state.heilrunde && !!document.querySelector('.hr')")
    runde = sl.state()["round"]
    sl.page.mouse.click(5, 5)
    for taste in (" ", "Enter", "t", "w"):
        sl.page.keyboard.press(taste if taste != " " else "Space")
        sl.page.wait_for_timeout(300)
    st = sl.state()
    assert st["round"] == runde and not st["activeId"], (runde, st["round"], st["activeId"])
    # Wird trotzdem ausgeteilt (anderer Weg), endet die Heilen-Runde - sonst
    # verdeckte sie den neuen Kampf.
    g({"type": "new_round", "runde": st["round"]})
    sl.warte_bis("() => !App.state.heilrunde")
    assert tisch.alle_fehler() == []
