"""Nach einem Server-Neustart mitten im Kampf wartet „Fortsetzen?". Der
vorläufige Stand hat keine Karten und sah am Handy wie Ruhe aus - die Chronik
(„Was bisher geschah") ging von selbst auf und lag nach dem Fortsetzen über
den Knöpfen (CI 14.12.2026, test_wegstecken_neustart_offline)."""
from hilfe import voller_tisch


def test_chronik_nicht_beim_neustart(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            k.first.click(); h.page.wait_for_timeout(200)
    server.neustart()
    h.warte_bis("() => App.state && App.state.hasSavedSession", frist=20000)
    h.page.wait_for_timeout(1500)
    assert not h.locator(".protokoll-fenster").count(), "Chronik ging vor dem Fortsetzen auf"
