from hilfe import voller_tisch


def test_verstanden_siegel_neben_briefen(tisch, server):
    """Im eigenen Zug (Leiste) ist „Verstanden“ ein rundes ✓-Siegel neben den Briefen,
    nicht mehr ein breiter Knopf darunter; Knopf bleibt klickbar (≥44 px)."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0]
    h.js("() => { const o = briefAnkunftHtml; briefAnkunftHtml = (u) => o(u, true); }")
    tisch.gm({"type": "message", "target": "all", "text": "Zweite Meldung"})
    h.warte_bis("() => document.querySelector('.msg-overlay.leiste .br-gelesen')")
    h.page.wait_for_timeout(1500)
    r = h.js("""() => { const b = document.querySelector('.msg-overlay.leiste .br-gelesen').getBoundingClientRect();
        const l = document.querySelector('.msg-overlay.leiste .br-brief').getBoundingClientRect();
        return [b.width, b.height, b.left + b.width / 2 > l.right]; }""")
    assert 44 <= r[0] <= 50 and 44 <= r[1] <= 50
    assert r[2]
    h.js("() => document.querySelector('.msg-overlay.leiste .br-gelesen').click()")
