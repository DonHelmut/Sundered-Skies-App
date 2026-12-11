"""Rundgang Nachtlauf 11.12.2026 - Sicherung und Kampf-Vorbereitung mitten
im Abend: Sicherung über die Oberfläche zurückholen, exportieren und wieder
importieren, während Handys im Kampf sind; danach ↶ (darf die Sicherung nicht
wieder wegnehmen); Kampf aus KI-Text einfügen und starten; neues Protokoll
freigeben und am Handy lesen. Kein JS-Fehler, kein Fehler im Server-Log."""
import re

from hilfe import voller_tisch


def _menue(sl, knopf):
    sl.js("() => { const d = document.querySelector('details.kopf-menue'); if (d) d.open = true; }")
    sl.page.locator(f".kopf-menue {knopf}").first.click()


def _server_log_sauber(server):
    log = (server.daten / "log.txt")
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    roh = "".join(p.read_text(encoding="utf-8", errors="replace")
                  for p in server.daten.parent.glob("server-*.log"))
    assert "Traceback" not in roh and "Traceback" not in text, roh[-3000:] + text[-3000:]


def test_sicherung_mitten_im_abend(tisch, server, tmp_path):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein")))
    g = tisch.gm
    # Stand A sichern (wie „Abend beenden").
    assert sl.js("async () => (await (await fetch('/api/sicherungen/jetzt', {method:'POST'})).json()).ok")
    # Danach ändert sich einiges: neuer Charakter, Gegner, Notiz am Handy.
    g({"type": "roster_upsert", "name": "Später", "isWildCard": True})
    g({"type": "bestiary_upsert", "name": "Hai", "isWildCard": False})
    hs[0].js("""() => gmAction({type: 'notizen_setzen', eintraege: [
        {id: 'n1', text: 'Der Wirt lügt', thema: 'nsc'}, {id: 'n3', text: 'Neu nach Sicherung'}]})""")
    hs[0].warte_bis("() => (App.state.meineNotizen || []).length === 2 && "
                    "App.state.meineNotizen.some(n => n.text === 'Neu nach Sicherung')")
    g({"type": "new_round", "runde": sl.state()["round"]})
    runde = sl.state()["round"]
    # Zurückholen über das Menü.
    _menue(sl, "[data-act=sicherungen-zeigen]")
    sl.page.locator("[data-act=sicherung-zurueck]").first.click()
    # Die Liste hat selbst „↺ Zurückholen"-Knöpfe und blendet erst aus - den
    # Knopf in der Rückfrage nehmen, nicht wieder einen aus der Liste.
    frage = sl.page.locator(".app-dialog-hg").filter(has_text="Diese Sicherung zurückholen?")
    frage.locator("button", has_text="Zurückholen").last.click()
    sl.warte_bis("() => !App.state.roster.some(r => r.name === 'Später')", frist=8000)
    assert not any(b["name"] == "Hai" for b in sl.state()["bestiary"])
    hs[0].warte_bis("() => !(App.state.meineNotizen || []).some(n => n.text === 'Neu nach Sicherung')")
    # Der Kampf läuft weiter, die Handys auch.
    assert sl.state()["round"] == runde
    for h in hs:
        h.warte_bis("() => App.state.combatants.some(c => c.playerId === App.myPlayerId)")
    # ↶ nimmt nur den letzten Kampfschritt zurück, nicht die Sicherung.
    sl.page.locator("[data-act=undo]").first.click()
    sl.warte_bis(f"() => App.state.round === {runde - 1}", frist=5000)
    assert not any(r["name"] == "Später" for r in sl.state()["roster"])
    assert not any(b["name"] == "Hai" for b in sl.state()["bestiary"])

    # Export über den Menü-Link, dann wieder importieren (Datei-Auswahl).
    sl.js("() => { document.querySelector('details.kopf-menue').open = true; }")
    with sl.page.expect_download() as dl:
        sl.page.locator(".kopf-menue a[href='/api/export'] button").click()
    zip_pfad = tmp_path / "sicherung.zip"
    dl.value.save_as(zip_pfad)
    g({"type": "roster_upsert", "name": "Wegwerf", "isWildCard": True})
    sl.warte_bis("() => App.state.roster.some(r => r.name === 'Wegwerf')")
    sl.page.locator("input[data-act=pick-import]").set_input_files(str(zip_pfad))
    sl.dialog_knopf("Einspielen")
    sl.page.locator(".app-dialog-hg").filter(has_text="Sicherung eingespielt").wait_for(timeout=8000)
    sl.page.keyboard.press("Escape")
    sl.warte_bis("() => !App.state.roster.some(r => r.name === 'Wegwerf')")
    for h in hs:
        h.reload()
        h.warte_bis("() => App.joined && App.myPlayerId && App.state && "
                    "App.state.combatants.some(c => c.playerId === App.myPlayerId)", frist=15000)
    _server_log_sauber(server)


def test_kampf_aus_text_und_chronik(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein")))
    g = tisch.gm
    g({"type": "end_combat"})
    sl.js("() => { kampfImportDialog(); }")
    feld = sl.page.locator(".ki-text")
    feld.fill("KAMPF: Wolkenhafen\nGEGNER: Wolkenpirat\nANZAHL: 3\nZONE: Nahbereich\n\n"
              "GEGNER: Kapitän Varsk\nANZAHL: 1\nWILDCARD: ja\nVERDECKT: ja\nTALENTE: Kühler Kopf\n")
    sl.page.locator(".ki-vorschau").filter(has_text=re.compile("Wolkenpirat")).wait_for(timeout=5000)
    sl.dialog_knopf("Als Kampf speichern")
    sl.warte_bis("() => App.state.encounters.some(e => e.name === 'Wolkenhafen')")
    enc = next(e for e in sl.state()["encounters"] if e["name"] == "Wolkenhafen")
    g({"type": "start_encounter", "id": enc["id"]})
    sl.warte_bis("() => App.state.combatants.filter(c => /Wolkenpirat/.test(c.name)).length === 3")
    for h in hs:
        h.warte_bis("() => App.state.combatants.filter(c => !c.playerId).length >= 4")
        # Verdeckter Kapitän: am Handy ohne Namen.
        assert not h.js("() => App.state.combatants.some(c => c.name === 'Kapitän Varsk')")
    g({"type": "protokoll_speichern", "text": "# Wolkenhafen\nDie Piraten kamen aus dem Nebel.",
       "freigegeben": True})
    for h in hs:
        h.warte_bis("() => (App.state.protokolle || []).some(p => p.name === 'Wolkenhafen')", frist=8000)
        pid = h.js("() => App.state.protokolle.find(p => p.name === 'Wolkenhafen').id")
        text = h.js("async (id) => (await (await fetch('/api/protokoll/' + id)).json()).text", pid)
        assert "aus dem Nebel" in text
    _server_log_sauber(server)
