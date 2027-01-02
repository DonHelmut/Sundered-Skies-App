from hilfe import voller_tisch


def test_anfragen_knopf_ist_schlanke_pille(tisch, server):
    """Der Anfragen-Knopf am Handy war ein 57 px breiter Kasten – jetzt Pille, Trefferfläche ≥ 40 px."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0].page
    h.wait_for_selector(".req-pille")
    b = h.evaluate("()=>{const r=document.querySelector('.req-pille').getBoundingClientRect();return [r.width,r.height]}")
    assert 40 <= b[1] <= 48
    assert b[0] < 220
    assert "Anfragen" in h.inner_text(".req-pille")


def test_anfragen_pille_hat_dunklen_grund(tisch, server):
    """button.ghost { background: transparent } überstimmte die Pille: cremefarbene Schrift auf Pergament (2,2:1, kaum lesbar)."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0].page
    h.wait_for_selector(".req-pille")
    bild = h.evaluate("()=>getComputedStyle(document.querySelector('.req-pille')).backgroundImage")
    assert "gradient" in bild


def test_anfrage_hinweis_ueberdeckt_pille_nicht(tisch, server):
    """Der „Wunde +“-Hinweis saß absolut auf der Pillen-Ecke (Überlappung ~10 px)."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    h = hs[0].page
    h.wait_for_selector(".req-offen")
    ok = h.evaluate("""()=>{const a=document.querySelector('.req-pille').getBoundingClientRect(),
      b=document.querySelector('.req-offen').getBoundingClientRect();
      return b.left >= a.right - 0.5 || b.right <= a.left + 0.5}""")
    assert ok
