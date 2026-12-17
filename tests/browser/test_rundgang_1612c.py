"""Rundgang Nachtlauf 3 (16.12.2026): Charakterbogen am Handy mit drei
Handys - Werte über die echten Felder, Foto vom Papierbogen mitten im
Bearbeiten, Talente/Glück, Gerätewechsel (Spiel verlassen, anderes Handy
nimmt den Charakter), Server-Neustart mit Fortsetzen, SL ändert den
Charakter, „Alte Bilder aufräumen"."""
import base64
import urllib.request

from hilfe import voller_tisch

# 1×1-PNG - reicht für den Upload-Weg (das Handy verkleinert vorher).
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==")


def _weg(h):
    """Nachrichten wegtippen, die Chronik (neues Gerät) zuklappen."""
    for _ in range(6):
        for sel in ("[data-act=dismiss-msg]", ".protokoll-fenster [data-act=prot-zu]"):
            k = h.locator(sel)
            if k.count():
                try: k.first.click(timeout=1000)
                except Exception: pass
        h.page.wait_for_timeout(250)


def _bogen(sl, name):
    return sl.js("(n) => (App.state.roster.find(r => r.name === n) || {}).bogen || null", name)


def test_bogen_handys(tisch, server, tmp_path):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Naxor", "gross")))
    g = tisch.gm
    t, k, n = hs
    for h in hs:
        _weg(h)

    # 1) Tessa trägt über die echten Felder ein: Parade, eine Waffe, Talent.
    t.reiter("bogen")
    t.klick("[data-act=bogen-bearbeiten]")
    t.fill("[data-bogen=parade]", "7")
    t.klick("[data-act=bogen-dazu][data-liste=waffen]")
    t.fill("[data-bogen='waffen.0.name']", "Säbel")
    t.fill("[data-bogen='waffen.0.schaden']", "St+W6")
    # Mitten im Bearbeiten: Foto vom Papierbogen (sofort gespeichert).
    t.klick("[data-act=bogen-reiter][data-reiter=foto]")
    datei = tmp_path / "bogen.png"
    datei.write_bytes(PNG)
    t.locator("input[data-act=bfoto-wahl]").set_input_files(str(datei))
    sl.warte_bis("() => ((App.state.roster.find(r => r.name === 'Tessa') || {}).bogen || {}).foto", frist=8000)
    # Foto-Speichern darf den offenen Entwurf (Parade, Säbel) nicht verwerfen.
    assert t.js("App.bogenEntwurf && App.bogenEntwurf.parade") == "7"
    t.klick("[data-act=bogen-reiter][data-reiter=talente]")
    t.locator("input[data-talent=gluck]").check()
    t.klick("[data-act=bogen-speichern]")
    sl.warte_bis("() => ((App.state.roster.find(r => r.name === 'Tessa') || {}).bogen || {}).parade === '7'")
    b = _bogen(sl, "Tessa")
    assert b["waffen"][0]["name"] == "Säbel" and b["foto"].startswith("/uploads/")
    sl.warte_bis("() => App.state.roster.find(r => r.name === 'Tessa').gluck === true")
    foto = b["foto"]
    assert urllib.request.urlopen(server.url + foto.lstrip("/"), timeout=5).status == 200

    # 2) Korgo und Naxor gleichzeitig: Korgo speichert, Naxor bricht ab.
    for h, wert in ((k, "5"), (n, "6")):
        h.reiter("bogen")
        h.klick("[data-act=bogen-bearbeiten]")
        h.fill("[data-bogen=parade]", wert)
    k.klick("[data-act=bogen-speichern]")
    n.klick("[data-act=bogen-abbrechen]")
    sl.warte_bis("() => ((App.state.roster.find(r => r.name === 'Korgo') || {}).bogen || {}).parade === '5'")
    assert not (_bogen(sl, "Naxor") or {}).get("parade")

    # 3) SL ändert Tessas Charakter (Name bleibt) -> Bogen + Foto bleiben.
    tid = sl.js("App.state.roster.find(r => r.name === 'Tessa').id")
    g({"type": "roster_upsert", "id": tid, "name": "Tessa", "isWildCard": True})
    sl.page.wait_for_timeout(500)
    assert _bogen(sl, "Tessa")["foto"] == foto

    # 4) „Alte Bilder aufräumen": das Bogen-Foto bleibt.
    sl.js("() => fetch('/api/bilder-aufraeumen', {method: 'POST'}).then(r => r.status)")
    assert urllib.request.urlopen(server.url + foto.lstrip("/"), timeout=5).status == 200

    # 5) Gerätewechsel: Tessa verlässt, ein neues Handy nimmt sie aus der Liste.
    t.js("() => doLeave()")
    sl.warte_bis("() => !App.state.combatants.some(c => c.name === 'Tessa')", frist=8000)
    neu = tisch.handy_offen("klein", name="Tessa2")
    knopf = neu.locator(f"[data-act=join-als][data-id='{tid}']")
    if not knopf.count():
        neu.klick("[data-act=join-modus][data-modus=liste]")
    neu.klick(f"[data-act=join-als][data-id='{tid}']")
    neu.warte_bis("() => App.joined && App.myPlayerId && App.state.combatants.some(c => c.playerId === App.myPlayerId)",
                  frist=15000)
    neu.page.wait_for_timeout(800)
    _weg(neu)
    neu.reiter("bogen")
    neu.warte_bis("() => document.querySelector('.bogen') && document.body.innerText.includes('Säbel')")
    assert neu.js("myCombatant().bogen.foto") == foto

    # 6) Server-Neustart + Fortsetzen: alles noch da, Foto lädt.
    server.neustart()
    sl.reload(); sl.warte_bis("() => App.state && App.role === 'gm'", frist=15000)
    g({"type": "resume_session"})
    sl.warte_bis("() => App.state.phase !== 'idle'", frist=10000)
    for h in (neu, k, n):
        h.warte_bis("() => App.joined && App.state && App.state.combatants.some(c => c.playerId === App.myPlayerId)",
                    frist=30000)
    assert _bogen(sl, "Tessa")["parade"] == "7"
    assert neu.js("myCombatant().bogen.waffen[0].name") == "Säbel"
    assert k.js("myCombatant().bogen.parade") == "5"
    assert urllib.request.urlopen(server.url + foto.lstrip("/"), timeout=5).status == 200

    for h in (neu, k, n):
        _weg(h)
        for r in ("kampf", "gruppe", "notizen", "geld", "bogen"):
            h.reiter(r)
            h.kein_waagrechtes_scrollen(r)
    assert not tisch.alle_fehler(), tisch.alle_fehler()


def test_bogen_lange_zeilen_bleiben_ganz(tisch, server):
    """Gefunden: Der Server schnitt Talente/Handicaps nach 40, Ausrüstung nach
    60 Zeichen still ab („Kampfreflexe (+2 auf Erholung von Angesc").
    Jetzt kommen übliche Zeilen ganz an und passen aufs kleinste Handy."""
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    t = hs[0]
    _weg(t)
    talent = "Kampfreflexe (+2 auf Erholung von Angeschlagen, Ehrenwort beim SL)"
    handicap = "Loyal (schwer): lässt nie einen Freund im Stich, auch nicht im Sturm"
    zeug = "Heiltrank ×3 aus der Apotheke von Port Mercy, riecht stark nach Fisch und Teer"
    waffe = "Zweihändiger Kriegshammer der Wolkenpiraten"
    info = "Parade −1, zweihändig, Panzerbrechend 2, nur mit beiden Händen"
    t.reiter("bogen")
    t.klick("[data-act=bogen-bearbeiten]")
    t.klick("[data-act=bogen-dazu][data-liste=waffen]")
    t.fill("[data-bogen='waffen.0.name']", waffe)
    t.fill("[data-bogen='waffen.0.info']", info)
    t.klick("[data-act=bogen-reiter][data-reiter=talente]")
    t.fill("textarea[data-bogen=talente]", talent + "\nGlück")
    t.fill("textarea[data-bogen=handicaps]", handicap)
    t.klick("[data-act=bogen-reiter][data-reiter=zeug]")
    t.fill("textarea[data-bogen=ausruestung]", zeug)
    t.klick("[data-act=bogen-speichern]")
    sl.warte_bis("() => ((App.state.roster.find(r => r.name === 'Tessa') || {}).bogen || {}).waffen?.length === 1")
    b = _bogen(sl, "Tessa")
    assert b["talente"] == [talent, "Glück"]
    assert b["handicaps"] == [handicap]
    assert b["ausruestung"] == [zeug]
    assert b["waffen"][0]["name"] == waffe and b["waffen"][0]["info"] == info
    for r in ("kampf", "werte", "talente", "zeug"):
        t.klick(f"[data-act=bogen-reiter][data-reiter={r}]")
        t.kein_waagrechtes_scrollen(r)
    t.klick("[data-act=bogen-reiter][data-reiter=kampf]")
    t.klick("[data-act=bogen-bearbeiten]")
    t.kein_waagrechtes_scrollen("bearbeiten")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
