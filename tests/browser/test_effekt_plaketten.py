"""⏳ Effekte als Messing-Plaketten (Kalle 14.12.2026): Handy zeigt Plaketten
oben, SL setzt Effekte im ⋯-Menü mit Runden-Leiste + Knopf (2 Tipps) oder
✎ Eigener; nichts ragt aus dem Menü."""
from hilfe import voller_tisch


def test_effekt_plaketten(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"),))
    g = tisch.gm; h = hs[0]
    ich = h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId)")
    npc = next(c for c in sl.state()["combatants"] if c["kind"] == "npc" and not c.get("ally"))
    g({"type": "effect_add", "id": ich["id"], "name": "Schutz", "runden": 4})
    g({"type": "effect_add", "id": ich["id"], "name": "Tempo", "runden": 1})
    g({"type": "effect_add", "id": ich["id"], "name": "Unsichtbarkeitszauber", "runden": 0})
    g({"type": "effect_add", "id": npc["id"], "name": "Brennt", "runden": 2})
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count(): k.first.click(); h.page.wait_for_timeout(200)
    h.reiter("kampf"); h.page.wait_for_timeout(600)
    h.kein_waagrechtes_scrollen()
    assert h.js("document.querySelectorAll('.kopf-zustand .ef-pl').length") == 3
    assert h.js("!!document.querySelector('.kopf-zustand .ef-pl.letzte')")
    # über die echten Knöpfe: Runden 3, Brennt
    sl.js("(id) => { App.kontextMenue = {id, x: 520, y: 60}; render(); }", ich["id"])
    sl.page.locator(".kontext-menue [data-act=effekt-runden][data-r='3']").click()
    sl.page.locator(".kontext-menue [data-act=effekt-schnell][data-name='Brennt']").click()
    sl.warte_bis("(id) => App.state.combatants.find(c => c.id === id).effekte.some(e => e.name === 'Brennt' && e.runden === 3)", ich["id"])
    assert sl.page.locator(".kontext-menue").count()
    sl.warte_bis("() => document.querySelectorAll('.kontext-menue .ef-zeile').length === 4", frist=5000)
    r = sl.js("() => { const m = document.querySelector('.kontext-menue').getBoundingClientRect(); return [...document.querySelectorAll('.kontext-menue *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && (b.right > m.right + 0.5 || b.left < m.left - 0.5); }).map(e => e.className) }")
    assert not r, r
    sl.page.locator(".kontext-menue [data-act=effekt-eigener]").click()
    sl.page.locator(".app-dialog-eingabe").fill("Segen")
    sl.dialog_knopf("Hinzufügen")
    sl.warte_bis("(id) => App.state.combatants.find(c => c.id === id).effekte.some(e => e.name === 'Segen' && e.runden === 3)", ich["id"])
    sl.js("() => { App.kontextMenue = null; render(); }"); sl.page.wait_for_timeout(300)
