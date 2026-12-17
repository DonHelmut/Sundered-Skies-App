"""Rundgang Nachtlauf 2 (17.12.2026): ✉ Nachrichten mit drei Handys.
Gefunden: Schickte der SL zwei Nachrichten kurz hintereinander (Flüstern,
dann „an alle"), kam nur die neueste als Banner - „Verstanden" galt für
beide, das Flüstern sah man nie. Jetzt alle ungelesenen (max. 3) in einer Karte. Und nach vielen Kampf-Meldungen war der
✉-Verlauf leer (gemeinsamer 50er-Topf, siehe test_nachrichten_verlauf.py)."""
from hilfe import voller_tisch


def _banner(h):
    return h.js("() => { const c = document.querySelector('.msg-overlay .msg-card');"
                " return c ? c.innerText : ''; }")


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if not k.count():
            return
        k.first.click()
        h.page.wait_for_timeout(200)


def test_zwei_nachrichten_kurz_hintereinander(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    t, k, n = hs
    pid = [h.js("App.myPlayerId") for h in hs]
    for h in hs:
        _weg(h)
    g({"type": "message", "target": [pid[0], pid[1]], "text": "Der Kapitän lügt"})
    g({"type": "message", "target": "all", "text": "Sturm zieht auf"})
    for h in (t, k):
        h.warte_bis("() => !!document.querySelector('.msg-overlay')")
        # Beide in EINER Karte, das Flüstern zuerst; ein Tipp für alle.
        b = _banner(h)
        assert "Der Kapitän lügt" in b and "flüstert" in b.lower() and "Sturm zieht auf" in b
        assert b.index("Der Kapitän lügt") < b.index("Sturm zieht auf")
        h.klick("[data-act=dismiss-msg]")
        h.warte_bis("() => !document.querySelector('.msg-overlay')")
    # Naxor bekam das Flüstern nicht - nur die eine Nachricht.
    n.warte_bis("() => !!document.querySelector('.msg-overlay')")
    assert "Sturm zieht auf" in _banner(n) and "Kapitän" not in _banner(n)
    n.klick("[data-act=dismiss-msg]")
    n.warte_bis("() => !document.querySelector('.msg-overlay')")

    # Neues Handy (frischer Merker): höchstens die letzten 3, nicht alles.
    for i in range(6):
        g({"type": "message", "target": "all", "text": f"Zeile {i}"})
    neu = tisch.handy("Svarnok", "klein")
    # Die Chronik geht auf einem neuen Handy einmal von selbst auf (gewollt).
    neu.page.wait_for_timeout(500)
    if neu.locator(".protokoll-fenster [data-act=prot-zu]").count():
        neu.klick(".protokoll-fenster [data-act=prot-zu]")
        neu.warte_bis("() => !document.querySelector('.protokoll-hg')")
    neu.warte_bis("() => !!document.querySelector('.msg-overlay')")
    b = _banner(neu)
    assert "Zeile 3" in b and "Zeile 5" in b and "Zeile 2" not in b
    neu.klick("[data-act=dismiss-msg]")
    neu.warte_bis("() => !document.querySelector('.msg-overlay')")
    neu.kein_waagrechtes_scrollen("banner")

    # Langer Kampf: viele Treffer-Meldungen, der Verlauf unter ✉ bleibt.
    for h in hs:
        _weg(h)
    for i in range(40):
        g({"type": "message", "target": pid[0], "sender": "kampf", "text": f"⚔ Treffer {i}"})
    t.reiter("msgs")
    # Seit den Briefen (17.12.2026) liegen ältere unter „Ältere Briefe".
    t.klick("[data-act=briefe-aelter]")
    t.warte_bis("() => document.body.innerText.includes('Sturm zieht auf')")
    assert "Der Kapitän lügt" in t.text()
    for h in hs:
        h.kein_waagrechtes_scrollen("msgs")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
