"""Gegner außer Reichweite stehen einzeilig in der SL-Reihenfolge (25.12.2026)."""
from hilfe import voller_tisch

JS = """() => [...document.querySelectorAll('.order-raster .combatant')].map(c =>
  [c.classList.contains('fern'), c.textContent.includes('Außer Reichweite'), c.getBoundingClientRect().height])"""


def test_fern_zeilen(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    sl.page.wait_for_timeout(800)
    z = sl.page.evaluate(JS)
    fern = [h for f, a, h in z if f]
    assert fern, z
    assert all(a for f, a, h in z if f)          # nur Außer-Reichweite-Zeilen
    assert not any(f for f, a, h in z if not a)  # nie im Nahbereich o. ä.
    normal = [h for f, a, h in z if not f]
    assert max(fern) < min(normal), z            # wirklich schlanker
