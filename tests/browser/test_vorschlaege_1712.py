"""Vorschläge 17.12.2026 (Kalle: A + C): Briefe vom Spielleiter und
Charakterwahl als Porträtkarten.

A: ✉ Post zeigt SL-Nachrichten als Pergamentbriefe (Siegel rot = geflüstert,
Messing = an alle), ältere eingeklappt statt weg; die Ankunft ist ein Brief.
C: Beitritt als Kartengitter - zuletzt gespielter vorne mit „Weiter", belegte
mit Siegel „Am Tisch" (Tipp wackelt nur), „＋ Neuer Charakter" als Kachel,
Spielername als Chip darunter.
Mit BILDER=<Ordner> entstehen nebenbei Screenshots (gebaut/)."""
import os
from pathlib import Path

from hilfe import KONTRAST_JS

BILDER = os.environ.get("BILDER")


def _bild(s, name, full=False):
    if not BILDER:
        return
    Path(BILDER).mkdir(parents=True, exist_ok=True)
    s.page.wait_for_timeout(500)
    s.page.screenshot(path=str(Path(BILDER) / name), full_page=full)


def _weg(s):
    for _ in range(6):
        b = s.page.locator("[data-act=dismiss-msg]")
        if not b.count():
            return
        try:
            b.first.click(timeout=1000)
        except Exception:
            pass
        s.page.wait_for_timeout(250)


def test_briefe_vom_spielleiter(tisch):
    tisch.sl()
    t = tisch.handy("Tessa")
    k = tisch.handy("Korgo", "klein")
    pid_t, pid_k = t.js("App.myPlayerId"), k.js("App.myPlayerId")
    _weg(t)
    _weg(k)
    for i in range(5):
        tisch.gm({"type": "message", "target": "all", "text": f"Alte Kunde {i}"})
    t.page.wait_for_timeout(400)
    _weg(t)
    _weg(k)

    # Ankunft: Flüstern an zwei, dann an alle - zwei Briefe in EINER Karte.
    tisch.gm({"type": "message", "target": [pid_t, pid_k], "text": "Der Kapitän lügt.\nAchtet auf seine Hände."})
    tisch.gm({"type": "message", "target": "all", "text": "Sturm zieht auf"})
    t.warte_bis("() => document.querySelectorAll('.msg-overlay.br-ankunft .br-brief.gross').length === 2")
    assert t.js("!!document.querySelector('.br-brief.gross.gefl .br-siegel svg')")
    assert "Korgo" in t.page.locator(".br-brief.gefl .br-mit").inner_text()
    _bild(t, "2_neu_ankunft.png")
    t.klick("[data-act=dismiss-msg]")
    t.warte_bis("() => !document.querySelector('.msg-overlay')")

    # Post: 4 Briefe offen, Rest unter „Ältere Briefe", aufklappbar.
    t.reiter("msgs")
    t.warte_bis("() => document.querySelectorAll('.br-post > .br-brief').length === 4")
    assert t.page.locator(".br-aelter b").inner_text() == "3"
    assert t.js("document.querySelectorAll('.br-post > .br-brief.gefl').length") == 1
    # Lesezeichen merkt den Brief als Notiz, Band wird rot.
    t.locator(".br-brief.gefl [data-act=notiz-merken]").click()
    t.warte_bis("() => !!document.querySelector('.br-brief.gefl .br-merk.an')")
    t.warte_bis("() => (App.state.meineNotizen || []).some(n => n.text.startsWith('Der Kapitän lügt'))")
    _bild(t, "1_neu_post.png", full=True)
    t.klick("[data-act=briefe-aelter]")
    t.warte_bis("() => document.querySelectorAll('.br-alt .br-brief').length === 3")
    t.kein_waagrechtes_scrollen("Briefe")
    t.klick("[data-act=briefe-aelter]")
    t.warte_bis("() => !document.querySelector('.br-alt')")
    # Pergament mit eigener Schrift: lesbar auf jedem Skin.
    assert t.js(KONTRAST_JS, ".br-post") == []

    assert tisch.alle_fehler() == []


def test_charakterwahl_portraetkarten(tisch):
    sl = tisch.sl()
    for n in ["Flix", "Svarnok", "Razgar von Jendrichingen"]:
        tisch.gm({"type": "roster_upsert", "name": n, "isWildCard": True})
    tisch.handy("Korgo", "klein")
    flix = next(r for r in sl.state()["roster"] if r["name"] == "Flix")

    neu = tisch.handy_offen("iphone", "Neu")
    neu.js(f"""() => {{ localStorage.setItem('letzterCharakter', JSON.stringify({{id: '{flix["id"]}', name: 'Flix'}}));
        App._letztesHtml = null; render(); }}""")
    neu.warte_bis("() => document.querySelectorAll('.lo-gitter .lo-k').length === 5")
    # Zuletzt gespielter vorne, mit Plakette; belegter mit Siegel.
    erste = neu.page.locator(".lo-gitter .lo-k").first
    assert "Flix" in erste.inner_text() and erste.locator(".lo-plak").count() == 1
    korgo = neu.page.locator(".join-char.belegt", has_text="Korgo")
    assert korgo.locator(".lo-siegel").count() == 1
    assert neu.js("document.querySelector('.lo-gitter .lo-k:last-child').dataset.modus") == "neu"
    # Alles ohne Scrollen sichtbar (Bühne kleiner).
    assert neu.js("document.querySelector('.lo-spieler').getBoundingClientRect().bottom <= innerHeight")
    _bild(neu, "3_neu_wahl.png")
    # Belegt antippen: wackelt, keine Meldung, kein Beitritt.
    korgo.click()
    neu.page.wait_for_timeout(300)
    assert not neu.js("!!document.querySelector('.join-form .pill.bad')") and not neu.js("App.joined")
    # Name-Chip öffnet das Feld, Enter klappt zu und zeigt den Namen.
    neu.klick("[data-act=join-name]")
    neu.page.locator("#joinname").fill("Stefan")
    _bild(neu, "4_neu_name.png")
    neu.page.locator("#joinname").press("Enter")
    neu.warte_bis("() => (document.querySelector('.lo-chip') || {}).innerText?.includes('Stefan')")
    # Neue Kachel → Formular, „zur Auswahl" zurück.
    neu.klick("[data-act=join-modus][data-modus=neu]")
    neu.warte_bis("() => !!document.getElementById('joinneu')")
    neu.klick("[data-act=join-modus][data-modus=liste]")
    neu.warte_bis("() => !!document.querySelector('.lo-gitter')")
    neu.kein_waagrechtes_scrollen("Wahl")
    # Ein Tipp auf Flix: drin, Spielername mitgenommen.
    neu.klick(f"[data-act=join-als][data-id='{flix['id']}']")
    neu.warte_bis("() => App.joined && App.state.combatants.some(c => c.playerId === App.myPlayerId && c.name === 'Flix')",
                  frist=15000)
    assert neu.js("localStorage.getItem('spielerName')") == "Stefan"
    assert tisch.alle_fehler() == []
