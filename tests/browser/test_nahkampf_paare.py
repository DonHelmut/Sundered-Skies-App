"""Nahkampf-Paare + Überzahl (Kalle 03.12.2026, Vorschlag D): im Nahkampf
stehen sich die Seiten mit ⚔ gegenüber, die stärkere Seite trägt den
Überzahl-Bonus (SWADE: +1 je weiterem Gegner, höchstens +4)."""
from hilfe import voller_tisch

BILDER = None   # zum Ansehen: Pfad setzen


def _ueber(seite):
    return seite.js("""() => [...document.querySelectorAll('.sp1 .zone-token .nk-ueber, #app .zone-token .nk-ueber')]
        .map(e => e.closest('.zone-token').querySelector('.tname').textContent + ':' + e.firstChild.textContent)""")


def test_nahkampf_seiten_und_ueberzahl(tisch):
    sl, hs = voller_tisch(tisch)
    st = sl.state(); cid = {c["name"]: c["id"] for c in st["combatants"]}
    # Nur eine Seite im Nahkampf: keine Gegenüberstellung.
    tisch.gm({"type": "set_zone", "id": cid["Pirat 1"], "zone": 0})
    # SL-Laptop = Zonen-Karte (2.0.78): Nahkampf-Zellen Gegner oben / Helden unten.
    sl.warte_bis("() => !!document.querySelector('.zkt-zelle.npc.mitte .zone-token')")
    assert sl.js("() => !document.querySelector('.zkt-zelle.player.mitte .zone-token')")
    for n in ("Korgo", "Pirat 2"):
        tisch.gm({"type": "set_zone", "id": cid[n], "zone": 0})
    sl.warte_bis("() => document.querySelectorAll('.zkt-zelle.npc.mitte .zone-token').length === 2")
    assert sl.js("() => document.querySelectorAll('.zkt-zelle.player.mitte .zone-token').length") == 1
    assert sorted(_ueber(sl)) == ["Pirat 1:+1", "Pirat 2:+1"]
    # Plakette schiebt nichts: Token gleich breit wie ohne.
    assert sl.js("() => getComputedStyle(document.querySelector('.nk-ueber')).position") == "absolute"
    if BILDER:
        sl.page.locator(".zkt").screenshot(path=f"{BILDER}/nahkampf_sl.png")
    # Gleichstand: kein Bonus. K.O. zählt nicht.
    tisch.gm({"type": "set_zone", "id": cid["Tessa"], "zone": 0})
    sl.warte_bis("() => !document.querySelector('.sp1 .nk-ueber')")
    tisch.gm({"type": "set_status", "id": cid["Pirat 2"], "out": True})
    sl.warte_bis("() => document.querySelectorAll('.sp1 .nk-ueber').length === 2")
    assert sorted(_ueber(sl)) == ["Korgo:+1", "Tessa:+1"]
    # Handy sieht dasselbe, ohne waagrecht zu scrollen.
    h = hs[0]
    h.warte_bis("() => document.querySelectorAll('.band-melee .nk-ueber').length === 2")
    h.kein_waagrechtes_scrollen("Nahkampf")
    for _ in range(3):
        if h.page.locator("[data-act=dismiss-msg]").count():
            h.klick("[data-act=dismiss-msg]"); h.page.wait_for_timeout(300)
    if BILDER:
        h.page.locator(".band-melee").first.screenshot(path=f"{BILDER}/nahkampf_handy.png")
    assert not tisch.alle_fehler()
