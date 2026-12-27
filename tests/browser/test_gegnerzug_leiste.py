"""Gegnerzug-Leiste unten: kein Erklärsatz „Treffer in der Zeile“ mehr, „Daneben“ bleibt."""
from hilfe import voller_tisch


def test_leiste_ohne_erklaertext(tisch, server):
    sl, _hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein")))
    p = sl.page
    p.wait_for_timeout(2500)
    for _ in range(10):
        if p.query_selector('[data-act="gegnerzug-zu"]'):
            break
        p.evaluate("()=>{const b=[...document.querySelectorAll('button')].filter(x=>x.textContent.trim().startsWith('Weiter')&&x.offsetParent).pop();b&&b.click()}")
        p.wait_for_timeout(1200)
    assert p.is_visible('[data-act="gegnerzug-zu"]')
    assert "Treffer in der Zeile" not in p.inner_text(".aktionsleiste")
