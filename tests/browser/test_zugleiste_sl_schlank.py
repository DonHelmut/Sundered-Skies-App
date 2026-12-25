"""SL-Zugleiste (24.12.2026): nur beim ersten Austeilen des Kampfes schlank
(41 px), danach bis Kampfende voll (132 px) - auch beim Austeilen neuer
Runden, sonst spränge alles darunter (Kalle: nichts darf geschoben werden)."""
from hilfe import voller_tisch

HOEHE = "() => document.querySelector('#zugleiste').getBoundingClientRect().height"


def test_leiste_schlank_nur_in_runde_eins(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    sl.warte_bis("() => !document.querySelector('.zl-fenster.zl-warten')")
    sl.page.wait_for_timeout(800)
    assert sl.js(HOEHE) > 120
    # Runde 1 beim Austeilen: schlank (Zustand erzwingen wie in der Pause).
    sl.js("() => { const z = document.querySelector('#zugleiste'); z.classList.add('zl-schlank'); }")
    sl.page.wait_for_timeout(900)
    assert sl.js(HOEHE) < 50
    sl.js("() => document.querySelector('#zugleiste').classList.remove('zl-schlank')")
    sl.page.wait_for_timeout(900)
    assert sl.js(HOEHE) > 120
    # Neue Runde: Leiste bleibt auch während der Austeil-Pause voll hoch.
    tisch.gm({"type": "new_round", "runde": sl.state()["round"]})
    for _ in range(12):
        sl.page.wait_for_timeout(150)
        assert sl.js(HOEHE) > 120
        assert sl.js("() => document.querySelector('#zugleiste').classList.contains('zl-schlank')") is False
