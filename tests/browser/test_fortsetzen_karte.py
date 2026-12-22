"""Nach Neustart: Fortsetzen-Karte zeigt Inhalt, Verwerfen fragt nach (2.0.83)."""
from hilfe import voller_tisch


def test_karte_mit_inhalt_und_rueckfrage(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    tisch.gm({"type": "new_round", "runde": sl.state()["round"]})
    sl.page.wait_for_timeout(1500)
    server.neustart()
    sl.warte_bis("() => App.state && App.state.hasSavedSession", frist=30000)
    p = sl.page
    p.wait_for_selector(".fk-karte", timeout=20000)
    text = p.locator(".fk-karte").inner_text()
    assert "Runde " in text and "Tessa" in text and "gesichert" in text
    p.locator("[data-act=discard-session]").click()
    p.wait_for_selector(".app-dialog")
    p.locator(".app-dialog button[data-zurueck]").first.click()      # Abbrechen
    p.wait_for_timeout(500)
    assert p.locator(".fk-karte").count() == 1, "Abbrechen darf nicht verwerfen"
    p.locator("[data-act=discard-session]").click()
    p.wait_for_selector(".app-dialog")
    p.locator(".app-dialog button:not([data-zurueck])").first.click()  # Verwerfen
    sl.warte_bis("() => App.state && !App.state.hasSavedSession", frist=10000)
