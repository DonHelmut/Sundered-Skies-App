"""Rundgang Nachtlauf 3 (15.12.2026): Kampfzonen mit drei Handys - Bewegen
per Bahn (Tipp + Bestätigen), nur einmal je Runde, Nahkampf mit Überzahl,
fremde Figur bewegen, Server-Neustart, neue Runde, Gruppe mit Spielerin.
Gefunden: eine K.O. gegangene (oder pausierte/betäubte) Figur bekam am Handy
weiter „→ hierher"/„🏃 Rennen" und lief los; die Gruppen-Ablage zählte K.O.
Mitglieder mit."""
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


def _bahnen(h):
    return h.js("() => [...document.querySelectorAll('[data-act=zone-goto]')].map(e => Number(e.dataset.tz))")


def test_kampfzonen_rundgang(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    ids = {c["name"]: c["id"] for c in sl.state()["combatants"]}
    t, k, n = ids["Tessa"], ids["Korgo"], ids["Naxor"]
    for h in hs:
        _weg(h)
        h.reiter("kampf")
    assert _c(sl, t)["zone"] == 1
    hs[0].warte_bis("() => document.querySelectorAll('[data-act=zone-goto]').length === 3")
    assert sorted(_bahnen(hs[0])) == [0, 2, 3]

    # 1) Tessa geht in den Nahkampf: erster Tipp fragt, zweiter geht.
    bahn = hs[0].locator("[data-act=zone-goto][data-tz='0']")
    bahn.click()
    hs[0].warte_bis("() => !!document.querySelector('.zone-band.confirming')")
    assert _c(sl, t)["zone"] == 1
    hs[0].locator("[data-act=zone-goto][data-tz='0']").click()
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).zone === 0", t)
    assert _c(sl, t)["moved"] and not _c(sl, t)["ran"]
    hs[0].warte_bis("() => !document.querySelector('[data-act=zone-goto]')")
    # Zweite Bewegung derselben Runde und fremde Figur: beides zählt nicht.
    hs[0].js("(i) => gmAction({type: 'move_zone', id: i, dir: 1})", t)
    hs[1].js("(i) => gmAction({type: 'move_zone', id: i, dir: 1})", t)
    sl.page.wait_for_timeout(500)
    assert _c(sl, t)["zone"] == 0

    # Nahkampf: zwei Piraten gegen Tessa -> Überzahl +1; K.O. zählt nicht.
    g({"type": "set_zone", "id": ids["Pirat 1"], "zone": 0})
    g({"type": "set_zone", "id": ids["Pirat 2"], "zone": 0})
    hs[1].warte_bis("() => (document.querySelector('.band-melee') || {}).innerText.includes('+1')")
    g({"type": "set_status", "id": ids["Pirat 2"], "out": True})
    hs[1].warte_bis("() => !(document.querySelector('.band-melee') || {}).innerText.includes('+1')")

    # 2) Korgo geht K.O.: keine Bahnen mehr, auch der Server lehnt ab.
    assert _bahnen(hs[1])
    g({"type": "set_status", "id": k, "out": True})
    hs[1].warte_bis("() => !document.querySelector('[data-act=zone-goto]')")
    hs[1].js("(i) => gmAction({type: 'move_zone', id: i, dir: -1})", k)
    sl.page.wait_for_timeout(500)
    assert _c(sl, k)["zone"] == 1 and not _c(sl, k)["moved"]
    # Betäubt genauso; wieder wach -> Bahnen sind zurück.
    g({"type": "set_status", "id": k, "out": False})
    g({"type": "set_status", "id": k, "stunned": True})
    hs[1].page.wait_for_timeout(500)
    assert not _bahnen(hs[1])
    g({"type": "set_status", "id": k, "stunned": False})
    hs[1].warte_bis("() => document.querySelectorAll('[data-act=zone-goto]').length > 0")

    # 3) Naxor pausiert: nicht auf der Karte, keine Bahnen, Server lehnt ab.
    g({"type": "bench", "id": n, "on": True})
    hs[2].page.wait_for_timeout(500)
    assert not _bahnen(hs[2])
    hs[2].js("(i) => gmAction({type: 'move_zone', id: i, dir: -1})", n)
    sl.page.wait_for_timeout(500)
    assert _c(sl, n)["zone"] == 1
    g({"type": "bench", "id": n, "on": False})

    # 4) Neustart: Zone und „schon bewegt" bleiben; neue Runde gibt frei.
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    assert _c(sl, t)["zone"] == 0 and _c(sl, t)["moved"]
    for h in hs:
        h.reload(); h.warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
        _weg(h)
    g({"type": "new_round", "runde": sl.state()["round"]})
    assert not _c(sl, t)["moved"]
    hs[0].reiter("kampf")
    hs[0].warte_bis("() => document.querySelectorAll('[data-act=zone-goto]').length === 2")
    assert sorted(_bahnen(hs[0])) == [1, 2]

    # 5) Gruppe aus Tessa, Lotse und K.O. Korgo: Ablage zählt nur Stehende.
    # (K.O. Statisten räumt die neue Runde ab - darum Korgo.)
    g({"type": "set_status", "id": k, "out": True})
    g({"type": "group_create", "name": "Vorhut", "ids": [t, ids["Lotse Brann"], k]})
    gid = sl.state()["groups"][0]["id"]
    sl.warte_bis("(g) => !!document.querySelector(`.grp-ablage[data-group='${g}']`)", gid)
    sl.warte_bis("(g) => document.querySelector(`.grp-ablage[data-group='${g}'] .muted`).innerText.trim() === '2'",
                 gid, frist=8000)
    g({"type": "group_move", "group": gid, "zone": 3})
    assert _c(sl, t)["zone"] == 3 and _c(sl, ids["Lotse Brann"])["zone"] == 3
    assert _c(sl, k)["zone"] == 1          # K.O. bleibt liegen
    hs[0].warte_bis("() => document.querySelectorAll('[data-act=zone-goto]').length > 0")
    for h in hs:
        h.kein_waagrechtes_scrollen("Kampfzonen")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
