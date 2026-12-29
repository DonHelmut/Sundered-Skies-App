"""🃏 Joker-Lohn (13.12.2026): Spieler-Joker -> jedes Handy bekommt
+1 Benny mit Münz-Moment (statt des normalen Benny-Flugs), Schalter in 🎛."""
import os
from pathlib import Path


def test_joker_lohn_muenze_und_schalter(tisch):
    sl = tisch.sl()
    hs = [tisch.handy("Tessa", "iphone"), tisch.handy("Korgo", "klein")]
    g = tisch.gm
    g({"type": "set_benny_start", "value": 2})
    g({"type": "benny_refresh"})
    g({"type": "add_npc", "name": "Pirat", "count": 1})
    g({"type": "new_round", "runde": 0})
    ids = [h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id") for h in hs]
    pirat = ids[0]   # Regel: nur ein Spieler-Joker zahlt den Spielern
    for _ in range(80):
        if sl.js("(i) => (App.state.combatants.find(c => c.id === i).card || {}).suit", pirat) == "joker":
            break
        g({"type": "redraw", "id": pirat})
    assert sl.js("(i) => App.state.combatants.find(c => c.id === i).card.suit", pirat) == "joker"
    g({"type": "reveal", "id": pirat})
    sl.warte_bis("() => (App.state.jokerLohn || {}).nr >= 1")
    nr = sl.js("App.state.jokerLohn.nr")
    for h, i in zip(hs, ids):
        h.warte_bis("() => !!document.querySelector('.jl-hg')", frist=8000)
        assert not h.js("!!document.querySelector('.benny-flug')")
    bennies = [sl.js("(i) => App.state.combatants.find(c => c.id === i).bennies", i) for i in ids]
    assert all(b >= 3 for b in bennies), bennies
    if os.environ.get("SWI_GEBAUT"):
        aus = Path(os.environ["SWI_GEBAUT"])
        aus.mkdir(parents=True, exist_ok=True)
        hs[0].page.wait_for_timeout(500)
        hs[0].screenshot(path=str(aus / "1_handy_muenze.png"))
        hs[0].page.wait_for_timeout(1100)
        hs[0].screenshot(path=str(aus / "2_handy_flug.png"))
        hs[0].page.wait_for_timeout(700)
        hs[0].screenshot(path=str(aus / "3_handy_angekommen.png"))
    hs[0].warte_bis("() => !document.querySelector('.jl-hg')", frist=8000)

    # 🎛: Zeile Joker-Lohn, aus -> kein Lohn mehr.
    sl.js("() => { App.modusFenster = true; render(); }")
    zeile = sl.locator(".modus-zeile[data-k=jokerlohn]")
    assert zeile.count() == 1
    if os.environ.get("SWI_GEBAUT"):
        sl.screenshot(path=str(Path(os.environ["SWI_GEBAUT"]) / "4_sl_schalter.png"))
    zeile.click()
    sl.warte_bis("() => App.state.funktionen.jokerlohn === false")
    sl.js("() => { App.modusFenster = false; render(); }")
