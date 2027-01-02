"""Wunden-Plätze in der SL-Reihenfolge sind Tropfen (Eckenform), keine Kreise."""
from hilfe import voller_tisch


def test_wunden_punkte_sind_tropfen(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    sl.page.wait_for_timeout(1500)
    r = sl.page.evaluate("""() => {
      const e = [...document.querySelectorAll('.z-punkt')].find(x => x.offsetWidth);
      if (!e) return null;
      const s = getComputedStyle(e);
      return {tl: s.borderTopLeftRadius, tr: s.borderTopRightRadius, t: s.transform};
    }""")
    assert r, "kein sichtbarer Wunden-Platz"
    assert r["tl"] == "0px" and r["tr"] != "0px"
    assert r["t"] != "none"
