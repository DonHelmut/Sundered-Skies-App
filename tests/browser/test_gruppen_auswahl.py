"""Gruppen auswählen ohne Strg (Kalle 29.11.2026, Variante A + B): Haken-Kreis
an der Figur, danach wählt jeder Klick; Lasso auf freier Stelle im Board;
Leiste „zu <Gruppe>" / Neue Gruppe / Bewegen; deutlicheres Ziehen.
Bilder mit SWI_GRUPPEN_BILDER=<ordner>."""
import os

from hilfe import voller_tisch

Z = os.environ.get("SWI_GRUPPEN_BILDER", "")
SEC = "details.section[data-sec=zones]"


def _bild(seite, name, ziel=None):
    if Z:
        os.makedirs(Z, exist_ok=True)
        (ziel or seite.page.locator(SEC)).screenshot(path=os.path.join(Z, name))


def _token(sl, name):
    return sl.page.locator(f"{SEC} .zone-token", has_text=name).first


def _tisch(tisch):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    pirat = next(b for b in sl.state()["bestiary"] if b["name"] == "Pirat")
    g({"type": "add_npc_from_bestiary", "id": pirat["id"], "count": 5})
    sl.warte_bis("() => App.state.combatants.filter(c => c.name.startsWith('Pirat ')).length >= 7")
    ids = sl.js("() => App.state.combatants.filter(c => /^Pirat [1-3]$/.test(c.name)).map(c=>c.id)")
    g({"type": "group_create", "name": "Enterer", "ids": ids})
    ids2 = sl.js("() => App.state.combatants.filter(c => /^Pirat [67]$/.test(c.name)).map(c=>c.id)")
    g({"type": "group_create", "name": "Wache", "ids": ids2})
    sl.warte_bis("() => (App.state.groups||[]).length === 2")
    sl.page.set_viewport_size({"width": 1400, "height": 1000})
    sl.page.wait_for_timeout(4000)          # Runden-Banner weg
    sl.js("() => document.querySelectorAll('.anfragen-schweb').forEach(e=>e.remove())")
    sl.page.locator(SEC).scroll_into_view_if_needed()
    return sl


def test_haken_lasso_leiste(tisch):
    sl = _tisch(tisch)
    _bild(sl, "0_heute_ruhe.png")

    # Drüberfahren zeigt den Kreis, Klick darauf wählt - KEINE Karte.
    p4 = _token(sl, "Pirat 4")
    p4.hover()
    sl.page.wait_for_timeout(300)
    assert float(sl.js("() => getComputedStyle([...document.querySelectorAll('.zone-token')].find(t => /Pirat 4/.test(t.textContent)).querySelector('.t-haken')).opacity")) > 0.9
    _bild(sl, "1_drueberfahren.png")
    p4.locator(".t-haken").click()
    sl.page.wait_for_timeout(300)
    assert sl.js("() => App.tokenPopupId") is None
    assert sl.js("() => App.auswahl.size") == 1

    # Jetzt wählt jeder normale Klick weiter (und nimmt beim zweiten wieder raus).
    _token(sl, "Pirat 5").click()
    _token(sl, "Möwe").click()
    sl.page.wait_for_timeout(300)
    assert sl.js("() => App.auswahl.size") == 3
    assert sl.js("() => App.tokenPopupId") is None
    _token(sl, "Möwe").click()
    sl.page.wait_for_timeout(200)
    assert sl.js("() => App.auswahl.size") == 2
    _token(sl, "Möwe").click()
    sl.page.mouse.move(5, 5)
    sl.page.wait_for_timeout(400)
    leiste = sl.page.locator(".auswahl-leiste")
    assert "3" in leiste.locator(".al-zahl").inner_text()
    _bild(sl, "2_haken_auswahl.png")

    # „zu Enterer" steckt alle drei hinein, Auswahl ist danach leer.
    leiste.locator("[data-act=auswahl-zu]", has_text="Enterer").click()
    sl.warte_bis("() => App.state.combatants.filter(c => c.groupId === App.state.groups.find(g => g.name==='Enterer').id).length === 6")
    assert sl.js("() => App.auswahl.size") == 0
    assert sl.page.locator(".auswahl-leiste").count() == 0

    # Ohne Auswahl öffnet ein Klick wie gewohnt die Karte.
    _token(sl, "Pirat 6").click()
    sl.warte_bis("() => App.tokenPopupId !== null")
    sl.page.keyboard.press("Escape")
    sl.js("() => { App.tokenPopupId = null; render(); }")
    sl.page.wait_for_timeout(300)

    # Lasso: auf freier Stelle im Board drücken und Rahmen über zwei Figuren ziehen.
    a = _token(sl, "Pirat 4").bounding_box()
    b = _token(sl, "Pirat 5").bounding_box()
    band = sl.page.locator(f"{SEC} .zkt-zelle", has=sl.page.locator(".zone-token", has_text="Pirat 4")).first.bounding_box()
    start = (band["x"] + band["width"] - 6, band["y"] + band["height"] - 4)
    assert start[0] > b["x"] + b["width"]                       # wirklich freie Stelle
    sl.page.mouse.move(*start)
    sl.page.mouse.down()
    sl.page.mouse.move(min(a["x"], b["x"]) + 6, min(a["y"], b["y"]) + 4, steps=8)
    sl.page.wait_for_timeout(100)
    assert sl.page.locator(".lasso-rahmen").count() == 1
    drin = sl.js("() => [...document.querySelectorAll('.zone-token.lasso-drin')].map(t => t.textContent.trim())")
    assert any("Pirat 4" in t for t in drin) and any("Pirat 5" in t for t in drin)
    _bild(sl, "3_lasso.png")
    sl.page.mouse.up()
    sl.page.wait_for_timeout(300)
    assert sl.page.locator(".lasso-rahmen").count() == 0
    namen = sl.js("() => [...App.auswahl].map(id => App.state.combatants.find(c => c.id === id).name)")
    assert "Pirat 4" in namen and "Pirat 5" in namen
    assert sl.js("() => App.tokenPopupId") is None

    # Bewegen setzt alle Gewählten auf die Bahn.
    sl.page.locator(".auswahl-leiste select[data-act=auswahl-bewegen]").select_option("2")
    sl.warte_bis("""(n) => n.every(x => { const c = App.state.combatants.find(c => c.name === x); return c && c.zone === 2; })""", namen)
    assert sl.js("() => App.auswahl.size") == 0

    # Esc hebt eine Auswahl auf.
    _token(sl, "Pirat 6").hover()
    _token(sl, "Pirat 6").locator(".t-haken").click()
    sl.page.wait_for_timeout(200)
    sl.page.keyboard.press("Escape")
    sl.page.wait_for_timeout(200)
    assert sl.js("() => App.auswahl.size") == 0


def _ziehe(sl, figur, gruppe):
    """Ziehen als echte DragEvents (Playwrights Maus-Ziehen kommt im
    Kopflos-Chromium nicht zuverlässig als HTML5-Drag an)."""
    sl.js("""(f) => {
      window._dt = new DataTransfer();
      const t = [...document.querySelectorAll('.zone-token')].find(t => t.textContent.includes(f));
      t.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
    }""", figur)
    sl.warte_bis("() => document.body.classList.contains('figur-zieht')")
    sl.js("""(g) => {
      const f = [...document.querySelectorAll('.grp-ablage[data-group]')].find(x => x.textContent.includes(g));
      f.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
    }""", gruppe)


def _loslassen(sl):
    sl.js("""() => {
      const f = document.querySelector('.grp-ablage.ablage-aktiv');
      f.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
      document.dispatchEvent(new DragEvent('dragend', {bubbles: true}));
    }""")


def test_ziehen_in_gruppe(tisch):
    sl = _tisch(tisch)
    for n in ("Pirat 4", "Pirat 5", "Möwe"):
        _token(sl, n).hover()
        _token(sl, n).locator(".t-haken").click()
        sl.page.wait_for_timeout(150)
    assert sl.js("() => App.auswahl.size") == 3
    _ziehe(sl, "Pirat 4", "Wache")
    assert sl.js("() => document.querySelector('.grp-ablage.ablage-aktiv').getAttribute('data-plus')") == "＋3"
    assert sl.page.locator(".zone-token.grp-leuchtet").count() == 2
    sl.page.mouse.move(5, 5)
    sl.page.wait_for_timeout(300)
    _bild(sl, "4_ziehen.png")
    _loslassen(sl)
    sl.warte_bis("() => App.state.combatants.filter(c => c.groupId === App.state.groups.find(g => g.name==='Wache').id).length === 5")
    assert not sl.js("() => document.body.classList.contains('figur-zieht')")
    assert sl.page.locator(".grp-leuchtet, .ablage-aktiv, [data-plus]").count() == 0
    assert sl.js("() => App.auswahl.size") == 0


def _zone_ziehen(sl, figur, zone):
    """Wie _ziehe, aber auf eine Zonen-Bahn statt ein Gruppenfeld."""
    sl.js("""(f) => {
      window._dt = new DataTransfer();
      const t = [...document.querySelectorAll('.zones-target .zone-token')].find(t => t.textContent.includes(f));
      t.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
    }""", figur)
    sl.warte_bis("() => document.body.classList.contains('figur-zieht')")
    sl.js("""(z) => {
      const b = document.querySelector(`.zones-target .zkt-zelle[data-zone="${z}"]`);
      b.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
    }""", zone)


def _zone_loslassen(sl):
    sl.js("""() => {
      const b = document.querySelector('.zkt-zelle.ablage-aktiv');
      b.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
      document.dispatchEvent(new DragEvent('dragend', {bubbles: true}));
    }""")


def _mitgehend(sl):
    return sorted(sl.js("() => [...document.querySelectorAll('.zones-target .zone-token.geht-mit .tname')].map(t => t.textContent)"))


def test_gruppe_deutlich_markiert_und_gezogen(tisch):
    """Kalle 06.12.2026: markierte Gruppe deutlich; beim Ziehen in eine Zone
    sichtbar, dass die ganze Gruppe mitgeht (Variante A Lapis-Plakette)."""
    from hilfe import KONTRAST_JS
    sl = _tisch(tisch)
    for n in ("Pirat 4", "Pirat 5", "Möwe"):
        _token(sl, n).hover()
        _token(sl, n).locator(".t-haken").click()
        sl.page.wait_for_timeout(150)
    sl.page.mouse.move(5, 5)
    sl.page.wait_for_timeout(300)
    # Gewählt = gefüllte Plakette, nicht nur ein Rand.
    bg = sl.js("() => getComputedStyle([...document.querySelectorAll('.zone-token.ausgewaehlt')][0]).backgroundImage")
    assert "gradient" in bg
    # Nicht Gewählte zeigen ihren leeren Kreis nur beim Drüberfahren - sonst
    # gehen die gewählten Haken im Kreise-Meer unter.
    assert float(sl.js("() => getComputedStyle([...document.querySelectorAll('.zone-token:not(.ausgewaehlt)')][0].querySelector('.t-haken')).opacity")) < 0.1
    funde = [f for f in sl.js(KONTRAST_JS, "details.section[data-sec=zones] .zones-target") if "Pirat" in str(f) or "Möwe" in str(f)]
    assert not funde, funde
    _bild(sl, "5_markiert.png")

    # Auswahl in eine Zone ziehen: alle drei als Lücke, Bahn mit ＋3.
    _zone_ziehen(sl, "Pirat 4", 3)
    assert _mitgehend(sl) == ["Möwe", "Pirat 4", "Pirat 5"]
    assert sl.js("() => document.querySelector('.zkt-zelle.ablage-aktiv').getAttribute('data-plus')") == "＋3"
    sl.page.wait_for_timeout(600)
    _bild(sl, "6_auswahl_ziehen.png")
    _zone_loslassen(sl)
    sl.warte_bis("""() => ['Pirat 4','Pirat 5','Möwe'].every(n => App.state.combatants.find(c => c.name === n).zone === 3)""")
    assert sl.page.locator(".geht-mit, .ablage-aktiv, [data-plus]").count() == 0

    # Gruppe ohne Auswahl: in eine Zone geht die GANZE Gruppe mit (in ihrer Farbe) ...
    _zone_ziehen(sl, "Pirat 1", 2)
    assert _mitgehend(sl) == ["Pirat 1", "Pirat 2", "Pirat 3"]
    assert sl.js("() => document.querySelector('.zkt-zelle.ablage-aktiv').style.getPropertyValue('--mz')") != ""
    sl.page.wait_for_timeout(600)
    _bild(sl, "7_gruppe_ziehen.png")
    # ... auf ein Gruppenfeld aber nur sie selbst (so verhält sich auch das Ablegen).
    sl.js("""() => {
      const f = [...document.querySelectorAll('.grp-ablage[data-group]')].find(x => x.textContent.includes('Wache'));
      f.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
    }""")
    assert _mitgehend(sl) == ["Pirat 1"]
    assert sl.js("() => document.querySelector('.grp-ablage.ablage-aktiv').getAttribute('data-plus')") == "＋1"
    # zurück auf die Zone und ablegen: ganze Gruppe wandert.
    sl.js("""() => document.querySelector('.zones-target .zkt-zelle[data-zone="2"]').dispatchEvent(
      new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: window._dt}))""")
    _zone_loslassen(sl)
    sl.warte_bis("""() => ['Pirat 1','Pirat 2','Pirat 3'].every(n => App.state.combatants.find(c => c.name === n).zone === 2)""")
