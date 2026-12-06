"""💰 Geld (18.11.2026): Börse am Handy, Gruppenkasse, SL gibt Beute.
Alles über die echten Knöpfe - Zahlenblock, Stepper."""


def _geld(h):
    return h.js("App.state.meinGeld.stand")


def test_boerse_kasse_und_beute(tisch):
    sl = tisch.sl()
    h = tisch.handy("Tessa")
    h.reiter("geld")
    # Lose gibt es nicht mehr (Kalle 04.12.2026) - weder am Handy noch beim SL.
    assert h.page.locator("[data-art=los]").count() == 0
    assert "Los" not in h.page.locator(".g-truhe").inner_text()
    # Spieler kann sich kein Geld geben (Kalle 20.11.2026): kein „Einstecken",
    # nur der Hinweis, woher Geld kommt.
    h.klick("[data-act=geld-auf][data-art=muenzen]")
    assert h.page.locator("[data-was=einstecken]").count() == 0
    assert "Neues Geld gibt dir der Spielleiter" in h.text()
    h.klick(".g-x")
    # SL gibt Tessa Münzen (über die echten Knöpfe).
    sl.klick("[data-act=geld-sl-beute]")
    sl.klick("[data-act=geld-sl-art][data-art=muenzen]")
    for t in "340":
        sl.klick(f"[data-act=geld-taste][data-t='{t}']")
    sl.klick("[data-act=geld-buchen][data-was=geben]")
    h.warte_bis("() => App.state.meinGeld.stand.funken === 340")
    # Handy bezahlt einen Teil der Münzen.
    h.klick("[data-act=geld-auf][data-art=muenzen]")
    for t in "54":
        h.klick(f"[data-act=geld-taste][data-t='{t}']")
    h.fill("#geld-wofuer", "Tanken")
    h.klick("[data-act=geld-buchen][data-was=bezahlen]")
    h.warte_bis("() => App.state.meinGeld.stand.funken === 286")
    assert h.js("App.state.meinGeld.verlauf.at(-1).wofuer") == "Tanken"
    # Mehr als da ist: „Bezahlen" bleibt aus.
    h.klick("[data-act=geld-auf][data-art=muenzen]")
    for t in "999":
        h.klick(f"[data-act=geld-taste][data-t='{t}']")
    assert h.page.locator("[data-act=geld-buchen][data-was=bezahlen]").is_disabled()
    h.klick(".g-x")
    # SL verteilt Beute an jeden + Kasse.
    sl.klick("[data-act=geld-sl-beute]")
    assert sl.page.locator("[data-act=geld-sl-art][data-art=los]").count() == 0
    sl.klick("[data-act=geld-sl-ziel][data-ziel=gruppe]")
    sl.klick("[data-act=geld-sl-art][data-art=fater]")
    sl.klick("[data-act=geld-buchen][data-was=geben]")
    h.warte_bis("() => App.state.meinGeld.stand.fater === 1 && App.state.gruppenkasse.stand.fater === 1")
    assert h.js("App.state.meinGeld.verlauf.at(-1).von") == "Spielleiter"
    # Gruppenkasse am Handy: Fater herausnehmen.
    h.klick("[data-act=geld-konto][data-k=gruppe]")
    # Fater liegen seit 06.12.2026 einzeln in der Vitrine.
    h.klick(".g-vit-fach")
    h.klick("[data-act=geld-stein-buchen][data-was=herausnehmen]")
    h.warte_bis("() => App.state.meinGeld.stand.fater === 2 && App.state.gruppenkasse.stand.fater === 0")
    # Spieler sieht keine fremden Börsen.
    assert h.js("Object.keys(App.state.geldAlle || {}).length") == 0
    assert not tisch.alle_fehler()


def test_geld_passt_aufs_kleine_handy(tisch):
    tisch.sl()
    h = tisch.handy("Korgo", "klein")
    h.reiter("geld")
    h.kein_waagrechtes_scrollen("Geld")
    h.klick("[data-act=geld-auf][data-art=fater]")
    h.kein_waagrechtes_scrollen("Fater-Blatt")
    # Unterster Knopf im Blatt erreichbar (Blatt scrollt notfalls selbst).
    h.klick(".g-x")
    h.klick("[data-act=geld-konto][data-k=gruppe]")
    h.klick("[data-act=geld-auf][data-art=muenzen]")
    knopf = h.page.locator("button.g-leicht[data-was=kasse_bezahlen]")
    knopf.scroll_into_view_if_needed()
    assert knopf.is_visible()
    assert not tisch.alle_fehler()


def test_verlauf_eingeklappt(tisch):
    """Kalle 22.11.2026: Verlauf wird zu lang → eingeklappt nur die letzten 3,
    Schalter in der Überschrift bleibt beim Aufklappen stehen (nichts springt)."""
    sl = tisch.sl()
    h = tisch.handy("Tessa")
    for i in range(6):
        tisch.gm({"type": "geld", "was": "geben", "ziele": ["gruppe"], "art": "muenzen",
                  "anzahl": i + 1, "wofuer": f"Posten {i}"})
    h.warte_bis("() => App.state.gruppenkasse.verlauf.length === 6")
    h.reiter("geld")
    h.klick("[data-act=geld-konto][data-k=gruppe]")
    assert h.page.locator(".g-verlauf li").count() == 3
    leiste = h.page.locator("[data-act=geld-vl]")
    assert "Alle 6" in leiste.inner_text()
    y = leiste.bounding_box()["y"]
    leiste.click()
    assert h.page.locator(".g-verlauf li").count() == 6
    assert "Weniger" in leiste.inner_text()
    assert abs(leiste.bounding_box()["y"] - y) < 1
    assert "Posten 5" in h.page.locator(".g-verlauf li").first.inner_text()
    leiste.click()
    assert h.page.locator(".g-verlauf li").count() == 3
    # Meine Börse hat ihren eigenen Zustand; SL-Panel ebenso.
    sl.klick("[data-act=geld-sl-verlauf][data-ziel=gruppe]")
    assert sl.page.locator(".g-verlauf li").count() == 3
    sl.klick("[data-act=geld-vl]")
    assert sl.page.locator(".g-verlauf li").count() == 6
    assert not tisch.alle_fehler()


def test_stufen_getrennt_wechseln_auf_wunsch(tisch):
    """Kalle 28.11.2026: Funken → Splitter → Dreher → Schicksal, je 100. Jede
    Stufe für sich, nichts wird von selbst umgerechnet; wechseln geht auf
    Wunsch - als Angebot beim Bezahlen (W-A) und in der Wechselstube (W-B)."""
    sl = tisch.sl()
    h = tisch.handy("Tessa")
    h.reiter("geld")
    # SL gibt 2 Schicksal.
    sl.klick("[data-act=geld-sl-beute]")
    sl.klick("[data-act=geld-sl-art][data-art=muenzen]")
    sl.klick("[data-act=geld-stufe][data-st=schicksal]")
    sl.klick("[data-act=geld-taste][data-t='2']")
    sl.klick("[data-act=geld-buchen][data-was=geben]")
    h.warte_bis("() => App.state.meinGeld.stand.schicksal === 2")
    # Geld vom SL: der Brief rutscht oben herein (M-A).
    h.warte_bis("() => !!document.querySelector('.gm-brief')")
    assert "+2 Schicksal" in h.page.locator(".gm-brief").inner_text()
    h.klick(".gm-brief")
    assert "2 Schicksal" in " ".join(h.page.locator(".g-geld-chips").inner_text().split())
    # 5 Dreher bezahlen: keine Dreher da -> Knopf aus, Wechsel angeboten.
    h.klick("[data-act=geld-auf][data-art=muenzen]")
    h.klick("[data-act=geld-stufe][data-st=dreher]")
    h.klick("[data-act=geld-taste][data-t='5']")
    assert "0" in h.page.locator("[data-act=geld-stufe][data-st=dreher] .g-hast").inner_text()
    assert h.page.locator("[data-act=geld-buchen][data-was=bezahlen]").is_disabled()
    angebot = h.page.locator(".g-angebot")
    assert "1 Schicksal" in angebot.inner_text() and "100 Dreher" in angebot.inner_text()
    angebot.locator("[data-act=geld-wechseln]").click()
    h.warte_bis("() => App.state.meinGeld.stand.schicksal === 1 && App.state.meinGeld.stand.dreher === 100")
    # Blatt bleibt offen, Angebot weg, jetzt bezahlen.
    h.warte_bis("() => !document.querySelector('.g-angebot')")
    assert h.page.locator("[data-act=geld-buchen][data-was=bezahlen]").inner_text().strip() == "− 5 Dreher bezahlen"
    h.klick("[data-act=geld-buchen][data-was=bezahlen]")
    h.warte_bis("() => App.state.meinGeld.stand.dreher === 95")
    # Ausgeben: leise Leiste unten (X-1), kein großer Moment.
    h.warte_bis("() => !!document.querySelector('.gm-leiste')")
    assert "5 Dreher" in h.page.locator(".gm-leiste").inner_text()
    assert h.page.locator(".gm-brief, .gm-schatz-hg").count() == 0
    h.page.wait_for_timeout(1500)     # Zahlen rollen
    chips = " ".join(h.page.locator(".g-geld-chips").inner_text().split())
    assert "1 Schicksal" in chips and "95 Dreher" in chips and "Funken" not in chips
    # Wechselstube (W-B): 1 Dreher -> 100 Splitter, dann Richtung umdrehen.
    h.klick("[data-act=geld-wechsel-auf]")
    h.klick("[data-act=geld-w-von][data-st=dreher]")
    h.klick("[data-act=geld-w-nach][data-st=splitter]")
    knopf = h.page.locator(".g-k[data-act=geld-wechseln]")
    assert "1 Dreher → 100 Splitter" in knopf.inner_text()
    knopf.click()
    h.warte_bis("() => App.state.meinGeld.stand.dreher === 94 && App.state.meinGeld.stand.splitter === 100")
    h.klick("[data-act=geld-w-tausch]")
    assert "100 Splitter → 1 Dreher" in h.page.locator(".g-k[data-act=geld-wechseln]").inner_text()
    h.klick(".g-x")
    assert h.js("App.state.meinGeld.verlauf.at(-1).art") == "wechsel"
    # SL gibt einen Fater -> Schatz-Moment (M-B).
    sl.klick("[data-act=geld-sl-beute]")
    sl.klick("[data-act=geld-sl-art][data-art=fater]")
    sl.klick("[data-act=geld-buchen][data-was=geben]")
    h.warte_bis("() => App.state.meinGeld.stand.fater === 1")
    h.warte_bis("() => !!document.querySelector('.gm-schatz-hg')")
    assert "+1 Fater" in h.page.locator(".gm-schatz").inner_text()
    h.klick(".gm-schatz-hg")
    h.warte_bis("() => !document.querySelector('.gm-schatz-hg')")
    # Handy bezahlt mit dem Fater.
    h.klick(".g-vit-fach")
    h.klick("[data-act=geld-stein-buchen][data-was=bezahlen]")
    h.warte_bis("() => App.state.meinGeld.stand.fater === 0")
    assert not tisch.alle_fehler()


def test_stufen_passen_aufs_kleine_handy(tisch):
    tisch.sl()
    for st in ("schicksal", "dreher", "splitter", "funken"):
        tisch.gm({"type": "geld", "was": "geben", "ziele": ["gruppe"], "art": st, "anzahl": 123456})
    h = tisch.handy("Korgo", "klein")
    h.reiter("geld")
    h.klick("[data-act=geld-konto][data-k=gruppe]")
    h.kein_waagrechtes_scrollen("Kasse mit allen Stufen")
    h.klick("[data-act=geld-auf][data-art=muenzen]")
    h.kein_waagrechtes_scrollen("Geld-Blatt mit Stufen")
    h.klick("[data-act=geld-modus][data-m=wechseln]")
    h.kein_waagrechtes_scrollen("Wechselstube")
    assert not tisch.alle_fehler()


def test_fater_vitrine_stein_mit_herkunft(tisch):
    """Kalle 06.12.2026 (Variante A): jeder Fater ein Stein in der Vitrine mit
    Herkunft; antippen → Blatt, mit genau diesem Stein bezahlen/einlegen."""
    sl = tisch.sl()
    h = tisch.handy("Korgo", "klein")
    # SL gibt über die echten Knöpfe, „Woher?" statt „Wofür?".
    for woher in ("Wrack der Morgenröte", "Lohn von Vela"):
        sl.klick("[data-act=geld-sl-beute]")
        sl.klick("[data-act=geld-sl-art][data-art=fater]")
        assert sl.page.locator("#geld-wofuer").get_attribute("placeholder").startswith("Woher")
        sl.fill("#geld-wofuer", woher)
        sl.klick("[data-act=geld-buchen][data-was=geben]")
    h.warte_bis("() => App.state.meinGeld.stand.fater === 2")
    h.page.reload()
    h.warte_bis("() => App.state && App.state.meinGeld && App.state.meinGeld.stand.fater === 2", frist=15000)
    h.reiter("geld")
    schilder = h.page.locator(".g-vit-schild b").all_inner_texts()
    assert schilder == ["Wrack der Morgenröte", "Lohn von Vela"]
    h.kein_waagrechtes_scrollen("Vitrine")
    h.klick(".g-vit-fach >> nth=0")
    assert "Wrack der Morgenröte" in h.page.locator(".g-stein-name").inner_text()
    h.kein_waagrechtes_scrollen("Stein-Blatt")
    h.klick("[data-act=geld-stein-buchen][data-was=einlegen]")
    h.warte_bis("() => App.state.gruppenkasse.stand.fater === 1 && App.state.meinGeld.stand.fater === 1")
    assert h.js("App.state.gruppenkasse.steine[0].herkunft") == "Wrack der Morgenröte"
    assert h.js("App.state.meinGeld.steine[0].herkunft") == "Lohn von Vela"
    # In der Kasse: Weg steht im Blatt.
    h.klick("[data-act=geld-konto][data-k=gruppe]")
    h.klick(".g-vit-fach >> nth=0")
    assert "Korgo → Kasse" in h.page.locator(".g-stein-felder").inner_text()
    h.klick(".g-stein-blatt .g-x")
    assert h.page.locator(".g-stein-blatt").count() == 0
    assert not tisch.alle_fehler()
