"""Rundgang Nachtlauf 1 (20.12.2026): der erste Abend ab leerem Datenordner,
alles über die echten Knöpfe - drei Handys treten mit neuem Charakter bei,
der SL legt den Kampf im Baukasten an (Gegner gleich dort neu), startet ihn,
und drei Runden laufen mit Gegnerzügen aus der Leiste, Wegstecken,
Erholungs-Proben, Angriffen vom Handy und dem Angriffs-Fenster.
Gefunden: Wer „✦ Wegstecken" getippt hatte und dann nicht mehr antwortete
(die Frage verschwand: eigener Zug, Heilung, Kampfende), bekam beim NÄCHSTEN
Treffer gleich „Konstitution – wie gut?" - ohne „Nein". Wer da nicht
wegstecken wollte, konnte nur „Nicht geschafft" tippen und verlor einen
Benny."""
import random


def _sichtbar(s, sel):
    return s.page.locator(sel).filter(visible=True).count() > 0


def _tipp(s, sel):
    s.page.locator(sel).filter(visible=True).first.click()


def _tipp_bis(h, sel, danach):
    """Die Daumen-Leiste schluckt Tipps bis 700 ms nach jedem Wechsel (gegen
    Fehltipps) - wie ein Mensch nochmal tippen, bis es zählt."""
    for _ in range(4):
        h.page.wait_for_timeout(750)
        _tipp(h, sel)
        try:
            h.warte_bis(danach, frist=2000)
            return
        except Exception:  # noqa: BLE001
            pass
    raise AssertionError(f"{sel} zählte nicht")


STUFE2 = "() => !!document.querySelector('[data-act=wegstecken][data-weg=\"1\"]')"


def _figur(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId)")


def test_wegstecken_frage_kommt_beim_naechsten_treffer_wieder(tisch):
    sl = tisch.sl()
    t = tisch.handy("Tessa", "iphone")
    g = tisch.gm
    g({"type": "add_npc", "name": "Pirat", "count": 1})
    g({"type": "new_round", "runde": sl.state()["round"]})
    sl.page.wait_for_timeout(2500)
    tid = _figur(t)["id"]
    pirat = next(c["id"] for c in sl.state()["combatants"] if c.get("kind") == "npc")

    def treffer():
        g({"type": "set_active", "id": pirat})
        g({"type": "apply_hit", "id": tid, "steigerungen": 1, "vonId": pirat})
        t.warte_bis("() => !!document.querySelector('[data-act=wegstecken-ja]')")

    # 1) „Wegstecken" getippt, dann kommt der eigene Zug - die Frage ist weg.
    treffer()
    _tipp_bis(t, "[data-act=wegstecken-ja]", STUFE2)
    g({"type": "set_active", "id": tid})
    g({"type": "release"})
    t.warte_bis("() => !document.querySelector('[data-act=wegstecken]')")
    # 2) Nächster Treffer: wieder erst die Frage, mit „Nein".
    g({"type": "set_status", "id": tid, "wounds": 0, "shaken": False})
    treffer()
    assert _sichtbar(t, "[data-act=wegstecken][data-nein='1']")
    assert not _sichtbar(t, "[data-act=wegstecken][data-weg='1']")
    bennies = _figur(t)["bennies"]
    _tipp_bis(t, "[data-act=wegstecken][data-nein='1']",
              "() => !App.state.combatants.find(c => c.playerId === App.myPlayerId).wegstecken")
    assert _figur(t)["bennies"] == bennies          # „Nein" kostet nichts

    # 3) Ein zweiter Treffer, während „wie gut?" offen ist, fragt neu.
    g({"type": "set_status", "id": tid, "wounds": 0, "shaken": False})
    treffer()
    _tipp_bis(t, "[data-act=wegstecken-ja]", STUFE2)
    g({"type": "apply_hit", "id": tid, "steigerungen": 1, "vonId": pirat})
    t.warte_bis("() => (App.state.combatants.find(c => c.playerId === App.myPlayerId).status || {}).wounds === 2")
    t.warte_bis("() => !!document.querySelector('[data-act=wegstecken][data-nein=\"1\"]')")
    assert not tisch.alle_fehler(), tisch.alle_fehler()


def _zug(sl, handys, rnd):
    """Ein Zug wie am Tisch: Gegner treffen über die Gegnerzug-Leiste,
    Spieler decken am Handy auf, melden Proben und greifen an, der SL
    entscheidet im Angriffs-Fenster."""
    st = sl.state()
    c = next(x for x in st["combatants"] if x["id"] == st["activeId"])
    wach = [x for x in st["combatants"] if x.get("playerId") and not x["status"].get("out")]
    if c.get("kind") == "npc":
        if wach and rnd.random() < 0.6:
            z = rnd.choice(wach)
            sel = f"[data-act=gegnerzug-treffer][data-id='{z['id']}'][data-n='{rnd.choice([0, 1, 1, 2])}']"
            if _sichtbar(sl, sel):
                _tipp(sl, sel)
                h = handys.get(z["playerId"])
                h.page.wait_for_timeout(900)
                if _sichtbar(h, "[data-act=wegstecken-ja]"):
                    if rnd.random() < 0.5:
                        _tipp(h, "[data-act=wegstecken-ja]")
                        h.page.wait_for_timeout(300)
                    k = h.page.locator("[data-act=wegstecken]").filter(visible=True)
                    if k.count():
                        k.nth(rnd.randrange(k.count())).click()
                    h.page.wait_for_timeout(400)
        _tipp(sl, "[data-act=skip-turn]")
        return
    h = handys[c["playerId"]]
    if _sichtbar(h, "[data-act=daumen-aufdecken]"):
        _tipp(h, "[data-act=daumen-aufdecken]")
        h.page.wait_for_timeout(1200)
    if _sichtbar(sl, "[data-act=release]"):
        _tipp(sl, "[data-act=release]")
    h.page.wait_for_timeout(900)
    if _sichtbar(h, ".dl-drei button"):                # Erholen / Betäubt
        k = h.page.locator(".dl-drei button").filter(visible=True)
        k.nth(rnd.randrange(k.count())).click()
        h.page.wait_for_timeout(800)
        if _sichtbar(sl, "[data-act=req-apply]"):
            _tipp(sl, "[data-act=req-apply]")
            sl.page.wait_for_timeout(600)
    if _sichtbar(h, "[data-act=angriff-waehlen]") and rnd.random() < 0.8:
        _tipp(h, "[data-act=angriff-waehlen]")
        h.page.wait_for_timeout(400)
        ziele = h.page.locator("[data-act=angriff-auf]").filter(visible=True)
        # Statisten fallen seit 2.0.95 bei der 1. Wunde: gegen Ende liegen oft
        # alle Gegner. Dann muss das Handy das sagen, statt leer zu bleiben.
        lebt = any(x.get("kind") == "npc" and not x["status"].get("out") for x in sl.state()["combatants"])
        assert ziele.count() or not lebt, "Angreifen ohne Ziele"
        if not ziele.count():
            assert "Kein Gegner in Sicht" in h.js("document.body.innerText")
            _tipp_bis(h, "[data-act=angriff-waehlen][data-zurueck]", "() => !App.angriffWahl")
            h.page.wait_for_timeout(400)
            _tipp(h, "[data-act=confirm-turn]")
            return
        ziele.nth(rnd.randrange(ziele.count())).click()
        sl.warte_bis("() => !!document.querySelector('[data-act=angriff-ergebnis]')")
        k = sl.page.locator("[data-act=angriff-ergebnis]").filter(visible=True)
        k.nth(rnd.randrange(k.count())).click()
        sl.page.wait_for_timeout(800)
    if _sichtbar(h, "[data-act=confirm-turn]"):
        _tipp(h, "[data-act=confirm-turn]")
    elif _sichtbar(sl, "[data-act=skip-turn]"):
        _tipp(sl, "[data-act=skip-turn]")


def test_erster_abend_ab_leerem_ordner(tisch):
    rnd = random.Random(7)
    sl = tisch.sl()
    hs = [tisch.handy("Tessa", "iphone", "Anna"), tisch.handy("Korgo", "klein", "Tim"),
          tisch.handy("Razgar von Jendrichingen", "se", "Jo")]
    sl.klick("[data-act=kaempfe-zeigen]")
    sl.fill("#kb-name", "Hafenüberfall")
    for name, n, p, r in (("Pirat", "3", "5", "6"), ("Kapitän Rask", "1", "7", "8 (2)")):
        sl.fill("#kbn-name", name)
        sl.fill("#kbn-anzahl", n)
        sl.fill("#kbn-parade", p)
        sl.fill("#kbn-robustheit", r)
        sl.klick("[data-act=kb-neu-gegner]")
    sl.klick("[data-act=kb-speichern]")
    sl.warte_bis("() => App.state.encounters.length === 1 && App.state.bestiary.length === 2")
    sl.klick("[data-act=encounter-start]")
    sl.warte_bis("() => App.state.combatants.length === 7 && !!App.state.activeId")
    sl.page.wait_for_timeout(2500)                      # Austeil-Zeremonie
    st = sl.state()
    assert all(c.get("card") for c in st["combatants"])
    # Gegner rücken heran (der Baukasten stellt sie außer Reichweite).
    tisch.gm({"type": "set_zone_many", "zone": 1,
              "ids": [c["id"] for c in st["combatants"] if c.get("kind") == "npc"]})
    handys = {h.js("App.myPlayerId"): h for h in hs}
    for _ in range(3):
        runde = sl.state()["round"]
        for _ in range(12):
            st = sl.state()
            if st["round"] != runde or not st.get("activeId"):
                break
            _zug(sl, handys, rnd)
            sl.page.wait_for_timeout(700)
        for h in hs:
            h.kein_waagrechtes_scrollen(f"Runde {runde}")
        if _sichtbar(sl, "[data-act=new-round]"):
            _tipp(sl, "[data-act=new-round]")
            sl.page.wait_for_timeout(2500)
    assert sl.state()["round"] >= 3
    _tipp(sl, "[data-act=kampf-beenden]")
    sl.dialog_knopf("Kampf beenden")
    sl.warte_bis("() => !App.state.combatants.some(c => c.kind === 'npc')")
    for h in hs:
        h.warte_bis("() => document.getElementById('app').innerText.includes('Gerade kein Kampf')")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
