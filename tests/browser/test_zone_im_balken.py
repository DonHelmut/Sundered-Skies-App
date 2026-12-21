"""Eigene Zone steht im „Du bist dran!"-Balken am Handy (21.12.2026)."""


def test_zone_chip_im_balken(tisch):
    sl = tisch.sl(1366, 768)
    h = tisch.handy("Tessa")
    tisch.gm({"type": "add_npc", "name": "Pirat"})
    tisch.gm({"type": "new_round", "runde": 0})
    tessa = next(c for c in sl.state()["combatants"] if c["kind"] == "player")
    tisch.gm({"type": "set_active", "id": tessa["id"]})
    tisch.gm({"type": "release"})
    h.warte_bis("() => !!document.querySelector('.zugleiste .dran-zone, .dran-leiste .dran-zone')", frist=8000)
    box = h.js("""() => { const c = document.querySelector('.dran-zone'); const r = c.getBoundingClientRect();
      return [c.textContent.trim(), r.right <= innerWidth, r.left >= 0]; }""")
    assert "Nahbereich" in box[0] and box[1] and box[2]
