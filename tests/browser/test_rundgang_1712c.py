"""Rundgang Nachtlauf 3 (17.12.2026): Kommen und Gehen mitten im Kampf mit
drei Handys - neues Handy mitten in der Runde, SL wirft eine Figur im
eigenen Zug raus (Kick), Verlassen mit offenem Angriff, SL benennt einen
Charakter um, ein zweites Handy will eine gerade gespielte Figur und
übernimmt sie, sobald das alte Handy weg ist. Die Server-Seite davon
prüft tests/test_beitritt_zufall.py mit Zufalls-Abläufen.
Gefunden: „„Korgo“ ist gerade auf einem anderen Handy“ blieb über der
Liste stehen, obwohl Korgo dort längst wieder frei war."""
from hilfe import voller_tisch


def _app(h):
    return h.js("() => document.getElementById('app').innerText")


def _figur(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId)")


def _chronik_zu(h):
    """Wer mitten im Abend beitritt, bekommt zuerst „Was bisher geschah“ und
    die Nachrichten des Abends - beides wegtippen."""
    h.page.wait_for_timeout(600)
    for _ in range(4):
        for sel in ("[data-act=dismiss-msg]", ".protokoll-fenster [data-act=prot-zu]"):
            k = h.page.locator(sel)
            if k.count():
                try: k.first.click(timeout=1500)
                except Exception: pass
                h.page.wait_for_timeout(250)


def test_kommen_und_gehen(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein")))
    g = tisch.gm
    t, k = hs

    # 1) Neues Handy mitten in der Runde: dabei, ohne Karte, nicht dran.
    n = tisch.handy("Naxor", "gross")
    _chronik_zu(n)
    nax = _figur(n)
    assert not nax.get("card")
    n.reiter("kampf")
    n.kein_waagrechtes_scrollen("mitten in der Runde")

    # 2) Kick im eigenen Zug mit offenem Abwarten-Wunsch: Zug geht weiter,
    # Anfrage weg, Handy landet (nach der Aufdeck-Sperre) auf der Beitrittsseite.
    kid = _figur(k)["id"]
    g({"type": "set_active", "id": kid})
    g({"type": "release"})
    k.js("() => gmAction({type:'request', kind:'hold', label:'Abwarten'})")
    sl.warte_bis("(id) => App.state.requests.some(r => r.combatantId === id)", kid)
    g({"type": "remove_combatant", "id": kid})
    st = sl.state()
    assert st["activeId"] != kid and all(r["combatantId"] != kid for r in st["requests"])
    k.warte_bis("() => document.getElementById('app').innerText.includes('Beitreten')", frist=8000)

    # 3) Verlassen im eigenen Zug mit offenem Angriff.
    tid = _figur(t)["id"]
    g({"type": "set_active", "id": tid})
    g({"type": "release"})
    ziel = next(c["id"] for c in sl.state()["combatants"] if c["name"] == "Pirat 1")
    t.js("(z) => gmAction({type:'request', kind:'attack', detail:{targetId:z}, label:'Angriff'})", ziel)
    sl.warte_bis("(id) => App.state.requests.some(r => r.combatantId === id && r.kind === 'attack')", tid)
    t.js("() => doLeave()")
    sl.warte_bis("(id) => !App.state.combatants.some(c => c.id === id)", tid)
    st = sl.state()
    assert st["activeId"] != tid and not any(r["combatantId"] == tid for r in st["requests"])
    assert "Beitreten" in _app(t)

    # 4) Korgo kommt zurück, SL benennt ihn um -> Handy zeigt den neuen Namen.
    k.page.locator("[data-act=join-als]").filter(has_text="Korgo").first.click()
    k.warte_bis("() => App.joined && App.state.combatants.some(c => c.playerId === App.myPlayerId)", frist=10000)
    _chronik_zu(k)
    kchar = next(r for r in sl.state()["roster"] if r["name"] == "Korgo")
    g({"type": "roster_upsert", "id": kchar["id"], "name": "Korgo Eisenhand", "isWildCard": True})
    k.warte_bis("() => document.getElementById('app').innerText.includes('Korgo Eisenhand')")

    # 5) Zweites Handy will Korgo -> „gerade auf einem anderen Handy“. Ist das
    # alte Handy weg, verschwindet die Meldung, und Korgo lässt sich nehmen.
    z = tisch.handy_offen("klein", name="Zweites")
    # In der Liste ist Korgo gesperrt („wird gespielt“) - über „Neuen
    # Charakter“ mit gleichem Namen kommt die Meldung.
    z.klick("[data-act=join-modus][data-modus=neu]")
    z.fill("#joinneu", "korgo eisenhand")
    z.klick("[data-act=join-neu]")
    z.warte_bis("() => document.getElementById('app').innerText.includes('auf einem anderen Handy')")
    z.kein_waagrechtes_scrollen("Meldung belegt")
    kpid = k.js("App.myPlayerId")
    k.ctx.close()
    sl.warte_bis("(id) => App.state.players.some(p => p.id === id && !p.connected)", kpid, frist=30000)
    z.warte_bis("() => !document.getElementById('app').innerText.includes('auf einem anderen Handy')")
    z.page.locator("[data-act=join-als]").filter(has_text="Korgo Eisenhand").first.click()
    z.warte_bis("() => App.joined && App.state.combatants.some(c => c.playerId === App.myPlayerId)", frist=10000)
    _chronik_zu(z)
    assert _figur(z)["name"] == "Korgo Eisenhand"
    namen = [c["name"] for c in sl.state()["combatants"] if c.get("playerId")]
    assert sorted(namen) == ["Korgo Eisenhand", "Naxor"], namen

    for h in (n, z):
        for r in ("kampf", "gruppe", "notizen", "bogen"):
            h.reiter(r)
            h.kein_waagrechtes_scrollen(r)
    assert not tisch.alle_fehler(), tisch.alle_fehler()
