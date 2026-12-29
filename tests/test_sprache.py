"""Spracherkennung: Logik ohne Modelle (Zusammenlegen, Zerteilen, Sprecher,
Wörter verteilen, Rückstau) und die Verwaltung im Server. Die Modelle selbst
(~540 MB) laufen hier nicht."""
import threading
from pathlib import Path

import pytest

from server import aufnahme as A
from server import sprache as SP


def test_halbsaetze_desselben_sprechers_werden_ein_beitrag():
    roh = [SP.Abschnitt(0, 2, 1), SP.Abschnitt(2.5, 4, 1), SP.Abschnitt(4.2, 6, 0), SP.Abschnitt(8, 9, 0)]
    erg = SP.zusammenlegen(roh)
    assert [(a.start, a.ende, a.sprecher) for a in erg] == [(0, 4, 1), (4.2, 6, 0), (8, 9, 0)]


def test_lange_beitraege_werden_zerteilt():
    stuecke = SP.zerteilen(SP.Abschnitt(0, 70, 0))
    assert all(e - s <= SP.MAX_STUECK_S + 2 for s, e in stuecke)
    assert stuecke[0][0] == 0 and stuecke[-1][1] == 70
    # Kein Fetzen am Ende: Rest unter 2 s kommt ans letzte Stück.
    assert SP.zerteilen(SP.Abschnitt(0, 29, 0)) == [(0, 29)]


def test_wer_am_meisten_redet_ist_s00_und_passt_zum_prompt():
    ab = [SP.Abschnitt(0, 5, 7, "Hallo"), SP.Abschnitt(5, 60, 3, "Ihr seht ein Schiff."),
          SP.Abschnitt(60, 61, 7, "")]
    text = SP.transkript_text(ab)
    assert text.splitlines() == ["[00:00:00] S01: Hallo", "[00:00:05] S00: Ihr seht ein Schiff."]
    assert A.transkript_text(text) == text.strip()


def test_floskeln_aus_stille_fliegen_raus():
    assert SP.text_sauber("Untertitel im Auftrag des ZDF") == ""
    assert SP.text_sauber("  Ich  ziehe   meine Axt. ") == "Ich ziehe meine Axt."


def test_woerter_gehen_an_den_der_gerade_redet():
    tokens = [" Ich", " zie", "he", " die", " Axt", ".", " Ka", "um", " be", "rührt"]
    zeiten = [0.0, 0.3, 0.5, 0.7, 0.9, 1.1, 2.0, 2.2, 2.4, 2.6]
    teile = [(0.0, 1.5, 1), (1.9, 3.0, 0)]
    assert SP.woerter_verteilen(tokens, zeiten, teile) == [
        (0.0, 1, "Ich ziehe die Axt."), (2.0, 0, "Kaum berührt")]
    # In der Atempause zählt der nächste Sprecher, kein Wort wird zerschnitten.
    assert SP.sprecher_um(1.6, teile) == 1 and SP.sprecher_um(1.85, teile) == 0


def test_rueckstau_verwirft_aelteste_stuecke():
    warte = [(i * 10.0, [0.0] * (10 * SP.SR)) for i in range(9)]   # 90 s Sprache
    assert SP.rueckstau_kuerzen(warte, max_s=60) == 3
    assert warte[0][0] == 30.0


def test_stimmen_werden_wiedererkannt():
    np = pytest.importorskip("numpy")
    st = SP.Stimmen(max_personen=2)
    a, b, c = np.eye(3)[0], np.eye(3)[1], np.eye(3)[2]
    assert st.zuordnen(a, 5) == 0
    assert st.zuordnen(b, 5) == 1
    assert st.zuordnen(a * 0.9 + b * 0.1, 3) == 0
    st.zuordnen(c, 0.4)                  # Fetzen: nie ein neuer Sprecher
    assert st.zuordnen(c, 5) in (0, 1)   # Tisch voll: nächstliegender statt neuer
    assert len(st.summen) == 2


def test_mitlesen_wartet_am_ende_bis_die_aufnahme_vorbei_ist(tmp_path):
    pfad = tmp_path / "a.webm"
    pfad.write_bytes(b"abc")
    laeuft = {"ja": True}
    m = SP.Mitlesen(pfad, lambda: laeuft["ja"], threading.Event())
    assert m.read(10) == b"abc"

    def spaeter():
        with open(pfad, "ab") as f:
            f.write(b"def")
        laeuft["ja"] = False
    threading.Timer(0.2, spaeter).start()
    assert m.read(10) == b"def"          # hat gewartet statt aufzuhören
    assert m.read(10) == b""             # Aufnahme vorbei -> Ende
    m.close()


def test_verwaltung_ohne_modelle(tmp_path):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    sp = SP.Sprache(tmp_path / "modelle", auf)
    st = sp.status()
    assert not st["bereit"] and st["groesseMb"] > 400
    assert st["liveAn"] is False                     # Standard: live aus (1.5.30)
    meta = auf.starten("audio/webm")
    auf.stueck(meta["name"], b"x")
    sp.aufnahme_laeuft()                             # ohne Modelle: nichts
    assert sp.live is None
    auf.stoppen()
    assert not sp.genau(meta["name"])
    sp.einstellen(live=True, personen=5)
    neu = SP.Sprache(tmp_path / "modelle", auf)      # nach Neustart noch da
    assert neu.status()["liveAn"] is True and neu.status()["personen"] == 5
    sp.einstellen(personen=99)
    assert sp.status()["personen"] == 12


def test_genau_nur_einer_und_nicht_die_laufende(tmp_path, monkeypatch):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    sp = SP.Sprache(tmp_path / "modelle", auf)
    monkeypatch.setattr(sp, "bereit", lambda: True)
    gestartet = threading.Event()
    weiter = threading.Event()

    def falsch_transkribieren(pfad, modelle, personen, melden, stopp, namen=(), **_):
        melden(0.5, "Text erkennen")
        gestartet.set()
        weiter.wait(2)
        return "[00:00:01] S00: Ihr seht ein Schiff.\n"
    monkeypatch.setattr(SP, "transkribieren", falsch_transkribieren)
    alt = auf.starten("audio/webm")
    auf.stueck(alt["name"], b"x")
    neu = auf.starten("audio/webm")                  # beendet „alt"
    auf.stueck(neu["name"], b"y")
    assert not sp.genau(neu["name"])                 # läuft noch
    assert sp.genau(alt["name"]) and sp.job is None  # wartet aufs Ende der Aufnahme
    assert sp.status()["warten"] == [alt["name"]]
    auf.stoppen()
    sp._naechste()
    assert gestartet.wait(2)
    assert sp.status()["job"]["anteil"] == 0.5
    assert not sp.genau(alt["name"])                 # einer nach dem anderen
    weiter.set()
    for _ in range(50):
        if sp.job is None:
            break
        threading.Event().wait(0.05)
    assert sp.job is None
    assert "Ihr seht ein Schiff." in auf.prompt_aus(alt["name"], "genau")


def test_genau_verliert_nichts_was_die_sprechertrennung_uebersieht():
    # Stück 10–14 s, die Sprechertrennung kennt nur 10–11 s (Sprecher 2) und
    # weit weg 30–40 s (Sprecher 1). Alles kommt an, Rest beim Nächsten.
    teile = [(10.0, 11.0, 2), (30.0, 40.0, 1)]
    erg = SP.stueck_zuordnen(10.0, 14.0, [" Ich", " ziehe", " meine", " Axt"], [0.1, 0.5, 2.0, 2.5], teile)
    assert " ".join(a.text for a in erg) == "Ich ziehe meine Axt"
    assert {a.sprecher for a in erg} == {2}
    # Ganz ohne Treffer im Stück: der zeitlich nächste.
    erg = SP.stueck_zuordnen(25.0, 28.0, [" Hallo"], [0.2], teile)
    assert erg[0].sprecher == 1 and erg[0].text == "Hallo"


def test_beitraege_mit_text_zusammenlegen():
    A_ = SP.Abschnitt
    erg = SP.beitraege([A_(0, 2, 0, "Ihr seht"), A_(2.5, 4, 0, "ein Schiff."), A_(4.2, 5, 1, "Wo?"), A_(5, 5, 1, "")])
    assert [(a.sprecher, a.text) for a in erg] == [(0, "Ihr seht ein Schiff."), (1, "Wo?")]


def test_englischer_unsinn_aus_rauschen_fliegt_raus():
    for t in ("How do you", "I love it. I've been doing it.", "Yeah."):
        assert SP.text_sauber(t) == ""
    for t in ("Ich habe einen Joker!", "Okay, so machen wir das.", "Was hat er in der Hand?"):
        assert SP.text_sauber(t) == t


def test_begriffe_lesen():
    assert SP.begriffe_lesen("Vexmoor, Krauzern\nSturmvogel;  Kapitän   Branok \nvexmoor\nx") == \
        ["Vexmoor", "Krauzern", "Sturmvogel", "Kapitän Branok"]


def test_begriffe_und_personen_aus_app(tmp_path):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    sp = SP.Sprache(tmp_path / "modelle", auf)
    sp.einstellen(begriffe="Vexmoor\nKrauzern")
    assert SP.Sprache(tmp_path / "modelle", auf).status()["begriffe"] == ["Vexmoor", "Krauzern"]
    sp.personen_quelle = lambda: 5
    assert sp.personen_fuer() == 5 and sp.status()["personenApp"] == 5
    meta = auf.starten("audio/webm")
    meta["personen"] = {"Korgo": "Tim", "Tessa": "Anna", "Mira": "Anna"}   # Anna spielt zwei
    assert sp.personen_fuer(meta["name"]) == 3                             # Tim, Anna + SL
    sp.einstellen(personen=6)
    assert sp.personen_fuer(meta["name"]) == 6                             # eingestellt gewinnt
    assert sp.status()["personenApp"] == 0


def test_hochpass_nimmt_brummen_und_laesst_sprache():
    np = pytest.importorskip("numpy")
    pytest.importorskip("av")
    t = np.arange(SP.SR * 2) / SP.SR
    brumm = SP.hochpass((0.3 * np.sin(2 * np.pi * 50 * t)).astype(np.float32))
    stimme = SP.hochpass((0.3 * np.sin(2 * np.pi * 400 * t)).astype(np.float32))
    assert len(brumm) == len(t)
    assert np.abs(brumm[SP.SR:]).max() < 0.1           # 50 Hz deutlich leiser
    assert np.abs(stimme[SP.SR:]).max() > 0.27         # 400 Hz bleibt


def test_verschmelzen_canary_text_parakeet_zeiten_und_namen():
    from server.namen import Namenskorrektur
    para = [(0.0, "Kogo"), (0.4, "stellt"), (0.8, "sich"), (1.1, "an"), (1.3, "den"), (1.5, "Buch.")]
    # Canary verschluckt den Namen am Anfang, hört aber „Bug" richtig.
    erg = SP.verschmelzen("stellt sich an den Bug.", para, 2.0, Namenskorrektur(["Korgo"]))
    assert " ".join(w for _, w in erg) == "Kogo stellt sich an den Bug."
    assert [t for t, _ in erg] == [0.0, 0.4, 0.8, 1.1, 1.3, 1.5]
    # Canary hört den Namen falsch, Parakeet fast richtig -> Name gewinnt.
    erg = SP.verschmelzen("Korku zieht die Axt.", [(0.0, "Kogo"), (0.5, "zieht"), (0.8, "die"), (1.0, "Axt.")],
                          1.5, Namenskorrektur(["Korgo"]))
    assert " ".join(w for _, w in erg) == "Korgo zieht die Axt."
    # Extrawort nur bei Canary: Zeit vom Vorgänger.
    erg = SP.verschmelzen("Ein Kreischen aus dem Nebel", [(0.0, "Kreischen"), (0.6, "aus"), (0.8, "Nebel")], 1.5)
    assert [w for _, w in erg] == ["Ein", "Kreischen", "aus", "dem", "Nebel"]
    assert erg[3][0] == 0.6
    assert SP.satzzeichen("Felsen , der im Nebel .") == "Felsen, der im Nebel."


def test_ohne_canary_bleibt_alles_bereit(tmp_path):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    m = tmp_path / "modelle"
    for n in SP.PFLICHT:
        (m / SP.MODELLE[n][1]).mkdir(parents=True)
    sp = SP.Sprache(m, auf)
    if not SP.pakete_da():
        pytest.skip("ohne sherpa-onnx")
    st = sp.status()
    gross = SP.canary_gross.GROESSE_MB if SP.canary_gross.fehlt(m) else 0     # onnx-asr da: der große kommt dazu
    assert st["bereit"] and st["genauerFehlt"] and st["groesseMb"] == SP.MODELLE["genau"][2] + SP.MODELLE["stimme_genau"][2] + SP.MODELLE["stimme_genau2"][2] + gross


def test_muell_aus_dem_ersten_echten_test_fliegt_raus():
    # Zeilen aus Kalles Transkript vom 31.10. (1.5.28, normales Gespräch).
    assert SP.text_sauber("T S F") == ""
    assert SP.text_sauber("T S F T T T S F T T S F Yeah, that's all I just king to T S F T S F") == ""
    assert SP.text_sauber("It's a T S F") == ""
    assert SP.text_sauber("100000000000000000000") == ""
    assert SP.text_sauber("T S F T O M I S Ich halte das bestimmt, lass uns gehen.") == \
        "Ich halte das bestimmt, lass uns gehen."
    assert SP.text_sauber("Ah ja. T S F") == "Ah ja."
    assert SP.text_sauber("Ja,,, Tatsächlich,,, dann") == "Ja, Tatsächlich, dann"
    assert SP.text_sauber("Ich bin in Ordnung, I think.") == "Ich bin in Ordnung,"
    assert SP.text_sauber("Gut gut gut gut gut.") == "Gut."
    for t in ("Okay, so machen wir das.", "Ich habe 3 Karten und einen Joker!", "Er hat seine Bücher und Schiffe."):
        assert SP.text_sauber(t) == t


def test_canary_muell_fliegt_raus_echte_saetze_bleiben():
    assert SP.verschmelzen("T S F", [], 2.0) == []
    assert SP.verschmelzen("1000000000000000", [], 2.0) == []
    # Leise Sprache: Parakeet hört nichts, Canary einen echten Satz -> bleibt.
    assert [w for _, w in SP.verschmelzen("Können sie abwechseln?", [], 2.0)] == ["Können", "sie", "abwechseln?"]
    # Lange Strecke Müll nur bei Canary: raus. Echte Wörter: bleiben.
    para = [(0.0, "Ich"), (0.3, "ziehe"), (2.5, "Axt")]
    erg = SP.verschmelzen("Ich ziehe T S F T Axt", para, 3.0)
    assert [w for _, w in erg] == ["Ich", "ziehe", "Axt"]
    erg = SP.verschmelzen("Ich ziehe jetzt meine große Axt", para, 3.0)
    assert [w for _, w in erg] == ["Ich", "ziehe", "jetzt", "meine", "große", "Axt"]
    erg = SP.verschmelzen("Ich ziehe die Axt", para, 3.0)
    assert [w for _, w in erg] == ["Ich", "ziehe", "die", "Axt"]


def test_kleine_sprecher_gehen_an_den_naechsten():
    A_ = SP.Abschnitt
    ab = [A_(0, 30, 0, "a"), A_(30, 31, 5, "Rascheln"), A_(31, 60, 1, "b"), A_(60, 61, 7, "Fetzen"), A_(61, 90, 0, "c")]
    erg = SP.kleine_sprecher_weg(ab)
    assert {a.sprecher for a in erg} == {0, 1}
    assert erg[1].sprecher in (0, 1) and erg[3].sprecher in (0, 1)


def test_kurze_englische_zeilen_fliegen_raus_deutsche_bleiben():
    # Aus dem Headset-Test mit Babygeschrei (31.10.)
    assert SP.text_sauber("It's fun.") == ""
    assert SP.text_sauber("The wrong closed") == ""
    assert SP.text_sauber("Ah ja.") == "Ah ja."
    assert SP.text_sauber("Cool, so geht das") == "Cool, so geht das"
    assert SP.text_sauber("Korgo greift an!") == "Korgo greift an!"
    assert SP.text_sauber("Wechselt man sie??") == "Wechselt man sie?"


def _warten_bis(bed, n=60):
    for _ in range(n):
        if bed():
            return True
        threading.Event().wait(0.05)
    return False


def test_nach_der_aufnahme_kommt_das_transkript_von_selbst(tmp_path, monkeypatch):
    # Kalle: „immer das beste Ergebnis" - kein Knopf nötig; zwei Aufnahmen
    # hintereinander werden nacheinander gerechnet, nicht gleichzeitig.
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    sp = SP.Sprache(tmp_path / "modelle", auf)
    monkeypatch.setattr(sp, "bereit", lambda: True)
    monkeypatch.setattr(SP, "pakete_da", lambda: True)
    monkeypatch.setattr(SP, "genau_komplett", lambda o: True)
    weiter = threading.Event()
    gerechnet = []

    def falsch_transkribieren(pfad, modelle, personen, melden, stopp, namen=(), **_):
        gerechnet.append(pfad[0].stem)
        weiter.wait(2)
        return "[00:00:01] S00: Ihr seht ein Schiff.\n"
    monkeypatch.setattr(SP, "transkribieren", falsch_transkribieren)
    a = auf.starten("audio/webm")
    auf.stueck(a["name"], b"x")
    auf.stoppen()
    sp.nach_aufnahme(a["name"])
    assert _warten_bis(lambda: gerechnet == [a["name"]])
    auf.aktiv = None
    b = dict(a, name=a["name"] + "-2")
    (auf.ordner / f"{b['name']}{a['endung']}").write_bytes(b"y")
    monkeypatch.setattr(auf, "audio_pfade", lambda n: [auf.ordner / f"{n}{a['endung']}"])
    sp.nach_aufnahme(b["name"])
    assert sp.status()["warten"] == [b["name"]]      # erst die erste fertig
    weiter.set()
    assert _warten_bis(lambda: sp.job is None and not sp.warten and len(gerechnet) == 2)
    assert gerechnet == [a["name"], b["name"]]


def test_ohne_genauer_modell_erst_laden_dann_rechnen(tmp_path, monkeypatch):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    sp = SP.Sprache(tmp_path / "modelle", auf)
    monkeypatch.setattr(sp, "bereit", lambda: True)
    monkeypatch.setattr(SP, "pakete_da", lambda: True)
    da = {"canary": False}
    monkeypatch.setattr(SP, "canary_da", lambda o: da["canary"])
    laden = threading.Event()

    def falsch_laden(ordner, fortschritt, stopp=None):
        laden.wait(2)
        da["canary"] = True
    monkeypatch.setattr(SP, "modelle_laden", falsch_laden)
    mit_canary = []

    def falsch_transkribieren(pfad, modelle, personen, melden, stopp, namen=(), **_):
        mit_canary.append(da["canary"])
        return "[00:00:01] S00: Hallo.\n"
    monkeypatch.setattr(SP, "transkribieren", falsch_transkribieren)
    a = auf.starten("audio/webm")
    auf.stueck(a["name"], b"x")
    auf.stoppen()
    sp.nach_aufnahme(a["name"])
    assert sp.laden and sp.job is None and sp.status()["warten"] == [a["name"]]
    laden.set()
    assert _warten_bis(lambda: mit_canary and sp.job is None)
    assert mit_canary == [True]


def test_genauer_wird_beim_start_nachgeholt(tmp_path, monkeypatch):
    sp = SP.Sprache(tmp_path / "modelle", A.Aufnahmen(tmp_path / "aufnahmen"))
    monkeypatch.setattr(sp, "bereit", lambda: True)
    monkeypatch.setattr(SP, "pakete_da", lambda: True)
    monkeypatch.setattr(SP, "canary_da", lambda o: False)
    monkeypatch.setattr(SP.canary_gross, "fehlt", lambda o: False)
    geholt = []
    monkeypatch.setattr(sp, "modelle_holen", lambda: geholt.append(1))
    sp.genauer_nachholen()
    assert geholt == [1]
    # Seit dem neuen Sortieren (15.11.2026) gehört auch das genauere
    # Stimm-Modell dazu: Canary allein reicht nicht mehr als „alles da".
    monkeypatch.setattr(SP, "canary_da", lambda o: True)
    sp.genauer_nachholen()
    assert geholt == [1, 1]
    (tmp_path / "modelle").mkdir(exist_ok=True)
    (tmp_path / "modelle" / SP.MODELLE["stimme_genau"][1]).write_bytes(b"x")
    sp.genauer_nachholen()
    assert geholt == [1, 1, 1]          # das zweite Stimm-Modell (seit 28.11.2026) fehlt noch
    (tmp_path / "modelle" / SP.MODELLE["stimme_genau2"][1]).write_bytes(b"x")
    sp.genauer_nachholen()
    assert geholt == [1, 1, 1]
    # Der große Canary (Zusatz) fehlt noch: auch der wird ohne Klick nachgeholt.
    monkeypatch.setattr(SP.canary_gross, "fehlt", lambda o: True)
    sp.genauer_nachholen()
    assert geholt == [1, 1, 1, 1]


def test_hoechstens_so_viele_sprecher_wie_leute():
    # SL + 5, der SL spricht NSCs mit verstellter Stimme: die NSC-Stimme
    # (wenig Redezeit) geht an den Nachbarn statt eine 7. Person zu werden.
    A_ = SP.Abschnitt
    ab = [A_(i * 20, i * 20 + 18, i, "x") for i in range(6)] + [A_(120, 128, 6, "NSC")]
    erg = SP.kleine_sprecher_weg(ab, hoechstens=6)
    assert {a.sprecher for a in erg} == set(range(6))
    assert erg[-1].sprecher == 5                      # zeitlich nächster
    assert len({a.sprecher for a in SP.kleine_sprecher_weg(
        [A_(i * 20, i * 20 + 18, i, "x") for i in range(7)])}) == 7   # ohne Grenze bleibt's


def test_obergrenze_aus_app_mit_platz_fuer_gaeste(tmp_path):
    sp = SP.Sprache(tmp_path / "modelle", A.Aufnahmen(tmp_path / "aufnahmen"))
    sp.personen_quelle = lambda: 6                    # SL + 5 laut App
    assert sp.hoechstens() == 8                       # + 2 Gäste
    sp.einstellen(personen=4)
    assert sp.hoechstens() == 4                       # selbst eingestellt: genau die
    sp.personen_quelle = lambda: 0
    sp.einstellen(personen=0)
    assert sp.hoechstens() == 0                       # unbekannt -> bis zu 8


def test_nachhoeren_findet_kurze_einwuerfe_im_falschen_block():
    # Testabend 04.11.: die Sprechertrennung gab 40 s am Stück Korgo (1),
    # mittendrin sagte der SL (0) „Du hast gewürfelt". Die Stimmabdrücke der
    # Fenster zeigen es - das Fenster geht an den SL.
    np = pytest.importorskip("numpy")
    sl, korgo = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    stuecke = [(0.0, 10.0), (11.0, 21.0), (22.0, 23.2), (24.0, 34.0)]
    fenster = SP.nach_fenster(stuecke)
    assert fenster[0] == (0.0, 1.5) and (22.0, 23.2) in fenster
    teile = [(0.0, 10.0, 0), (11.0, 34.0, 1)]
    vek = [sl if a < 10 or 22 <= a < 23.5 else korgo for a, b in fenster]
    neu = SP.nachschaerfen(fenster, vek, teile)
    assert SP.sprecher_um(22.5, neu) == 0
    assert SP.sprecher_um(15.0, neu) == 1 and SP.sprecher_um(30.0, neu) == 1
    assert SP.sprecher_um(5.0, neu) == 0


def test_nachhoeren_rest_sprecher_mit_bekannter_stimme_geht_auf():
    # S02 am Testabend war der SL: ähnliche Stimme, wenig Redezeit -> SL.
    # Eine leise Spielerin mit eigener Stimme bleibt dagegen eigene Person.
    np = pytest.importorskip("numpy")
    sl, korgo, mira = np.array([1.0, 0, 0, 0]), np.array([0, 1.0, 0, 0]), np.array([0, 0, 1.0, 0])
    fast_sl = np.array([0.9, 0.0, 0.0, 0.43]) / np.linalg.norm([0.9, 0.0, 0.0, 0.43])
    stuecke = [(0.0, 20.0), (21.0, 41.0), (42.0, 44.5), (45.0, 49.0)]
    fenster = SP.nach_fenster(stuecke)
    teile = [(0.0, 20.0, 0), (21.0, 41.0, 1), (42.0, 44.5, 2), (45.0, 49.0, 3)]

    def stimme(a):
        return sl if a < 20 else korgo if a < 41 else fast_sl if a < 44.6 else mira
    neu = SP.nachschaerfen(fenster, [stimme(a) for a, b in fenster], teile)
    assert SP.sprecher_um(43.0, neu) == 0
    assert SP.sprecher_um(46.0, neu) == 3


def test_nachhoeren_ohne_sprechertrennung_bleibt_alles():
    assert SP.nachschaerfen([], [], [(0, 1, 0)]) == [(0, 1, 0)]
    assert SP.nachschaerfen([(0, 1.5)], [[1.0, 0.0]], []) == []


# --- Sprecher sortieren (15.11.2026) ---------------------------------------------------

def _stimmen(np, n_leute, je, rauschen, seed=1, dim=32):
    """Fenster-Abdrücke: je Person eine Richtung im Raum + Rauschen."""
    rng = np.random.default_rng(seed)
    mitten = rng.normal(size=(n_leute, dim))
    v, wer = [], []
    for i, n in enumerate(je):
        x = mitten[i] + rauschen * rng.normal(size=(n, dim))
        v.append(x / np.linalg.norm(x, axis=1, keepdims=True))
        wer += [i] * n
    reihenfolge = rng.permutation(len(wer))
    return np.vstack(v)[reihenfolge], np.array(wer)[reihenfolge]


def _richtig(np, lab, wer):
    """Anteil Fenster beim richtigen Sprecher (jede Gruppe = ihre häufigste Person)."""
    lab = np.array(lab)
    return sum(np.bincount(wer[lab == g]).max() for g in set(lab.tolist())) / len(wer)


def test_sortieren_findet_die_leute_ohne_dass_man_die_zahl_sagt():
    # SL redet am meisten, eine Spielerin nur ein paar Sätze - die Zahl der
    # Gruppen kommt aus den Daten (Kalle will nichts einstellen müssen).
    np = pytest.importorskip("numpy")
    v, wer = _stimmen(np, 6, [240, 60, 50, 40, 40, 20], 0.35)
    lab = SP.sortieren(v)
    assert len(set(lab)) == 6
    assert _richtig(np, lab, wer) > 0.97


def test_sortieren_einer_allein_bleibt_einer_und_grosse_aufnahme_per_stichprobe():
    np = pytest.importorskip("numpy")
    v, _ = _stimmen(np, 1, [120], 0.3)
    assert len(set(SP.sortieren(v))) == 1
    # Mehr Fenster als SORT_MAX_N (ein ganzer Abend): sortiert wird eine
    # Stichprobe, zugeordnet werden trotzdem alle.
    v, wer = _stimmen(np, 4, [900, 500, 300, 200], 0.35, seed=2)
    assert len(v) > SP.SORT_MAX_N
    lab = SP.sortieren(v)
    assert len(lab) == len(v) and len(set(lab)) == 4 and _richtig(np, lab, wer) > 0.97


def test_sortieren_macht_aus_einem_lauten_tisch_nicht_eine_person():
    # Echter Abend 27.11.2026: am Tisch (Reinreden, Lachen, Musik) ähneln sich
    # die Fenster kaum (im Mittel 0,11–0,18), die größte Eigenwert-Lücke lag
    # trotzdem vor der zweiten - das alte Sortieren machte mit jedem
    # Stimm-Modell alles zu EINER Person. Ohne echte Ähnlichkeit nie eine Gruppe.
    np = pytest.importorskip("numpy")
    v = np.random.default_rng(0).normal(size=(400, 32))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    assert len(set(SP.sortieren(v))) >= 2


def test_richtung_trennt_was_gleich_klingt_und_haelt_die_nsc_stimme_beim_sl():
    # Zwei Spieler mit (fast) gleicher Stimme an verschiedenen Plätzen, und der
    # SL einmal normal, einmal mit verstellter NSC-Stimme vom selben Platz.
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(3)
    dim = 24
    zwilling, sl = rng.normal(size=dim), rng.normal(size=dim)
    nsc = 0.7 * sl + 0.7 * rng.normal(size=dim)      # verstellt, aber dieselbe Kehle
    stimme = {0: zwilling, 1: zwilling, 2: sl, 3: nsc}
    platz = {0: [2.0, -2.0], 1: [-2.0, 2.0], 2: [2.0, 2.0], 3: [2.0, 2.0]}
    art = np.array([0] * 80 + [1] * 80 + [2] * 120 + [3] * 40)[rng.permutation(320)]
    v = np.stack([stimme[a] + 0.3 * rng.normal(size=dim) for a in art])
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    f = np.zeros((len(art), 10), dtype=np.float32)
    f[:, :2] = np.array([platz[a] for a in art]) + 0.15 * rng.normal(size=(len(art), 2))
    person = np.where(art == 3, 2, art)           # NSC-Stimme = SL
    ohne = SP.sortieren(v)
    assert _richtig(np, ohne, person) < 0.9       # nur nach Stimme: Zwillinge zusammen
    lab = SP.sortieren(v, (f, np.ones(len(art), dtype=bool)))
    assert len(set(lab)) == 3 and _richtig(np, lab, person) > 0.97


def test_neues_sortieren_nur_mit_modell_sonst_der_alte_weg(tmp_path):
    # Wer ohne Internet aktualisiert hat, hat das neue Stimm-Modell nicht:
    # sprecher_sortieren sagt None, transkribieren nimmt die Sprechertrennung.
    stuecke = [(float(i * 3), float(i * 3 + 2.5)) for i in range(20)]
    assert SP.sprecher_sortieren(None, stuecke, tmp_path) is None
    assert SP.sprecher_sortieren(None, [(0.0, 1.0)], tmp_path) is None     # kaum Sprache


# --- Feste Plätze / Vorstellungsrunde (23.11.2026) -----------------------------------

def test_feste_plaetze_jeder_satz_an_eine_vorgestellte_stimme():
    # Kalle: „feste Plätze statt Erkennung". Gespeicherte Stimmen sind von
    # einem anderen Abend (leicht verschoben) - trotzdem landet jedes Fenster
    # bei der richtigen Person, und es entsteht nie ein siebter Sprecher.
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(5)
    v, wer = _stimmen(np, 6, [240, 60, 50, 40, 40, 20], 0.35, seed=5)
    mitten = np.stack([v[wer == i].mean(0) for i in range(6)])
    alt = mitten + 0.25 * rng.normal(size=mitten.shape) / np.sqrt(mitten.shape[1])
    lab = np.array(SP.fest_zuordnen(v, alt))
    assert set(lab.tolist()) <= set(range(6))
    assert (lab == wer).mean() > 0.97          # Nummer = Platz, nicht nur Gruppe


def test_vorstellung_von_heute_reicht_ohne_gespeicherte_stimme():
    np = pytest.importorskip("numpy")
    v, wer = _stimmen(np, 2, [60, 60], 0.3, seed=6)
    reihe = np.argsort(wer, kind="stable")          # erst Person 0, dann Person 1
    v, wer = v[reihe], wer[reihe]
    fenster = [(i * 0.5, i * 0.5 + 1.5) for i in range(len(v))]
    heute = SP.anmeldung_abdruck(fenster, v, 30.0, 45.0)   # Fenster 60-89: Person 1
    assert heute is not None and float(heute @ v[wer == 1].mean(0)) > float(heute @ v[wer == 0].mean(0))
    assert SP.anmeldung_abdruck(fenster, v, 500.0, 520.0) is None


def test_feste_plaetze_nehmen_eres2net_wenn_sich_heute_alle_vorgestellt_haben(tmp_path, monkeypatch):
    # Echter Abend 27.11.2026: ERes2Net-VoxCeleb ordnete 88 % richtig zu,
    # TitaNet klein 67 %. Gespeicherte Stimmen sind TitaNet (gleich lang wie
    # ERes2Net, 192 Zahlen - darf trotzdem nie gemischt werden).
    np = pytest.importorskip("numpy")
    v, wer = _stimmen(np, 2, [60, 60], 0.3, seed=7)
    reihe = np.argsort(wer, kind="stable")
    v = v[reihe]
    for n in ("stimme", "stimme_genau"):
        (tmp_path / SP.MODELLE[n][1]).write_bytes(b"x")
    benutzt = []

    def abdruecke(ton, fenster, modell, *a, **k):
        benutzt.append(Path(modell).name)
        return list(v[:len(fenster)])
    monkeypatch.setattr(SP, "fenster_abdruecke", abdruecke)
    stuecke = [(0.0, 31.0), (31.0, 61.5)]
    heute = [(0.0, 15.0, "SL"), (31.0, 46.0, "Korgo")]
    erg = SP.plaetze_sortieren(None, stuecke, tmp_path, {"SL": None, "Korgo": None}, heute)
    assert erg is not None and erg[1] == ["SL", "Korgo"]
    assert benutzt[-1] == SP.MODELLE["stimme_genau"][1]
    # Korgo nur gespeichert (TitaNet), nicht heute vorgestellt -> TitaNet.
    alt = list(v[100])
    SP.plaetze_sortieren(None, stuecke, tmp_path, {"SL": None, "Korgo": alt}, heute[:1])
    assert benutzt[-1] == SP.MODELLE["stimme"][1]


def test_schleifen_des_erkenners_weg():
    """Echter Abend 27.11.2026: bei Lärm hängt sich der Erkenner in Schleifen
    auf („so ein langer, so ein langer, …" 40-mal) - einmal reicht."""
    from server.sprache import text_sauber
    assert text_sauber("Hier so ein langer, " + "so ein langer, " * 40) == "Hier so ein langer,"
    assert text_sauber("Ja, ich glaub, " + "ich glaub, " * 30 + "ic") == "Ja, ich glaub, ic"
    assert text_sauber("nein nein nein, das geht nicht") == "nein nein nein, das geht nicht"


def test_hallo_richtung_haelt_aehnliche_stimmen_auseinander():
    # Hallo-Runde (Kalle 04.12.2026): zwei fast gleiche Stimmen, aber zwei
    # Plätze. Die Ecke aus dem Hallo zählt von Anfang an mit.
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(7)
    v, wer = _stimmen(np, 2, [80, 80], 0.9, seed=7)
    mitten = np.stack([v[wer == i].mean(0) for i in range(2)])
    gleich = mitten.mean(0)
    profile = np.stack([gleich + 0.02 * (mitten[0] - gleich), gleich + 0.02 * (mitten[1] - gleich)])
    ecken = np.array([[2.0] * 10, [-2.0] * 10])
    f = ecken[wer] + 0.3 * rng.normal(size=(len(wer), 10))
    richtung = (f, np.ones(len(wer), dtype=bool))
    mit = np.array(SP.fest_zuordnen(v, profile, richtung, anker=[ecken[0], ecken[1]]))
    assert (mit == wer).mean() > 0.95
    # Nur einer hat ein Hallo mit Richtung: geht trotzdem, der andere passt sich an.
    halb = np.array(SP.fest_zuordnen(v, profile, richtung, anker=[ecken[0], None]))
    assert (halb == wer).mean() > 0.9
