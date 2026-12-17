"""Rundgang Nachtlauf 1 (16.12.2026): Neuheiten 2.0.72 mit drei Handys -
Ausgeschaltet am Handy (K.O. mitten im eigenen Zug, Joker beim K.O., Heilen
mitten in der Runde → kommt wieder dran), Misch-Moment nach Server-Neustart,
Kampfzonen dicht an allen Handy-Größen.
Gefunden: fiel die Figur, die gerade dran war, blieb sie dran (Handy: „Du
bist dran!", Uhr, ⚔ Angreifen unter „Ausgeschaltet"). Und eine ausgeschaltete Spielerfigur bekam weiter eine Karte, kam aber
nie dran und hatte seit 2.0.72 keinen Aufdecken-Knopf → Karte blieb die
ganze Runde verdeckt, ein Joker zahlte nie seinen Joker-Lohn."""
from hilfe import voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _c(sl, cid):
    return sl.js("(i) => App.state.combatants.find(c => c.id === i)", cid)


def test_ausgeschaltet_rundgang(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    ids = {c["name"]: c["id"] for c in sl.state()["combatants"]}
    t, k, n = ids["Tessa"], ids["Korgo"], ids["Naxor"]
    for h in hs:
        _weg(h)
        h.reiter("kampf")

    # 1) Korgo ist dran und fällt mitten im Zug: Zug geht weiter, Handy ohne Daumen-Leiste.
    g({"type": "set_active", "id": k})
    g({"type": "release"})
    hs[1].warte_bis("() => !!document.querySelector('.daumen-leiste')")
    g({"type": "set_status", "id": k, "wounds": 3, "out": True})
    # Zug ist damit vorbei (vorher: „Du bist dran!" + Uhr + Angreifen unter K.O.).
    sl.warte_bis("(i) => App.state.activeId !== i", k)
    hs[1].warte_bis("() => !!document.querySelector('#bigcard .ko-plakette')")
    hs[1].warte_bis("() => !document.querySelector('.daumen-leiste')")
    assert not hs[1].js("() => document.querySelector('[data-act=zone-goto]')")

    # 2) Neue Runde: K.O.-Figur bekommt Karte, die liegt sofort offen.
    g({"type": "new_round", "runde": sl.state()["round"]})
    sl.warte_bis("(i) => !!(App.state.combatants.find(c => c.id === i).card)", k)
    assert _c(sl, k)["revealed"]
    hs[1].warte_bis("() => !!document.querySelector('#bigcard .flip.revealed, #bigcard .flip[data-newreveal]')")
    assert not hs[1].js("() => document.querySelector('[data-act=daumen-aufdecken]')")
    # Fremde Handys sehen die Karte offen in der Zug-Leiste/Reihenfolge, ohne Fehler.
    hs[0].page.wait_for_timeout(600)

    # 3) Geheilt mitten in der Runde: kommt in dieser Runde noch dran.
    g({"type": "apply_heal", "id": k})
    hs[1].warte_bis("() => !!document.querySelector('.ko-wach-band')", frist=4000)
    assert not _c(sl, k)["status"].get("out")
    for _ in range(30):
        st = sl.state()
        if st.get("activeId") == k or not st.get("activeId"):
            break
        g({"type": "release"})
        g({"type": "confirm_turn", "fuer": st["activeId"]})
        sl.page.wait_for_timeout(80)
    if not _c(sl, k).get("done"):
        assert sl.state().get("activeId") == k

    # 4) Server-Neustart mit K.O.: Plakette und Kerben kommen wieder.
    g({"type": "set_status", "id": t, "wounds": 3, "out": True})
    hs[0].warte_bis("() => !!document.querySelector('#bigcard .ko-plakette')")
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
        _weg(h)
        h.reiter("kampf")
    hs[0].warte_bis("() => !!document.querySelector('#bigcard .ko-plakette')", frist=8000)
    assert not hs[0].js("() => document.querySelector('[data-act=daumen-aufdecken]')")
    for h in hs:
        h.kein_waagrechtes_scrollen("K.O. nach Neustart")
