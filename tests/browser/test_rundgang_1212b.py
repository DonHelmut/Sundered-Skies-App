"""Rundgang Nachtlauf 2 (12.12.2026): Angriffe von zwei Handys auf dasselbe
Ziel, Ziel verschwindet, während der Angriff noch beim SL liegt (entfernt,
„Ausgeschaltete weg", Kampf abräumen), Gruppen ziehen/auflösen.
Gefunden: Angriff auf ein entferntes Ziel blieb liegen - Handy zeigte
„Angriff auf ? gemeldet" und kein ⚔ Angreifen mehr, bis der SL ihn wegtippte."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _ich(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")


def _dran(tisch, h, cid):
    tisch.gm({"type": "set_active", "id": cid})
    tisch.gm({"type": "release"})
    h.warte_bis("(i) => App.state.activeId === i && App.state.phase === 'running'", cid, frist=10000)


def _angreifen(h, sl, ziel_id):
    """Über die echten Knöpfe: ⚔ Angreifen, Ziel antippen."""
    for _ in range(4):
        _weg(h)
        k = h.locator("[data-act=angriff-waehlen]:not([data-zurueck])")
        k.first.wait_for(timeout=15000); h.page.wait_for_timeout(750)
        k.first.click()
        z = h.locator(f"[data-act=angriff-auf][data-id='{ziel_id}']")
        try:
            z.first.wait_for(timeout=3000); h.page.wait_for_timeout(750)
            z.first.click()
            sl.warte_bis("(i) => App.state.requests.some(r => r.kind === 'attack'"
                         " && r.detail.targetId === i)", ziel_id, frist=3000)
            return
        except Exception:  # noqa: BLE001 - Tipp fiel in die Sperre der Daumen-Leiste
            if h.locator("[data-act=angriff-waehlen][data-zurueck]").count():
                h.locator("[data-act=angriff-waehlen][data-zurueck]").first.click()
    raise AssertionError("Angriff kam nicht beim SL an")


def _angriff_von(sl, cid):
    return sl.js("(i) => (App.state.requests.find(r => r.kind === 'attack' && r.combatantId === i) || {}).id", cid)


def test_angriff_ziel_verschwindet(tisch, server):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    for h in hs: _weg(h)
    tessa, korgo = (_ich(h) for h in hs)
    st = sl.state()
    piraten = [c["id"] for c in st["combatants"] if c["name"].startswith("Pirat ")]
    moewe = next(c["id"] for c in st["combatants"] if c["name"].startswith("Möwe"))
    for p in piraten + [moewe]:
        g({"type": "set_zone", "id": p, "zone": 0})
    g({"type": "set_zone_many", "ids": [tessa, korgo], "zone": 0})

    # 1) Beide greifen denselben Piraten an; Tessa schaltet ihn aus, dann
    #    entscheidet der SL Korgos Angriff mit „Treffer".
    _dran(tisch, hs[0], tessa); _angreifen(hs[0], sl, piraten[0])
    _dran(tisch, hs[1], korgo); _angreifen(hs[1], sl, piraten[0])
    g({"type": "resolve_attack", "id": _angriff_von(sl, tessa), "ergebnis": "treffer", "steigerungen": 4})
    g({"type": "resolve_attack", "id": _angriff_von(sl, korgo), "ergebnis": "treffer", "steigerungen": 0})
    hs[1].warte_bis("() => (App.state.messages || []).some(m => /schon/.test(m.text))", frist=10000)
    assert not hs[1].js("() => (App.state.messages || []).some(m => /Daneben/.test(m.text))")

    # 2) Ziel wird entfernt, während der Angriff noch offen ist.
    _dran(tisch, hs[1], korgo); _angreifen(hs[1], sl, piraten[1])
    g({"type": "remove_combatant", "id": piraten[1]})
    sl.warte_bis("() => !App.state.requests.some(r => r.kind === 'attack')")
    _weg(hs[1])
    hs[1].locator("[data-act=angriff-waehlen]").first.wait_for(timeout=10000)
    assert hs[1].locator(".angriff-wartet").count() == 0

    # 3) „Ausgeschaltete weg" mit offenem Angriff auf den K.O.-Piraten.
    _dran(tisch, hs[0], tessa); _angreifen(hs[0], sl, moewe)
    g({"type": "apply_hit", "id": moewe, "steigerungen": 4})
    g({"type": "clear_defeated"})
    sl.warte_bis("() => !App.state.requests.some(r => r.kind === 'attack')")

    # 4) Gruppe: Kapitän + Lotse, ziehen, auflösen während die Gruppe dran ist.
    st = sl.state()
    kap = next(c["id"] for c in st["combatants"] if c.get("anon"))
    g({"type": "group_create", "name": "Brücke", "ids": [kap]})
    gid = sl.state()["groups"][0]["id"]
    g({"type": "group_move", "group": gid, "zone": 2})
    g({"type": "set_active", "id": kap}); g({"type": "release"})
    g({"type": "group_delete", "group": gid})
    g({"type": "confirm_turn"})
    g({"type": "new_round"})

    # 5) Kampf abräumen mit offenem Angriff: nichts bleibt hängen.
    _dran(tisch, hs[0], tessa); _angreifen(hs[0], sl, kap)
    g({"type": "clear_all"})
    sl.warte_bis("() => !App.state.requests.some(r => r.kind === 'attack')")
    for h in hs:
        h.page.wait_for_timeout(400)
        h.kein_waagrechtes_scrollen("nach Angriffen")
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []
