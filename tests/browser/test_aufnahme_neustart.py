"""Nachtlauf 3, 10.12.2026: Der Server startet mitten in der Aufnahme neu
(Absturz, Laptop kurz zu). Der Browser nimmt weiter auf - die Stücke landen
nach dem Neustart in einer neuen Aufnahme (409 -> neu anfangen), der Ton bis
dahin bleibt in der alten Datei. Die Handys verbinden sich wieder, keine
JS-Fehler. War bisher ungeprüft („Aufnahme-Panel bei Verbindungsabbruch")."""
import time

from test_aufnahme_pause import FAKE_MIKRO, _aufnahme_panel_auf

STATUS = "async () => (await fetch('/api/aufnahme')).json()"


def test_aufnahme_ueberlebt_server_neustart(tisch, server):
    sl = tisch.sl()
    hs = [tisch.handy("Tessa", "iphone"), tisch.handy("Korgo", "klein")]
    sl.js(FAKE_MIKRO)
    _aufnahme_panel_auf(sl)
    sl.klick("[data-act=aufn-start]")
    sl.warte_bis("() => Aufn.rec && Aufn.rec.state === 'recording'")
    sl.warte_bis("() => Aufn.bytes > 0", frist=10000)
    alt = sl.js("Aufn.name")

    server.neustart()
    # Nächstes Stück (alle 3 s) bekommt 409 -> neue Aufnahme läuft an.
    sl.warte_bis("(alt) => Aufn.name && Aufn.name !== alt && Aufn.bytes > 0 "
                 "&& Aufn.rec && Aufn.rec.state === 'recording'", alt, frist=20000)
    st = sl.page.evaluate(STATUS)
    assert st["aktiv"] and st["aktiv"]["name"] == sl.js("Aufn.name")
    alte = next(a for a in st["liste"] if a["name"] == alt)
    assert alte["bytes"] > 0 and not alte["laeuft"]
    for h in hs:
        h.warte_bis("() => App.ws && App.ws.readyState === 1 && !!App.myPlayerId", frist=15000)
    assert not tisch.alle_fehler()
