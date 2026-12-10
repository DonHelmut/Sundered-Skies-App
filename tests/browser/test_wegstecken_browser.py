"""Wunden wegstecken am Handy (Werktags-Vorschlag A, Kalle 09.12.2026)."""
from test_design import _aufdecken, _kampf_am_handy, _warte_bis_ruhig

BILDER = None   # zum Ansehen: Pfad setzen, dann legt der Test Bildschirmfotos ab


def _foto(seite, name):
    if BILDER:
        seite.wait_for_timeout(500)
        seite.screenshot(path=f"{BILDER}/{name}.png")


def _getroffen(tisch, h, steigerungen):
    tisch.gm({"type": "new_round", "runde": 0})
    h.locator("#bigcard").wait_for()
    _warte_bis_ruhig(h)
    _aufdecken(h)
    _warte_bis_ruhig(h)
    mein = h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")
    tisch.gm({"type": "apply_hit", "id": mein, "steigerungen": steigerungen})
    return mein


def test_wegstecken_alles_weg(tisch):
    sl, h = _kampf_am_handy(tisch)
    mein = _getroffen(tisch, h, 2)
    ja = h.locator("[data-act=wegstecken-ja]")
    ja.wait_for()
    assert "2 Wunden" in h.js("() => document.querySelector('.daumen-leiste .dl-frage').textContent")
    _foto(h, "1_frage")
    h.wait_for_timeout(750)          # Daumen-Leiste schluckt Tipps kurz nach Wechsel
    ja.click()
    knoepfe = h.locator(".daumen-leiste [data-act=wegstecken]")
    knoepfe.first.wait_for()
    assert knoepfe.count() == 3      # Daneben, Erfolg, Steigerung
    _foto(h, "2_wurf")
    h.wait_for_timeout(750)
    h.locator(".daumen-leiste [data-act=wegstecken][data-weg='2']").click()
    h.warte_bis("() => !!document.querySelector('.weg-moment')")
    _foto(h, "3_weg")
    st = sl.state()
    c = next(x for x in st["combatants"] if x["id"] == mein)
    assert c["status"]["wounds"] == 0 and not c["status"]["shaken"]
    assert c["bennies"] == 2 and "wegstecken" not in c
    h.warte_bis("() => !document.querySelector('[data-act=wegstecken-ja]')")
    sl.warte_bis("() => /steckt 2 Wunden weg/.test(document.body.innerText)")
    assert not tisch.alle_fehler()


def test_wegstecken_nein_behaelt_benny(tisch):
    sl, h = _kampf_am_handy(tisch)
    mein = _getroffen(tisch, h, 1)
    nein = h.locator(".daumen-leiste [data-act=wegstecken][data-nein]")
    nein.wait_for()
    h.wait_for_timeout(750)
    nein.click()
    h.warte_bis("() => !document.querySelector('[data-act=wegstecken-ja]')")
    c = next(x for x in sl.state()["combatants"] if x["id"] == mein)
    assert c["status"]["wounds"] == 1 and c["bennies"] == 3


def test_drei_wunden_drei_weg(tisch):
    """Kalle 09.12.: auch 3 Wunden lassen sich wegwürfeln (Erfolg + 2 Steigerungen)."""
    sl, h = _kampf_am_handy(tisch)
    mein = _getroffen(tisch, h, 3)
    ja = h.locator("[data-act=wegstecken-ja]")
    ja.wait_for()
    h.wait_for_timeout(750)
    ja.click()
    knoepfe = h.locator(".daumen-leiste [data-act=wegstecken]")
    knoepfe.first.wait_for()
    assert knoepfe.count() == 4
    assert "Nicht geschafft" in knoepfe.first.inner_text()
    h.kein_waagrechtes_scrollen("Wegstecken 4 Knöpfe")
    _foto(h, "4_drei_wunden")
    h.wait_for_timeout(750)
    h.locator(".daumen-leiste [data-act=wegstecken][data-weg='3']").click()
    sl.warte_bis(f"() => (App.state.combatants.find(c => c.id === '{mein}').status.wounds === 0)")


def test_wegstecken_frage_weg_nach_heilen(tisch):
    """Nachttest 10.12.2026: heilte der SL alle (oder endete der Kampf),
    stand „wegstecken?" weiter am Handy - ein später Tipp kostete einen
    Benny und gab die geheilten Wunden zurück."""
    sl, h = _kampf_am_handy(tisch)
    mein = _getroffen(tisch, h, 2)
    h.locator("[data-act=wegstecken-ja]").wait_for()
    tisch.gm({"type": "heal_players"})
    h.warte_bis("() => !document.querySelector('[data-act=wegstecken-ja]')")
    c = next(x for x in sl.state()["combatants"] if x["id"] == mein)
    assert c["status"]["wounds"] == 0 and c["bennies"] == 3 and "wegstecken" not in c
    assert not tisch.alle_fehler()
