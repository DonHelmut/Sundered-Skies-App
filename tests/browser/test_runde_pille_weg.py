"""SL-Leiste unten: keine Runden-Pille mehr (Runde steht in Zugleiste + Panel-Titel)."""
from hilfe import voller_tisch


def test_leiste_ohne_runden_pille(tisch, server):
    sl, _hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein")))
    p = sl.page
    p.wait_for_timeout(2500)
    assert p.is_visible(".aktionsleiste .al-wer")
    assert p.query_selector(".aktionsleiste .runden-zaehler") is None
