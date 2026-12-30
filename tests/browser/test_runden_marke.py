from hilfe import voller_tisch


def test_naechste_runde_marke_lesbar(tisch, server):
    """Trenner zur nächsten Runde war eine 11-px-Ziffer; jetzt Siegel mit römischer Zahl."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    p = sl.page
    p.wait_for_timeout(3000)
    r = p.evaluate("""()=>{const b=document.querySelector('.zl-trenner b');
        const r=b.getBoundingClientRect(); return [b.textContent.trim(), r.width, r.height]}""")
    assert r[0] == "II"
    assert r[1] >= 30 and r[2] >= 30
