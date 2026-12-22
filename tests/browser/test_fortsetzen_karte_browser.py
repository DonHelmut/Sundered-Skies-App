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


def test_starten_knopf_einzeilig(tisch):
    """„▶ Starten" brach im 1400er-Fenster um und ragte aus dem Knopf."""
    sl, _ = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    tisch.gm({"type": "end_combat"})
    p = sl.page
    p.wait_for_selector("[data-act=schnellkampf-start]")
    for breite in (1400, 1366, 1100):
        p.set_viewport_size({"width": breite, "height": 900})
        p.wait_for_timeout(300)
        m = p.evaluate("""() => { const b = document.querySelector('[data-act=schnellkampf-start]');
          const z = b.closest('.kampf-knoepfe');
          return { hoch: b.scrollHeight - b.clientHeight, zeile: z.scrollWidth - z.clientWidth, h: b.offsetHeight }; }""")
        assert m["hoch"] <= 1 and m["zeile"] <= 1, (breite, m)
