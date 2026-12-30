"""Spielabend-Aufnahme: Stücke anhängen, Kampfzeiten mitschreiben, Prompt bauen."""
from server import aufnahme as A


def _kampf_vorbereiten(g):
    g.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    g.register_player("Tim", g.roster[-1]["id"], None)
    g.apply({"type": "add_npc", "name": "Ork", "count": 2})


def test_stuecke_landen_in_einer_datei(tmp_path):
    a = A.Aufnahmen(tmp_path / "aufnahmen")
    meta = a.starten("audio/webm;codecs=opus")
    assert a.stueck(meta["name"], b"abc")
    assert a.stueck(meta["name"], b"def")
    assert not a.stueck("2000-01-01_00-00", b"x")     # fremde Aufnahme
    assert a.audio_pfad(meta["name"]).read_bytes() == b"abcdef"
    a.stoppen()
    assert not a.stueck(meta["name"], b"zu spaet")
    assert a.liste()[0]["bytes"] == 6


def test_unsinnige_namen_kommen_nicht_in_den_pfad(tmp_path):
    a = A.Aufnahmen(tmp_path)
    for name in ("../game", "x", "2026-10-30_19-42/../../a", ""):
        assert a.audio_pfad(name) is None
        assert a.prompt(name, "Text") is None
        assert not a.loeschen(name)


def test_kampf_wird_mit_zeit_und_gegnern_gemerkt(fresh_game, tmp_path):
    g = fresh_game
    _kampf_vorbereiten(g)
    a = A.Aufnahmen(tmp_path)
    a.starten("audio/webm", g)
    g.apply({"type": "new_round"})
    a.beobachten(g)
    g.apply({"type": "new_round"})
    a.beobachten(g)
    g.apply({"type": "reset"})
    a.beobachten(g)
    zuege = [e["figur"] for e in a.aktiv["ereignisse"] if e["art"] == "zug"]
    ev = [e for e in a.aktiv["ereignisse"] if e["art"] != "zug"]
    assert [e["art"] for e in ev] == ["kampf_start", "kampf_ende"]
    assert zuege and zuege[-1] is None                 # nach dem Kampf: niemand dran
    assert set(zuege) <= {"Korgo", None}               # Gegner-Züge zählen als „niemand"
    assert ev[0]["gegner"] == ["2× Ork"]
    assert ev[0]["spieler"] == ["Korgo"]
    assert ev[1]["runden"] == 2
    assert a.aktiv["personen"] == {"Korgo": "Tim"}


def test_kampf_endet_wenn_letzter_gegner_faellt(fresh_game, tmp_path):
    # Viele SL räumen nach dem Kampf nicht ab - sonst wäre alles danach „Kampf".
    g = fresh_game
    _kampf_vorbereiten(g)
    a = A.Aufnahmen(tmp_path)
    a.starten("audio/webm", g)
    g.apply({"type": "new_round"})
    a.beobachten(g)
    for c in g.combatants:
        if c["kind"] == "npc":
            c["status"]["out"] = True
    a.beobachten(g)
    assert [e["art"] for e in a.aktiv["ereignisse"] if e["art"] != "zug"] == ["kampf_start", "kampf_ende"]


def test_stopp_mitten_im_kampf_schliesst_ihn(fresh_game, tmp_path):
    g = fresh_game
    _kampf_vorbereiten(g)
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm", g)
    g.apply({"type": "new_round"})
    a.stoppen(g)
    assert [e["art"] for e in meta["ereignisse"] if e["art"] != "zug"] == ["kampf_start", "kampf_ende"]
    assert a.aktiv is None


def test_neuer_start_beendet_haengende_aufnahme(tmp_path):
    # Seite neu geladen: die alte Aufnahme bleibt erhalten, eine neue beginnt.
    a = A.Aufnahmen(tmp_path)
    erste = a.starten("audio/webm")
    a.stueck(erste["name"], b"1")
    zweite = a.starten("audio/webm")
    assert zweite["name"] != erste["name"]
    assert [x["name"] for x in a.liste()] == [zweite["name"], erste["name"]]
    assert a.liste()[1]["laeuft"] is False


def test_prompt_enthaelt_namen_kaempfe_marken_und_text(fresh_game, tmp_path):
    g = fresh_game
    _kampf_vorbereiten(g)
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm", g)
    a.marke("Verrat des Kapitäns")
    g.apply({"type": "new_round"})
    a.stoppen(g)
    p = a.prompt(meta["name"], "<html><head><style>p{}</style></head><body>"
                 "<p>[00:00:01] S00: Ihr seht ein Schiff&nbsp;am Horizont.</p></body></html>",
                 extra="Die Insel heißt Grauzahn.")
    assert "Korgo (gespielt von Tim)" in p
    assert "Kampf gegen 2× Ork" in p
    assert "Verrat des Kapitäns" in p
    assert "Grauzahn" in p
    assert "S00: Ihr seht ein Schiff am Horizont." in p
    assert "<p>" not in p and "p{}" not in p
    assert (tmp_path / f"{meta['name']}-prompt.txt").exists()
    assert a.liste()[0]["hatTranskript"]


def test_leeres_transkript_gibt_keinen_prompt(tmp_path):
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    a.stoppen()
    assert a.prompt(meta["name"], "   ") is None


def test_loeschen_raeumt_alles_weg_aber_nicht_die_laufende(tmp_path):
    a = A.Aufnahmen(tmp_path)
    alt = a.starten("audio/webm")
    a.stueck(alt["name"], b"x")
    a.stoppen()
    a.prompt(alt["name"], "Text")
    neu = a.starten("audio/webm")
    assert not a.loeschen(neu["name"])
    assert a.loeschen(alt["name"])
    rest = [p.name for p in tmp_path.iterdir()]
    assert not any(n.startswith(alt["name"] + x) for n in rest for x in (".", "-transkript", "-prompt"))
    assert a.audio_pfad(neu["name"]) is None and a.liste()[0]["name"] == neu["name"]


def test_endung_passt_zum_browser():
    assert A.endung_fuer("audio/webm;codecs=opus") == ".webm"
    assert A.endung_fuer("audio/ogg;codecs=opus") == ".ogg"
    assert A.endung_fuer("audio/mp4") == ".m4a"
    assert A.uhrzeit(3_723_000) == "01:02:03"


def test_dauer_nach_server_absturz_aus_der_tondatei(tmp_path):
    import os
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"x")
    pfad = a.audio_pfad(meta["name"])
    t = (meta["start"] + 3_600_000) / 1000
    os.utime(pfad, (t, t))
    neu = A.Aufnahmen(tmp_path)          # Server neu gestartet, nichts aktiv
    assert 3_590_000 <= neu.liste()[0]["dauerMs"] <= 3_610_000


def test_live_zeilen_landen_bei_der_laufenden_aufnahme(tmp_path):
    a = A.Aufnahmen(tmp_path)
    assert not a.live(A.now_ms(), "S00", "Ohne Aufnahme")      # -> 409, nichts geschrieben
    meta = a.starten("audio/webm")
    assert a.live(meta["start"] + 65_000, "S01", "Ich  ziehe\nmeine Axt.")
    assert a.live(meta["start"] + 70_000, "../x", "Wer?")        # Unsinn -> „S??"
    zeilen = (tmp_path / f"{meta['name']}-live.txt").read_text(encoding="utf-8").splitlines()
    assert zeilen == ["[00:01:05] S01: Ich ziehe meine Axt.", "[00:01:10] S??: Wer?"]
    assert [z["n"] for z in a.live_ab(0)["zeilen"]] == [1, 2]
    assert [z["text"] for z in a.live_ab(1)["zeilen"]] == ["Wer?"]
    a.stoppen()
    assert a.liste()[0]["hatLive"]
    p = a.prompt_aus(meta["name"], "live")
    assert "[00:01:05] S01: Ich ziehe meine Axt." in p
    # Live-Prompt gilt nicht als genaues Transkript.
    assert not a.liste()[0]["hatTranskript"]
    assert a.prompt_aus(meta["name"], "genau") is None
    assert a.prompt_aus(meta["name"], "../x") is None
    assert a.loeschen(meta["name"])
    assert not (tmp_path / f"{meta['name']}-live.txt").exists()


def test_live_anzeige_haelt_nur_die_letzten_zeilen(tmp_path):
    a = A.Aufnahmen(tmp_path)
    a.starten("audio/webm")
    for i in range(A.LIVE_MERKEN + 10):
        a.live(None, "S00", f"Satz {i}")
    assert len(a.live_ab(0)["zeilen"]) == A.LIVE_MERKEN
    a.starten("audio/webm")                       # neue Aufnahme, Anzeige leer
    assert a.live_ab(0)["zeilen"] == []
    assert a.prompt_aus("2000-01-01_00-00", "live") is None


def test_sprecher_benennen_landet_im_prompt(tmp_path):
    a = A.Aufnahmen(tmp_path)
    a.begriffe_quelle = lambda: ["Vexmoor", "Krauzern"]
    meta = a.starten("audio/webm")
    meta["personen"] = {"Korgo": "Tim"}
    a.stoppen()
    (tmp_path / f"{meta['name']}-transkript.txt").write_text(
        "[00:00:01] S00: Ihr seht ein Schiff.\n[00:00:04] S01: Ich ziehe die Axt.\n"
        "[00:00:06] S02: Ich auch.\n", encoding="utf-8")
    sp = a.sprecher(meta["name"], "genau")
    assert [x["sprecher"] for x in sp["sprecher"]] == ["S00", "S01", "S02"]
    assert sp["vorschlaege"] == ["Spielleiter", "Korgo (Tim)"]
    assert sp["sprecher"][0]["beispiele"] == ["Ihr seht ein Schiff."]
    assert a.sprecher_benennen(meta["name"], "genau", {"S00": "Spielleiter", "S01": "Korgo (Tim)", "X": "böse"})
    assert a.sprecher(meta["name"], "genau")["namen"] == {"S00": "Spielleiter", "S01": "Korgo (Tim)"}
    p = a.prompt_aus(meta["name"], "genau")
    assert "] Spielleiter: Ihr seht ein Schiff." in p
    assert "] Korgo (Tim): Ich ziehe die Axt." in p
    assert "] S02: Ich auch." in p                     # nicht zugeordnet bleibt
    assert "hat der Spielleiter zugeordnet" in p
    assert "Vexmoor, Krauzern" in p
    # Live hat eigene Zuordnung (andere Nummern) - genau gilt dort nicht.
    assert a.sprecher(meta["name"], "live") is None


def test_namen_und_personen_einer_aufnahme(fresh_game, tmp_path):
    g = fresh_game
    _kampf_vorbereiten(g)
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm", g)
    g.apply({"type": "new_round"})
    a.stoppen(g)
    n = a.namen(meta["name"])
    assert "Korgo" in n and "Tim" in n and "2× Ork" in n
    assert a.personen_zahl(meta["name"]) == 2


TISCH = """[00:00:00] S00: Die Sturmvogel gleitet durch die Wolkenbank. Vor euch taucht die Insel Krauzern auf ein zerklüfteter Felsen im Nebel
[00:00:06] S01: Korgo stellt sich an den Bug und hält nach Skrael ausschaut. Die Viecher haben uns letztes Mal fast das Segel zerfetzt.
[00:00:13] S02: Tessa fragt Kapitän Branok, ob er schon einmal auf Krauzern gelandet ist.
[00:00:19] S00: Kapitän Branok kratzt sich am Bad. Der Leuchtturm brennt seit zwanzig Jahren nicht mehr, sagt er.
[00:00:25] S03: Wir holt ihre Karte heraus. Ich glaube, Sechs Mal hat uns diesen Auftrag
[00:00:31] S01: egal. Wir brauchen das Gold. Korgo zieht seine Axt und springt auf den Felsen
[00:00:36] S00: mit Kreischen aus dem Nebel. Drei Skrallen stürzen sich auf euch. Zieht Initiative.
[00:00:41] S02: Ich hab einen Jörga. Tester schießt mit der Armbrust auf den ersten Skrallen. Mira wirft jetzt auf den zweiten.
[00:00:51] S00: Nach dem Kampf liegt eine der Krallen verwundet am Boden. In seinen Krallen hält er ein Amulett für den
[00:00:56] S01: Wappen von Dexmond. Porbo nimmt das Amulett und steckt es ein. Vielleicht weiß der Leuchtturmwärter Aldric, was es bedeutet.
[00:01:05] S03: dran Brandung fragen, bevor wir weitergehen.
"""
PERSONEN = {"Korgo": "Tim", "Tessa": "Anna", "Mira": "Jo"}


def test_wer_ist_wer_aus_dem_kontext():
    # Echtes Ergebnis der Tisch-Simulation: Spieler sagen ihre Figur an.
    erg = A.sprecher_raten(TISCH, {"personen": PERSONEN})
    assert erg["S00"] == A.SPIELLEITER                     # redet am meisten
    assert erg["S01"] == "Korgo (Tim)"
    # S02 sagt „Tessa fragt" und (im verschmolzenen Stück) „Mira wirft" -
    # unentschieden: lieber offen lassen als falsch raten.
    assert "S02" not in erg
    assert "S03" not in erg                                # kein Hinweis -> bleibt S03


def test_wer_ist_wer_aus_anrede_und_zug():
    t = """[00:00:00] S00: Ihr steht vor dem Tor. Ein langer Satz vom Spielleiter, der viel erzählt und beschreibt.
[00:00:10] S00: Mira, was machst du?
[00:00:13] S01: Ich schau mir das Schloss an.
[00:00:20] S00: Und was macht Tessa?
[00:00:23] S02: Ich halte Wache, die Armbrust im Anschlag.
[00:00:30] S00: Gut. Noch ein langer Satz vom Spielleiter, damit er sicher am meisten redet.
[00:01:00] S02: Ich schieße auf den Ork und dann noch einmal, weil ich einen Joker habe.
[00:01:20] S01: Ich zaubere einen Blitz auf den zweiten Ork, so stark ich kann.
"""
    meta = {"personen": PERSONEN, "ereignisse": [
        {"t": 58000, "art": "zug", "figur": "Tessa"}, {"t": 75000, "art": "zug", "figur": "Mira"},
        {"t": 95000, "art": "zug", "figur": None}]}
    erg = A.sprecher_raten(t, meta)
    assert erg == {"S00": A.SPIELLEITER, "S01": "Mira (Jo)", "S02": "Tessa (Anna)"}


def test_stimm_anmeldung_schlaegt_raten():
    # Zu Beginn: SL tippt „Korgo", Tim sagt was; dann „Tessa"; dann „Spielleiter".
    t = """[00:00:01] S03: Hallo, ich bin Tim und spiele heute den Korgo.
[00:00:12] S02: Ich bin Anna, meine Figur ist die Schützin.
[00:00:25] S01: So, dann fangen wir an.
[00:00:30] S01: Ein langer Satz vom Spielleiter, der viel erzählt und alles beschreibt, was passiert.
[00:00:50] S00: Ich schaue mich um und rede ziemlich viel, viel mehr als alle anderen hier am Tisch zusammen, wirklich sehr viel.
"""
    meta = {"personen": PERSONEN, "ereignisse": [
        {"t": 0, "art": "stimme", "figur": "Korgo"}, {"t": 11000, "art": "stimme", "figur": "Tessa"},
        {"t": 24000, "art": "stimme", "figur": "Spielleiter"}]}
    erg = A.sprecher_raten(t, meta)
    assert erg["S03"] == "Korgo (Tim)" and erg["S02"] == "Tessa (Anna)"
    assert erg["S01"] == A.SPIELLEITER and "S00" not in erg   # Vielredner ist NICHT der SL


def test_stimm_anmeldung_nur_bei_klarer_mehrheit():
    t = """[00:00:01] S03: Hallo ich bin Tim.
[00:00:03] S04: Und ich red dazwischen.
"""
    meta = {"personen": PERSONEN, "ereignisse": [{"t": 0, "art": "stimme", "figur": "Korgo"}]}
    assert "Korgo (Tim)" not in A.sprecher_raten(t, meta).values()


def test_stimme_nur_waehrend_aufnahme(tmp_path):
    a = A.Aufnahmen(tmp_path)
    assert not a.stimme("Korgo")
    meta = a.starten("audio/webm")
    assert a.stimme("Korgo") and a.status()["aktiv"]["stimmen"] == ["Korgo"]
    a.stoppen()
    assert any(e["art"] == "stimme" for e in a._meta(meta["name"])["ereignisse"])


def test_anreden_unter_spielern_zaehlt_nicht():
    t = """[00:00:00] S00: Ein langer Satz vom Spielleiter, der viel erzählt und alles beschreibt, was passiert.
[00:00:10] S01: Tessa, hilf mir! Tessa, schnell!
"""
    assert A.sprecher_raten(t, {"personen": PERSONEN}) == {"S00": A.SPIELLEITER}


def test_automatisch_nur_wenn_noch_keiner_zugeordnet_hat(tmp_path):
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"x")
    a.aktiv["personen"] = dict(PERSONEN)
    a.stoppen()
    (tmp_path / f"{meta['name']}-transkript.txt").write_text(TISCH, encoding="utf-8")
    assert a.sprecher_automatisch(meta["name"])
    d = a.sprecher(meta["name"], "genau")
    assert d["automatisch"] and d["namen"] == {"S00": A.SPIELLEITER, "S01": "Korgo (Tim)"}
    assert "automatisch zugeordnet" in a.prompt_aus(meta["name"])
    a.sprecher_benennen(meta["name"], "genau", {"S01": "Tessa (Anna)"})
    assert not a.sprecher(meta["name"], "genau")["automatisch"]
    assert not a.sprecher_automatisch(meta["name"])        # SL hat entschieden
    assert "automatisch zugeordnet" not in a.prompt_aus(meta["name"])


def test_im_charakter_hilft_anrede_und_zug():
    # Kalle: im Spiel heißt es „ich gehe da hin", nicht „Korgo geht".
    t = """[00:00:00] S00: Der Nebel lichtet sich, vor euch liegt die Ruine. Ein langer Satz vom Spielleiter, der erzählt.
[00:00:10] S01: Ich gehe zur Tür und horche.
[00:00:15] S02: Korgo, warte! Da ist eine Falle.
[00:00:18] S01: Ich bleibe stehen und schaue nach unten.
[00:00:21] S00: Korgo, was siehst du?
[00:00:23] S01: Einen dünnen Draht über der Schwelle.
[00:00:25] S00: Noch ein langer Satz vom Spielleiter, damit er sicher am meisten redet und erzählt.
[00:00:40] S02: Ich lege einen Pfeil auf und ziele auf den Schatten.
"""
    meta = {"personen": PERSONEN, "ereignisse": [
        {"t": 38000, "art": "zug", "figur": "Tessa"}, {"t": 50000, "art": "zug", "figur": None}]}
    erg = A.sprecher_raten(t, meta)
    assert erg.get("S01") == "Korgo (Tim)"              # zweimal angesprochen, hat geantwortet
    assert "S02" not in erg or erg["S02"] == "Tessa (Anna)"


def test_prompt_will_nacherzaehlung_auf_zwei_seiten():
    p = A.baue_prompt({"start": 0, "personen": PERSONEN}, "[00:00:01] S00: Hallo.")
    assert "höchstens 2 DIN-A4-Seiten" in p
    assert "im Charakter" in p and "spannende oder krasse Momente" in p


def test_pause_bleibt_eine_aufnahme_und_zeiten_ohne_pause(fresh_game, tmp_path, monkeypatch):
    # ⏸/▶ (07.11.2026): eine Datei, eine Mitschrift. Die Pause fehlt im Ton,
    # also dürfen Marken danach nicht um die Pausenlänge zu spät liegen.
    uhr = [1_000_000]
    monkeypatch.setattr(A, "now_ms", lambda: uhr[0])
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm", fresh_game)
    uhr[0] += 60_000
    a.stueck(meta["name"], b"a")
    assert a.pause(True) and a.status()["aktiv"]["pausiert"]
    assert not a.marke("in der Pause")            # Merken geht in der Pause nicht
    uhr[0] += 25 * 60_000                         # 25 min Pizza
    assert a.pause(True)                          # doppelt drücken schadet nicht
    assert a.pause(False) and not a.status()["aktiv"]["pausiert"]
    uhr[0] += 30_000
    assert a.marke("nach der Pause")
    a.stueck(meta["name"], b"b")
    fertig = a.stoppen(fresh_game)
    assert a.audio_pfad(meta["name"]).read_bytes() == b"ab"
    assert [x["name"] for x in a.liste()] == [meta["name"]]
    marke = [e for e in fertig["ereignisse"] if e.get("art") == "marke"]
    assert marke == [{"t": 90_000, "art": "marke", "text": "nach der Pause"}]
    assert fertig["dauerMs"] == 90_000
    p = a.prompt(meta["name"], "[00:00:01] S00: Hallo.")
    assert "PAUSEN" in p and "- bei 00:01:00 (25 min)" in p


def test_beenden_in_der_pause_schliesst_sie(tmp_path, monkeypatch):
    uhr = [1_000_000]
    monkeypatch.setattr(A, "now_ms", lambda: uhr[0])
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    uhr[0] += 10_000
    a.stueck(meta["name"], b"a")
    a.pause(True)
    uhr[0] += 600_000
    fertig = a.stoppen()
    assert fertig["pausen"][-1][1] is not None
    assert fertig["dauerMs"] == 10_000
    assert not a.pause(False)                      # nichts mehr aktiv


def test_ohne_pause_wie_bisher(tmp_path):
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"a")
    assert "PAUSEN" not in a.prompt(meta["name"], "[00:00:01] S00: Hallo.")


# --- Vorstellungsrunde / feste Plätze (Kalle 23.11.2026) ----------------------------

def test_feste_plaetze_nur_wenn_alle_vorgestellt(tmp_path):
    a = A.Aufnahmen(tmp_path)
    a._profile_schreiben({A.SPIELLEITER: {"v": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], "n": 1},
                          "Korgo": {"v": [0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], "n": 1}})
    meta = a.starten("audio/webm")
    a.aktiv["personen"] = {"Korgo": "Tim", "Tessa": "Anna"}
    # Tessa hat keine Stimme -> frei sortieren (sonst landete sie stumm bei Korgo).
    plaetze, _ = a.feste_plaetze(meta["name"])
    assert plaetze is None
    # Heute vorgestellt (auch ein Gast) -> feste Plätze.
    a.stimme("Tessa")
    a.stimme("Gast Lena")
    a.stimme("Vertippt")
    st = [e for e in a.aktiv["ereignisse"] if e["art"] == "stimme"]
    st[1]["t"], st[2]["t"] = st[0]["t"] + 15_000, st[0]["t"] + 30_000
    st.append({"t": st[2]["t"] + 1000, "art": "stimme", "figur": "Korgo"})
    a.aktiv["ereignisse"].append(st[-1])
    plaetze, anm = a.feste_plaetze(meta["name"])
    assert list(plaetze) == [A.SPIELLEITER, "Korgo", "Tessa", "Gast Lena"]
    assert plaetze["Korgo"][1] == 1.0 and plaetze["Tessa"] is None
    # „Vertippt" nach 1 s überschrieben -> kein Platz, keine Vorstellung.
    assert [w for _, _, w in anm] == ["Tessa", "Gast Lena", "Korgo"]
    assert anm[0][1] - anm[0][0] == 15


def test_feste_namen_kommen_ohne_raten_in_den_prompt(tmp_path):
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"x")
    a.aktiv["personen"] = dict(PERSONEN)
    a.stoppen()
    (tmp_path / f"{meta['name']}-transkript.txt").write_text(TISCH, encoding="utf-8")
    assert a.sprecher_fest(meta["name"], {"S00": A.SPIELLEITER, "S01": "Mira", "S02": "Gast Lena"})
    d = a.sprecher(meta["name"], "genau")
    assert d["namen"] == {"S00": A.SPIELLEITER, "S01": "Mira (Jo)", "S02": "Gast Lena"}
    assert d["fest"] and "nach der Stimme zugeordnet" in a.prompt_aus(meta["name"])
    assert "Mira (Jo)" in a.prompt_aus(meta["name"])
    assert not a.sprecher_automatisch(meta["name"])     # steht schon fest


# --- Mehrere Tondateien je Abend (Kalle 28.11.2026: Datei sonst zu groß) ---------

def test_teile_landen_in_eigenen_dateien(tmp_path, monkeypatch):
    uhr = [1_000_000]
    monkeypatch.setattr(A, "now_ms", lambda: uhr[0])
    a = A.Aufnahmen(tmp_path / "aufnahmen")
    meta = a.starten("audio/webm")
    name = meta["name"]
    assert a.stueck(name, b"aa", 1)
    uhr[0] += 60_000
    assert a.stueck(name, b"bb", 1)
    assert not a.stueck(name, b"x", 3)                 # Lücke: Teil 2 fehlt noch
    assert a.stueck(name, b"cc", 2)                    # neuer Teil ab 1 min Ton
    assert a.stueck(name, b"b", 1)                     # spätes Stück des alten Teils
    uhr[0] += 30_000
    assert a.stueck(name, b"dd", 2)
    pfade = a.audio_pfade(name)
    assert [p.name for p in pfade] == [f"{name}.webm", f"{name}.t2.webm"]
    assert [p.read_bytes() for p in pfade] == [b"aabbb", b"ccdd"]
    a.stoppen()
    z = a.liste()[0]
    assert z["bytes"] == 9
    assert [(t["nr"], t["dauerMs"]) for t in z["teile"]] == [(1, 60_000), (2, 30_000)]
    assert a.loeschen(name)
    assert not list((tmp_path / "aufnahmen").iterdir())


def test_ein_teil_zeigt_keine_teile_liste(tmp_path):
    a = A.Aufnahmen(tmp_path / "aufnahmen")
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"abc")
    a.stoppen()
    assert a.liste()[0]["teile"] == []


def test_alte_aufnahme_ohne_teile_bleibt_lesbar(tmp_path):
    a = A.Aufnahmen(tmp_path / "aufnahmen")
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"abc")
    a.stoppen()
    # So sah eine Aufnahme vor 2.0.28 aus: keine „teile" in der .json.
    import json
    p = tmp_path / "aufnahmen" / f"{meta['name']}.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    m.pop("teile")
    p.write_text(json.dumps(m), encoding="utf-8")
    assert [x.name for x in a.audio_pfade(meta["name"])] == [f"{meta['name']}.webm"]
    assert a.liste()[0]["bytes"] == 3


def test_weiter_nach_neuladen_bleibt_derselbe_abend(tmp_path, monkeypatch):
    uhr = [1_000_000]
    monkeypatch.setattr(A, "now_ms", lambda: uhr[0])
    a = A.Aufnahmen(tmp_path / "aufnahmen")
    meta = a.starten("audio/webm")
    name = meta["name"]
    uhr[0] += 60_000
    a.stueck(name, b"aa", 1)
    uhr[0] += 120_000                                  # Seite neu geladen, 2 min nichts
    weiter = a.starten("audio/webm", weiter=True)
    assert weiter["name"] == name and a.aktiv["name"] == name
    assert a.aktiv["pausen"] == [[1_060_000, 1_180_000]]
    uhr[0] += 10_000
    assert a.stueck(name, b"bb", 2)
    assert a.aktiv["dauerMs"] == 70_000                # Lücke zählt nicht
    a.stoppen()
    assert len(a.liste()) == 1 and len(a.audio_pfade(name)) == 2


def test_ton_laden_legt_teile_hintereinander(tmp_path):
    import wave
    import pytest
    pytest.importorskip("av")
    np = pytest.importorskip("numpy")
    from server import sprache as SP
    pfade = []
    for i, sek in enumerate((1, 2)):
        p = tmp_path / f"t{i}.wav"
        with wave.open(str(p), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes((np.ones(16000 * sek) * 1000).astype("<i2").tobytes())
        pfade.append(p)
    ton = SP.ton_laden(pfade, aufbereiten=False)
    assert abs(len(ton) - 48000) < 200


def test_prompt_verbietet_vorspann():
    # Kalle 28.11.2026: kein „Die erste Sprachdatei ist verarbeitet …" vor dem Logbuch.
    p = A.baue_prompt({"start": 0}, "[00:00:01] S00: Hallo.")
    assert "Kein Vorspann" in p and "beginnend mit der Titelzeile" in p


def test_prompt_hoerfehler_erschliessen_nichts_erfinden():
    """Kalle 28.11.2026: das Mikro versteht am Tisch nicht alles. Der Prompt
    sagt Claude, wie es damit umgeht: Hörfehler über Klang/Zusammenhang
    auflösen, Unklares weglassen, Sprecher nur als Hinweis, Geld der Runde."""
    p = A.baue_prompt({"start": 0}, "[00:00:01] S00: Hallo.")
    assert "roten Faden" in p and "Nichts erfinden" in p and "weglassen" in p
    assert "Funken, Splitter, Dreher, Schicksal, Fater" in p
    p = A.baue_prompt({"start": 0, "sprecherAuto": True, "sprecherFest": True}, "[00:00:01] S00: Hallo.",
                      sprecher={"S00": A.SPIELLEITER})
    assert "nur ein Hinweis" in p and "Spielleiter:" in p


def test_prompt_begriffe_aus_app_und_notizen(fresh_game):
    from server import namen as N
    g = fresh_game
    g.gruppen_notizen = [{"id": "a", "text": "Kapitän Mara\nhandelt mit Wolkenperlen", "thema": "Leute"},
                         {"id": "b", "text": "Hafen ist laut", "thema": ""}]
    g.roster = [{"id": "r1", "name": "Korgo", "notizen": [
        {"id": "c", "text": "Vexmoor", "thema": "Orte", "felder": [["Exportschlager", "Glutharz"]]}]}]
    b = N.prompt_begriffe(g, ["Sturmvogel", "korgo"])
    assert b[:2] == ["Sturmvogel", "korgo"]          # eigene Liste zuerst, doppelt nur einmal
    assert "Korgo" not in b
    for name in ("Kapitän Mara", "Vexmoor", "Glutharz"):
        assert name in b
    assert "Hafen ist laut" not in b and "Hafen" not in b


def test_fuellwort_im_figurennamen_zaehlt_nicht():
    # „Razgar von Jendrichingen": wer „von" sagt, ist nicht Razgar. Vorher
    # bekam S01 hier Razgars Namen, obwohl S02 sich als Razgar ansagt.
    t = """[00:00:00] S00: Ein langer Satz vom Spielleiter, der viel erzählt und alles beschreibt, was passiert, sehr viel.
[00:00:10] S01: Von hier aus sehe ich den Turm. Ein Stück von dem Brot nehme ich mit. Von oben kommt was.
[00:00:20] S02: Razgar zieht das Schwert.
"""
    personen = {"Flix": "", "Korgo": "", "Naxor": "", "Svarnok": "", "Razgar von Jendrichingen": ""}
    assert A.sprecher_raten(t, {"personen": personen}) == {
        "S00": A.SPIELLEITER, "S02": "Razgar von Jendrichingen"}


def test_prompt_auftrag_steht_auch_nach_dem_transkript():
    # Gemini hält sich bei langem Text an das, was am Ende steht.
    p = A.baue_prompt({"start": 0, "personen": PERSONEN}, "[00:00:01] S00: Hallo.")
    nach = p.split(">>>")[-1]
    assert "AUFTRAG" in nach and "# Titel" in nach and "Nur das Logbuch" in nach
    assert "[cite" in p   # Zitiermarken ausdrücklich verboten
    assert "<" + "transcript" not in p.lower()   # keine Claude-XML-Tags


def test_protokoll_ohne_gemini_marken_und_codeblock():
    from server.game import protokoll_saeubern
    roh = "```markdown\n# Sturm über Krauzern\n\n[cite_start]Die Gruppe floh.[cite: 12] Weiter.[cite: 3, 4]\n```"
    assert protokoll_saeubern(roh) == "# Sturm über Krauzern\n\nDie Gruppe floh. Weiter."


# --- Hallo-Runde (Kalle 04.12.2026) --------------------------------------------------

def test_hallo_uhr_schliesst_das_fenster_mit_winkel(tmp_path):
    a = A.Aufnahmen(tmp_path)
    assert not a.stimme_ende(90)
    meta = a.starten("audio/webm")
    assert not a.stimme_ende(90)          # niemand angemeldet
    a.stimme("Korgo")
    st = a.aktiv["ereignisse"][-1]
    assert a.stimme_ende(123.4)
    assert not a.stimme_ende(10)          # zweimal Ende zählt nicht
    assert st["winkel"] == 123.4 and st["bis"] >= st["t"]
    hallo = a.status()["aktiv"]["hallo"]
    assert hallo == {"Korgo": {"winkel": 123.4, "fertig": True}}
    # Fenster endet an der Uhr (+ Nachlauf), nicht erst nach 20 s.
    st["t"], st["bis"] = 10_000, 16_000
    a.stimme("Tessa")
    a.aktiv["ereignisse"][-1]["t"] = 40_000
    assert A.stimm_fenster(a.aktiv)[0] == (10.0, 16.5, "Korgo", 123.4)
    assert A.stimm_fenster(a.aktiv)[1][:2] == (40.0, 60.0)
    a.stoppen()
    assert a._meta(meta["name"])["ereignisse"][0]["bis"] == 16_000


def test_hallo_ohne_kapseln_kein_winkel(tmp_path):
    a = A.Aufnahmen(tmp_path)
    a.starten("audio/webm")
    a.stimme("Korgo")
    assert a.stimme_ende(None) and "winkel" not in a.aktiv["ereignisse"][-1]
    assert a.status()["aktiv"]["hallo"]["Korgo"] == {"winkel": None, "fertig": True}


def test_unterbrochene_aufnahme_wird_beim_start_abgeschlossen(tmp_path):
    # Nachttest 08.12.2026: App mitten in der Aufnahme neu gestartet - die
    # Aufnahme blieb „offen" und bekam nie ihre genaue Mitschrift.
    import os
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm;codecs=opus")
    a.stueck(meta["name"], b"abc")
    a.pause(True)                                    # in der Pause abgestürzt
    ende = meta["start"] + 60000
    os.utime(a.audio_pfad(meta["name"]), (ende / 1000, ende / 1000))
    fertig = a.starten("audio/webm")                 # zweite, sauber beendet
    a.stueck(fertig["name"], b"x")
    a.stoppen()
    (tmp_path / f"{fertig['name']}-transkript.txt").write_text("schon da")

    neu = A.Aufnahmen(tmp_path)                      # = Programmstart
    m = neu._meta_lesen(meta["name"])
    m["ende"] = None                                 # wie nach dem Absturz
    neu._meta_schreiben(m)
    assert neu.unterbrochene_abschliessen() == [meta["name"]]
    m = neu._meta_lesen(meta["name"])
    assert m["ende"] and m["pausen"][-1][1] is not None
    # Ohne Mitschrift bleibt sie auf der Liste (Server kann vor dem Ende der
    # Rechnung wieder ausgehen), mit Mitschrift nicht mehr.
    assert neu.unterbrochene_abschliessen() == [meta["name"]]
    (tmp_path / f"{meta['name']}-transkript.txt").write_text("da")
    assert neu.unterbrochene_abschliessen() == []


def test_sauber_beendet_ohne_mitschrift_wird_nachgeholt_aber_nur_junge(tmp_path):
    # Nachtlauf 30.12.2026: ■ Beenden, Server 1 s später weg -> nie Mitschrift.
    a = A.Aufnahmen(tmp_path)
    jung = a.starten("audio/webm")
    a.stueck(jung["name"], b"x")
    a.stoppen()
    alt = a.starten("audio/webm")
    a.stueck(alt["name"], b"x")
    a.stoppen()
    m = a._meta_lesen(alt["name"])
    m["ende"] = A.now_ms() - 5 * 86400 * 1000        # vor 5 Tagen
    a._meta_schreiben(m)
    assert A.Aufnahmen(tmp_path).unterbrochene_abschliessen() == [jung["name"]]


def test_unterbrochene_nachholen_startet_mitschrift(tmp_path, monkeypatch):
    from server import sprache as S
    a = A.Aufnahmen(tmp_path)
    meta = a.starten("audio/webm")
    a.stueck(meta["name"], b"abc")
    m = a._meta_lesen(meta["name"])
    a.aktiv = None                                   # Absturz
    sp = S.Sprache(tmp_path / "modelle", A.Aufnahmen(tmp_path))
    gerufen = []
    monkeypatch.setattr(sp, "nach_aufnahme", gerufen.append)
    sp.unterbrochene_nachholen()
    assert gerufen == [m["name"]]
