"""Rundgang Nachtlauf 12.12.2026 - Charaktere und Bibliothek mitten im Abend:
SL bearbeitet einen verletzten Charakter über die Oberfläche (Verletzung muss
den nächsten Beitritt überstehen), löscht den Charakter, den ein Handy gerade
spielt, und die Gegner-Vorlage, deren Figuren im Kampf stehen; Vorlagen mit
Bild; danach alle Knöpfe der Bibliothek. Kein JS-Fehler, kein Server-Fehler."""
from hilfe import kriechen, panel_auf, voller_tisch

BILD = "iVBORw0KGgoAAAANSUhEUgAAAAgAAAAICAIAAABLbSncAAAAEUlEQVR4nGPYoqGBFTEMLQkAiT9BAQv6FOYAAAAASUVORK5CYII="


def _server_log_sauber(server):
    roh = "".join(p.read_text(encoding="utf-8", errors="replace")
                  for p in server.daten.parent.glob("server-*.log"))
    log = server.daten / "log.txt"
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    assert "Traceback" not in roh, roh[-3000:]
    assert "FEHLER in Nachricht" not in text, text[-3000:]


def _bib_reiter(sl, key):
    panel_auf(sl, "bibliothek")
    sl.page.locator(f"[data-act=bib-reiter][data-reiter={key}]").first.click()
    sl.warte_bis("(k) => !!document.querySelector(`[data-act=bib-reiter][data-reiter=${k}].aktiv`)", key)


def test_charakter_bearbeiten_behaelt_verletzung(tisch, server):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    korgo_h = hs[1]
    korgo = sl.js("App.state.combatants.find(c => c.name === 'Korgo')")
    g({"type": "set_status", "id": korgo["id"], "wounds": 3, "out": True})
    g({"type": "heilrunde_start"})
    g({"type": "heil_ko", "id": korgo["id"], "erg": "nein"})
    g({"type": "heil_verletzung", "id": korgo["id"]})
    sl.warte_bis("() => (App.state.combatants.find(c => c.name === 'Korgo').verletzungen || []).length === 1")
    g({"type": "heilrunde_ende"})

    # SL benennt Korgo über die Bibliothek um (Tipp auf den Namen, speichern).
    _bib_reiter(sl, "roster")
    sl.page.locator(f".bib-zeile[data-bib-id='{korgo['characterId']}'] .bib-t").click()
    sl.page.locator("#charname").fill("Korgo der Alte")
    sl.klick("[data-act=save-char]")
    sl.warte_bis("(id) => App.state.roster.find(r => r.id === id).name === 'Korgo der Alte'",
                 korgo["characterId"])
    char = next(r for r in sl.state()["roster"] if r["id"] == korgo["characterId"])
    assert len(char.get("verletzungen") or []) == 1

    # Korgo verlässt das Spiel und kommt mit demselben Charakter zurück.
    korgo_h.js("() => doLeave()")
    sl.warte_bis("(id) => !App.state.combatants.some(c => c.characterId === id)", korgo["characterId"])
    korgo_h.warte_bis("() => !!document.querySelector('[data-act=join-als]')")
    korgo_h.page.locator(f"[data-act=join-als][data-id='{korgo['characterId']}']").first.click()
    korgo_h.warte_bis("() => App.joined && App.myPlayerId && App.state.combatants.some("
                      "c => c.playerId === App.myPlayerId)", frist=15000)
    neu = sl.js("(id) => App.state.combatants.find(c => c.characterId === id)", korgo["characterId"])
    assert neu["name"] == "Korgo der Alte"
    assert len(neu.get("verletzungen") or []) == 1
    _server_log_sauber(server)


def test_bibliothek_loeschen_mitten_im_kampf(tisch, server):
    sl, hs = voller_tisch(tisch)
    g = tisch.gm
    url = sl.js("""async (b64) => {
        const bin = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
        const fd = new FormData(); fd.append('file', new File([bin], 'pirat.png', {type: 'image/png'}));
        return (await (await fetch('/api/upload', {method: 'POST', body: fd})).json()).url; }""", BILD)
    st = sl.state()
    pirat = next(b for b in st["bestiary"] if b["name"] == "Pirat")
    g({**pirat, "type": "bestiary_upsert", "image": url})
    g({"type": "ally_upsert", "id": st["allies"][0]["id"], "name": "Lotse Brann", "image": url})
    sl.warte_bis("() => App.state.bestiary.some(b => b.image) && App.state.allies.some(a => a.image)")

    # Tessas Charakter löschen, während sie spielt: die Figur bleibt im Kampf.
    tessa = next(r for r in sl.state()["roster"] if r["name"] == "Tessa")
    _bib_reiter(sl, "roster")
    sl.page.locator(f".bib-zeile[data-bib-id='{tessa['id']}'] [data-art=menue]").click()
    sl.page.locator(f"[data-act=delete-char][data-id='{tessa['id']}']").click()
    sl.dialog_knopf("Löschen")
    sl.warte_bis("(id) => !App.state.roster.some(r => r.id === id)", tessa["id"])
    hs[0].warte_bis("() => App.state.combatants.some(c => c.playerId === App.myPlayerId)")
    # Die Nachricht „Nur für Tessa" aus voller_tisch liegt noch oben.
    hs[0].js("() => document.querySelectorAll('[data-act=dismiss-msg]').forEach((b) => b.click())")
    hs[0].warte_bis("() => !document.querySelector('.msg-overlay')")
    hs[0].reiter("bogen")
    hs[0].reiter("kampf")

    # Gegner-Vorlage löschen, deren Piraten im Kampf stehen; gespeicherte
    # Begegnung trotzdem einsetzen.
    _bib_reiter(sl, "bestiary")
    sl.page.locator(f".bib-zeile[data-bib-id='{pirat['id']}'] [data-art=menue]").click()
    sl.page.locator(f"[data-act=bestiary-delete][data-id='{pirat['id']}']").click()
    sl.dialog_knopf("Löschen")
    sl.warte_bis("(id) => !App.state.bestiary.some(b => b.id === id)", pirat["id"])
    assert sum(c["name"].startswith("Pirat ") for c in sl.state()["combatants"]) == 2
    enc = sl.state()["encounters"][0]
    g({"type": "start_encounter", "id": enc["id"], "ersetzen": True})
    sl.warte_bis("() => App.state.combatants.filter(c => c.kind === 'npc').length === 2")
    for h in hs:
        h.warte_bis("() => App.state.combatants.some(c => c.playerId === App.myPlayerId)")

    # Alle Knöpfe der Bibliothek (alle Reiter) einmal drücken.
    # Das Kriechen öffnet auch Blätter außerhalb der Bibliothek - darum vor
    # jedem Reiter neu laden.
    for key in ("roster", "bestiary", "allies", "encounters"):
        sl.reload()
        sl.warte_bis("() => App.state && App.role === 'gm'")
        _bib_reiter(sl, key)
        sl.js("() => document.querySelectorAll('details[data-sec]:not([data-sec=bibliothek])')"
              ".forEach((d) => { d.open = false; })")
        kriechen(sl, max_klicks=60)
    _server_log_sauber(server)
