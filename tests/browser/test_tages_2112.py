"""Tages-Vorschläge 21.12.2026: Zonen-Namen ganz lesbar, Notizen ohne doppelte Themen-Leiste."""


def test_zonen_aussen_ganze_namen_und_notizen_ohne_leiste(tisch):
    sl = tisch.sl()
    g = tisch.gm
    g({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    g({"type": "bestiary_upsert", "name": "Piratenkapitän", "isWildCard": False, "parade": 5, "robustheit": 6})
    sl.warte_bis("() => App.state.bestiary.length === 1")
    g({"type": "add_npc_from_bestiary", "id": sl.state()["bestiary"][0]["id"], "count": 2})
    sl.page.set_viewport_size({"width": 1400, "height": 900})
    sl.warte_bis("() => !!document.querySelector('.zkt-zelle.aussen .tname')")
    voll = sl.page.evaluate("() => [...document.querySelectorAll('.zkt-zelle.aussen .tname')].every(e => e.scrollWidth <= e.clientWidth + 1)")
    assert voll, "Namen in „Außer Reichweite“ sind abgeschnitten"

    ctx = tisch.browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx.add_cookies([{"name": "swi_test_rolle", "value": "spieler", "url": tisch.url}])
    t = ctx.new_page()
    t.goto(tisch.url)
    t.wait_for_function("() => App.state && App.role === 'player'")
    t.locator("[data-act=join-als]:has-text('Tessa')").first.click(timeout=20000)
    t.wait_for_function("() => !!App.myPlayerId")
    t.locator("button:has-text('Notizen')").first.click()
    t.wait_for_selector(".nd-leiste")
    assert t.locator(".notiz-reiter-leiste").count() == 0
    ctx.close()
