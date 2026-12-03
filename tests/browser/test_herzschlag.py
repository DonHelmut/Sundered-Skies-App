"""Heartbeat (Durchleuchtung 03.12.2026): Kalles Log vom 29.11. zeigte den
SL-Tab den ganzen Abend im Minutentakt GETRENNT/VERBUNDEN. Chrome lässt Timer
in Hintergrund-Tabs nur einmal pro Minute laufen; der Heartbeat sah dann „60 s
nichts gehört" und kappte eine gesunde Leitung."""


def test_lange_stille_ohne_offenen_ping_kappt_nicht(tisch):
    sl = tisch.sl()
    sl.warte_bis("() => App.ws && App.ws.readyState === 1")
    # So sieht ein gedrosselter Tick aus: letzte Nachricht vor 60 s, kein Ping offen.
    sl.js("() => { window._alteLeitung = App.ws; App.lastRecv = Date.now() - 60000; pingOffenSeit = 0; herzschlag(); }")
    sl.warte_bis("() => Date.now() - App.lastRecv < 5000")   # Pong kam
    sl.js("() => herzschlag()")
    assert sl.js("() => App.ws === window._alteLeitung && App.ws.readyState === 1")


def test_unbeantworteter_ping_kappt_weiter(tisch):
    sl = tisch.sl()
    sl.warte_bis("() => App.ws && App.ws.readyState === 1")
    # Tote Leitung: Ping geht ins Leere, seit >3 s keine Antwort, >9 s Stille.
    sl.js("""() => { window._alteLeitung = App.ws; App.ws.send = () => {};
      App.lastRecv = Date.now() - 20000; pingOffenSeit = Date.now() - 4000; herzschlag(); }""")
    sl.warte_bis("() => App.ws !== window._alteLeitung")
    sl.warte_bis("() => App.ws && App.ws.readyState === 1")   # baut neu auf
