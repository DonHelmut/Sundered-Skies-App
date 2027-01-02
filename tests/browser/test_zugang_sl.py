"""SL-Panel „Von überall": nur mit eingestellter Domain sichtbar (02.01.2027)."""
import json
import urllib.request


def _post(tisch, pfad, daten=None):
    """Der Testserver ist ein eigener Prozess und 127.0.0.1 = Laptop = SL."""
    req = urllib.request.Request(tisch.url + pfad, method="POST",
                                 data=json.dumps(daten or {}).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=5).read())


def _link(tisch):
    return tisch.server.json("api/zugang")["link"]


def _panel_auf(sl):
    sl.js("() => { const d = document.querySelector('details[data-sec=connect]'); if (d) d.open = true; }")


def test_ohne_domain_nichts_neues_und_dann_einstellen(tisch):
    sl = tisch.sl()
    _panel_auf(sl)
    assert sl.page.locator(".bt-zugang").count() == 0
    sl.klick("[data-act=bt-mehr]")
    sl.klick("[data-act=zugang-adresse]")
    sl.page.locator(".app-dialog-eingabe").fill("https://Pnp.Beispiel.de/x")
    sl.dialog_knopf("Speichern")
    sl.warte_bis("() => document.querySelector('.bt-zugang')")
    assert "pnp.beispiel.de" in sl.page.locator(".bt-zugang").inner_text()
    # Der Link selbst steht nie auf dem Bildschirm.
    token = _link(tisch).split("?e=")[1]
    assert token not in sl.page.content()
    # Feld leeren = Domain wieder aus, Zeile weg.
    sl.klick("[data-act=bt-mehr]")
    sl.klick("[data-act=zugang-adresse]")
    sl.page.locator(".app-dialog-eingabe").fill("")
    sl.dialog_knopf("Speichern")
    sl.warte_bis("() => !document.querySelector('.bt-zugang')")
    assert tisch.alle_fehler() == []


def test_neuer_link_fragt_und_tauscht(tisch):
    _post(tisch, "api/zugang/adresse", {"adresse": "pnp.beispiel.de"})
    alt = _link(tisch)
    sl = tisch.sl()
    _panel_auf(sl)
    sl.warte_bis("() => document.querySelector('.bt-zugang')")
    sl.klick("[data-act=zugang-neu]")
    sl.dialog_knopf("Abbrechen")
    sl.page.wait_for_timeout(300)
    assert _link(tisch) == alt
    sl.klick("[data-act=zugang-neu]")
    sl.dialog_knopf("Neuer Link")
    sl.page.wait_for_timeout(600)
    assert _link(tisch) != alt
    assert tisch.alle_fehler() == []


def test_handy_sieht_nichts_davon(tisch):
    _post(tisch, "api/zugang/adresse", {"adresse": "pnp.beispiel.de"})
    tisch.sl()
    h = tisch.handy("Mira")
    h.page.wait_for_timeout(500)
    assert h.page.locator(".bt-zugang").count() == 0
    assert "zugang-adresse" not in h.page.content()
