"""Extra-Prüfung 09.12.2026: Lief die Laptop-Uhr mal vor (danach von Windows
korrigiert), stand „zuletzt gesehen" am Handy in der Zukunft - jede neue
SL-Nachricht galt als schon gesehen und kam nie."""


def test_nachricht_kommt_trotz_merker_aus_der_zukunft(tisch):
    sl = tisch.sl()
    h = tisch.handy("Korgo")
    zukunft = h.js("() => App.state.serverNow + 3600 * 1000")
    h.js("(t) => localStorage.setItem('lastSeenMsgTs', t)", zukunft)
    h.page.reload()
    h.warte_bis("() => App.state && App.joined && App.myPlayerId", frist=15000)
    tisch.gm({"type": "message", "target": "all", "text": "Das Deck bebt."})
    h.warte_bis("() => !!document.querySelector('.msg-overlay')", frist=8000)
    assert h.js("() => App.lastSeenMsgTs") < zukunft
    assert not tisch.alle_fehler()
