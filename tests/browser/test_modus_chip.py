from hilfe import voller_tisch


def test_modus_chip_wirkt_wie_auswahl(tisch, server):
    """Modus-Knopf in der SL-Kopfleiste: Pille mit Pfeil (::after) statt flacher Aktion."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    p = sl.page
    p.wait_for_timeout(2000)
    r = p.evaluate("""()=>{const b=document.querySelector('.modus-kopf');const c=getComputedStyle(b);
        const a=getComputedStyle(b,'::after');return [c.borderRadius, a.content, b.getBoundingClientRect().height]}""")
    assert float(r[0].replace("px", "")) >= 20
    assert r[1] != "none"
    assert r[2] >= 30
