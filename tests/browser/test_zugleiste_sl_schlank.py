"""SL-Zugleiste (24.12.2026): während des Austeilens schlank (41 px), mit der
Reihe wieder voll (132 px) - sonst stand ein leerer Balken über dem Kampf."""
from hilfe import voller_tisch

HOEHE = "() => document.querySelector('#zugleiste').getBoundingClientRect().height"


def test_leiste_schlank_beim_austeilen_dann_voll(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    sl.warte_bis("() => !document.querySelector('.zl-fenster.zl-warten')")
    sl.page.wait_for_timeout(800)
    # Zustand „warten" erzwingen (wie während der Austeil-Pause).
    voll = sl.js(HOEHE)
    sl.js("() => { document.querySelector('.zl-fenster').classList.add('zl-warten'); }")
    sl.page.wait_for_timeout(900)
    assert sl.js(HOEHE) < 50
    sl.js("() => { document.querySelector('.zl-fenster').classList.remove('zl-warten'); }")
    sl.page.wait_for_timeout(900)
    assert abs(sl.js(HOEHE) - voll) < 2 and voll > 120
