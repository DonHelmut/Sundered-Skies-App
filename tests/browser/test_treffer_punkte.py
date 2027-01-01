"""Gegnerzug: Treffer-Knöpfe +1/+2/+3 zeigen die Wunden als Punkte."""
from hilfe import voller_tisch


def test_punkte_unter_stufen(tisch, server):
    sl, _hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein")))
    p = sl.page
    p.wait_for_timeout(2500)
    for _ in range(10):
        if p.query_selector(".gz-inline .tz-stufe"):
            break
        p.evaluate("()=>{const b=[...document.querySelectorAll('button')].filter(x=>x.textContent.trim().startsWith('Weiter')&&x.offsetParent).pop();b&&b.click()}")
        p.wait_for_timeout(1200)
    punkte = p.evaluate("()=>[...document.querySelectorAll('.gz-inline')][0] && [...document.querySelectorAll('.gz-inline')][0].querySelectorAll('.tz-stufe:not(.erfolg) .tz-punkte').length")
    assert punkte == 3
    assert p.inner_text('.gz-inline .tz-stufe[data-n="2"] .tz-punkte') == "●●"
