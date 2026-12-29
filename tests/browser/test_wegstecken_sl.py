"""Wegstecken für Gegner-Wild-Cards an der SL-Leiste (Kalle, 29.12.2026)."""
import os
from pathlib import Path


def test_boss_steckt_an_der_leiste_weg(tisch):
    sl = tisch.sl(1366, 768)
    h = tisch.handy("Tessa", "iphone")
    g = tisch.gm
    g({"type": "add_npc", "name": "Kapitän Rotbart", "count": 1, "isWildCard": True})
    g({"type": "sl_benny_adjust", "delta": 2})
    g({"type": "new_round", "runde": 0})
    ids = sl.js("Object.fromEntries(App.state.combatants.map(c => [c.kind, c.id]))")
    g({"type": "set_active", "id": ids["player"]})
    pool = sl.js("App.state.slBennies")
    hoehe = "document.querySelector('.aktionsleiste').getBoundingClientRect().top"
    vorher = sl.js(hoehe)
    g({"type": "apply_hit", "id": ids["npc"], "steigerungen": 2})
    sl.warte_bis("() => !!document.querySelector('.al-ws')")
    assert sl.js(hoehe) == vorher                       # nichts verschiebt sich
    assert sl.locator(".al-ws .tz-stufe").count() == 3  # daneben, -1, -2
    assert not h.js("App.state.combatants.some(c => c.wegstecken)")
    if os.environ.get("SWI_GEBAUT"):
        aus = Path(os.environ["SWI_GEBAUT"])
        aus.mkdir(parents=True, exist_ok=True)
        sl.page.wait_for_timeout(400)
        sl.screenshot(path=str(aus / "wegstecken_sl.png"))
    sl.klick(".al-ws [data-weg='1']")
    sl.warte_bis("() => !document.querySelector('.al-ws')")
    boss = sl.js("App.state.combatants.find(c => c.kind === 'npc')")
    assert boss["status"]["wounds"] == 1
    assert sl.js("App.state.slBennies") == pool - 1
