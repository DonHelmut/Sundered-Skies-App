"""Aktualisieren.exe: Versionsvergleich und Austausch ohne den Spielstand."""
import aktualisieren as akt


def test_versionen_als_zahlen():
    assert akt.version_tupel("v1.4.1") == (1, 4, 1)
    assert akt.ist_neuer("1.10", "1.9")          # als Text wäre 1.10 < 1.9
    assert akt.ist_neuer("1.4.1", "1.4")
    assert not akt.ist_neuer("1.4", "1.4.0")
    assert not akt.ist_neuer("1.4.1", "1.4.1")
    assert akt.ist_neuer("1.5", None)            # unbekannt -> aktualisieren
    assert not akt.ist_neuer(None, "1.4")


def test_version_aus_starthier(tmp_path):
    (tmp_path / "START-HIER.txt").write_text("Sundered Skies – Initiative  (Version 1.4.1)\n===\n", encoding="utf-8")
    assert akt.version_aus_starthier(tmp_path) == "1.4.1"
    assert akt.version_aus_starthier(tmp_path / "fehlt") is None


def _paket(wurzel, version, updater_text):
    wurzel.mkdir()
    (wurzel / akt.APP_EXE).write_text("exe " + version)
    (wurzel / "_internal").mkdir()
    (wurzel / "_internal" / "neu.dll").write_text(version)
    (wurzel / "START-HIER.txt").write_text(f"x (Version {version})")
    (wurzel / akt.SELBST_EXE).write_text(updater_text)
    (wurzel / akt.SELBST_ORDNER).mkdir()
    (wurzel / akt.SELBST_ORDNER / "base.zip").write_text(updater_text)
    return wurzel


def test_austauschen_laesst_data_und_legt_updater_als_neu(tmp_path):
    ordner = tmp_path / "App"
    ordner.mkdir()
    (ordner / akt.APP_EXE).write_text("exe alt")
    (ordner / "_internal").mkdir()
    (ordner / "_internal" / "alt.dll").write_text("alt")
    (ordner / "data").mkdir()
    (ordner / "data" / "roster.json").write_text("[Korgo]")
    (ordner / akt.SELBST_EXE).write_text("updater alt")
    (ordner / "Aktualisieren.bat").write_text("alt")
    quelle = _paket(tmp_path / "neu", "1.5", "updater neu")
    (quelle / "data").mkdir()                    # ein data im Paket darf NIE gewinnen
    (quelle / "data" / "roster.json").write_text("[]")

    akt.austauschen(quelle, ordner)
    assert (ordner / "data" / "roster.json").read_text() == "[Korgo]"
    assert (ordner / akt.APP_EXE).read_text() == "exe 1.5"
    assert not (ordner / "_internal" / "alt.dll").exists()      # alte Reste weg
    assert (ordner / "_internal" / "neu.dll").exists()
    assert (ordner / akt.SELBST_EXE).read_text() == "updater alt"   # läuft ja gerade
    assert (ordner / (akt.SELBST_EXE + ".neu")).read_text() == "updater neu"

    # Beim nächsten App-Start: neue Updater-Dateien einsetzen, Vorgänger weg.
    assert akt.updater_nachziehen(ordner) is True
    assert (ordner / akt.SELBST_EXE).read_text() == "updater neu"
    assert (ordner / akt.SELBST_ORDNER / "base.zip").read_text() == "updater neu"
    assert not (ordner / (akt.SELBST_EXE + ".neu")).exists()
    assert not (ordner / "Aktualisieren.bat").exists()
    assert akt.updater_nachziehen(ordner) is False               # nichts mehr zu tun


def test_app_laeuft_ohne_dll_ist_falsch(tmp_path):
    assert akt.app_laeuft(tmp_path) is False


def test_fortschrittsbalken():
    mb = 1024 * 1024
    assert akt.fortschritt_balken(0, 26 * mb) == "  [" + "░" * 30 + "]   0 %   0,0 / 26,0 MB"
    halb = akt.fortschritt_balken(13 * mb, 26 * mb)
    assert halb.count("█") == 15 and " 50 %" in halb and "13,0 / 26,0 MB" in halb
    assert akt.fortschritt_balken(26 * mb, 26 * mb).count("█") == 30
    assert akt.fortschritt_balken(30 * mb, 26 * mb).count("█") == 30      # nie über 100 %


# --- Gesperrte Dateien (OneDrive, Virenscanner) -----------------------------
# Vorgeschichte 1.5.35: „Zugriff verweigert" auf _aktualisieren.neu, bei jedem
# Versuch – und danach war _aktualisieren leer. Gesperrt wird hier simuliert,
# indem rename für bestimmte Namen scheitert.

import os
import pathlib

import pytest


def _alte_app(ordner):
    ordner.mkdir()
    (ordner / akt.APP_EXE).write_text("exe alt")
    (ordner / "_internal").mkdir()
    (ordner / "_internal" / "alt.dll").write_text("alt")
    (ordner / "START-HIER.txt").write_text("x (Version 1.4)")
    (ordner / "data").mkdir()
    (ordner / "data" / "roster.json").write_text("[Korgo]")
    (ordner / akt.SELBST_EXE).write_text("updater alt")
    (ordner / akt.SELBST_ORDNER).mkdir()
    (ordner / akt.SELBST_ORDNER / "base.zip").write_text("updater alt")
    return ordner


@pytest.fixture
def sperren(monkeypatch):
    """Namen in ``gesperrt`` lassen sich nicht umbenennen; Zahl = wie oft noch."""
    monkeypatch.setattr(akt, "GEDULD_S", 0.3)
    monkeypatch.setattr(akt, "GEDULD_KURZ_S", 0.1)
    monkeypatch.setattr(akt, "PAUSE_S", 0.01)
    gesperrt = {}
    echt = pathlib.Path.rename

    def rename(self, ziel):
        for name in (self.name, pathlib.Path(ziel).name):
            if name in gesperrt and gesperrt[name] != 0:
                gesperrt[name] -= 1
                raise PermissionError(5, "Zugriff verweigert", str(self))
        return echt(self, ziel)

    monkeypatch.setattr(pathlib.Path, "rename", rename)
    return gesperrt


def test_haengendes_updater_neu_blockiert_die_app_nicht(tmp_path, sperren):
    ordner = _alte_app(tmp_path / "App")
    (ordner / (akt.SELBST_ORDNER + ".neu")).mkdir()      # Rest, dauerhaft gesperrt
    sperren[akt.SELBST_ORDNER + ".neu"] = -1
    quelle = _paket(tmp_path / "neu", "1.5", "updater neu")

    akt.austauschen(quelle, ordner)
    assert (ordner / akt.APP_EXE).read_text() == "exe 1.5"
    assert (ordner / "_internal" / "neu.dll").exists()
    assert akt.version_aus_starthier(ordner) == "1.5"
    assert (ordner / akt.SELBST_ORDNER / "base.zip").read_text() == "updater alt"
    assert not [p for p in ordner.iterdir() if akt.KOMMT in p.name]


def test_kurze_sperre_wird_abgewartet(tmp_path, sperren):
    ordner = _alte_app(tmp_path / "App")
    sperren["_internal"] = 3
    akt.austauschen(_paket(tmp_path / "neu", "1.5", "u"), ordner)
    assert (ordner / "_internal" / "neu.dll").exists()
    assert not (ordner / "_internal" / "alt.dll").exists()


def test_dauersperre_tauscht_zurueck_und_alte_version_bleibt(tmp_path, sperren):
    ordner = _alte_app(tmp_path / "App")
    sperren["_internal"] = -1
    with pytest.raises(akt.AustauschFehler) as fehler:
        akt.austauschen(_paket(tmp_path / "neu", "1.5", "u"), ordner)
    assert fehler.value.alt_heil
    assert (ordner / akt.APP_EXE).read_text() == "exe alt"
    assert (ordner / "_internal" / "alt.dll").exists()
    assert akt.version_aus_starthier(ordner) == "1.4"      # zweiter Versuch tut was
    assert (ordner / "data" / "roster.json").read_text() == "[Korgo]"
    sperren.clear()
    akt.aufraeumen(ordner)
    assert sorted(p.name for p in ordner.iterdir()) == sorted(
        ["Aktualisieren.exe", "START-HIER.txt", akt.APP_EXE, "_aktualisieren", "_internal", "data"])


def test_nachziehen_laesst_nie_einen_leeren_updater_zurueck(tmp_path, sperren):
    ordner = _alte_app(tmp_path / "App")
    neu = ordner / (akt.SELBST_ORDNER + ".neu")
    neu.mkdir()
    (neu / "base.zip").write_text("updater neu")
    sperren[akt.SELBST_ORDNER + ".neu"] = -1
    assert akt.updater_nachziehen(ordner) is False
    assert (ordner / akt.SELBST_ORDNER / "base.zip").read_text() == "updater alt"
    sperren.clear()
    assert akt.updater_nachziehen(ordner) is True
    assert (ordner / akt.SELBST_ORDNER / "base.zip").read_text() == "updater neu"
    assert not [p for p in ordner.iterdir() if akt.WEG in p.name]


def test_nachziehen_raeumt_leere_reste_weg(tmp_path):
    ordner = _alte_app(tmp_path / "App")
    (ordner / (akt.SELBST_ORDNER + ".neu")).mkdir()
    (ordner / ("_internal" + akt.WEG + "20261104")).mkdir()
    (ordner / ("_internal" + akt.WEG + "20261104") / "x.dll").write_text("x")
    assert akt.updater_nachziehen(ordner) is False
    assert (ordner / akt.SELBST_ORDNER / "base.zip").read_text() == "updater alt"
    assert sorted(p.name for p in ordner.iterdir()) == sorted(
        ["Aktualisieren.exe", "START-HIER.txt", akt.APP_EXE, "_aktualisieren", "_internal", "data"])


# --- Neueste Version ohne API-Limit (09.11.2026) --------------------------------

class _Antwort:
    def __init__(self, adresse="", laenge=None):
        self._adresse, self.headers = adresse, {"Content-Length": laenge} if laenge else {}
    def geturl(self):
        return self._adresse
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False


def test_neueste_version_ueber_release_link_ohne_api(monkeypatch):
    aufrufe = []
    def urlopen(anfrage, timeout=None):
        url = anfrage.full_url
        aufrufe.append(url)
        assert "api.github.com" not in url
        if url.endswith("/releases/latest"):
            return _Antwort(f"https://github.com/{akt.REPO}/releases/tag/v2.0.5")
        return _Antwort(url, "1234")
    monkeypatch.setattr(akt.urllib.request, "urlopen", urlopen)
    neu, url, groesse = akt.neueste_version()
    assert (neu, groesse) == ("2.0.5", 1234)
    assert url == f"https://github.com/{akt.REPO}/releases/download/v2.0.5/{akt.ZIP_NAME}"


def test_neueste_version_faellt_auf_api_zurueck(monkeypatch):
    import io, json
    def urlopen(anfrage, timeout=None):
        if "api.github.com" in anfrage.full_url:
            daten = {"tag_name": "v2.0.6", "assets": [{"name": akt.ZIP_NAME, "browser_download_url": "https://x/z.zip", "size": 5}]}
            return io.BytesIO(json.dumps(daten).encode())
        return _Antwort("https://github.com/irgendwo/ohne-tag")
    monkeypatch.setattr(akt.urllib.request, "urlopen", urlopen)
    assert akt.neueste_version() == ("2.0.6", "https://x/z.zip", 5)


# --- Nur die eigene Kopie beenden (Durchleuchtung 10.11., Release-Test 2.0.9) --
#
# Unter Linux läuft kein echtes Windows: ``aufloesen`` stellt nach, was
# realpath/GetLongPathNameW dort tun (Kurz- -> Langname, Junction -> Ziel).
# Ob die Windows-API das am echten Rechner so liefert, prüft nur der Test am PC.

LANG = "C:\\Users\\Kallenberg\\OneDrive\\Desktop\\SunderedSkies-App"
TEST = "C:\\Users\\Kallenberg\\Desktop\\Testkopie"
EXE = akt.APP_EXE


def _windows(pfad):
    # Kurzname wie beim Release-Test 2.0.9 + eine Junction
    return (pfad.replace("KALLEN~1", "Kallenberg").replace("kallen~1", "Kallenberg")
                .replace("C:\\Spiel-Link", LANG))


def test_schluessel_kurzpfad_gleich_langpfad():
    kurz = "C:\\Users\\KALLEN~1\\Desktop\\Testkopie\\" + EXE
    assert akt.pfad_schluessel(kurz, _windows) == akt.pfad_schluessel(TEST + "\\" + EXE, _windows)


@pytest.mark.parametrize("variante", [
    "c:\\users\\kallenberg\\desktop\\testkopie",       # Groß/Klein
    "C:/Users/Kallenberg/Desktop/Testkopie",           # Schrägstriche
    "C:\\Users\\Kallenberg\\Desktop\\Testkopie\\",     # Trenner am Ende
    "C:\\Users\\Kallenberg\\\\Desktop\\Testkopie",     # doppelter Trenner
    "\\\\?\\C:\\Users\\Kallenberg\\Desktop\\Testkopie",  # Präfix lange Pfade
    "C:\\Users\\KALLEN~1\\Desktop\\Testkopie",         # Kurzname
])
def test_schluessel_varianten_gleich(variante):
    assert akt.pfad_schluessel(variante, _windows) == akt.pfad_schluessel(TEST, _windows)


def test_junction_auf_selben_ordner_ist_eigene():
    assert akt.ist_eigene_app("C:\\Spiel-Link\\" + EXE, LANG, _windows)


def test_release_test_209_fremde_app_bleibt():
    # Genau der Fall vom 11.11.: Updater in der Testkopie (Kurzpfad), Kalles
    # echte App läuft im OneDrive-Ordner. Nur die Testkopie darf getroffen werden.
    prozesse = [
        (111, LANG + "\\" + EXE),                                       # echte App, Port 8000
        (222, "C:\\Users\\KALLEN~1\\Desktop\\Testkopie\\" + EXE),        # Testkopie
        (333, "C:\\Windows\\explorer.exe"),
        (444, ""),                                                      # Pfad nicht lesbar
    ]
    assert akt.eigene_pids(prozesse, TEST, _windows) == [222]
    assert akt.eigene_pids(prozesse, "C:\\Users\\KALLEN~1\\Desktop\\Testkopie", _windows) == [222]
    assert akt.eigene_pids(prozesse, LANG, _windows) == [111]


def test_gleicher_name_anderer_ordner_ist_fremd():
    assert not akt.ist_eigene_app(TEST + "2\\" + EXE, TEST, _windows)
    assert not akt.ist_eigene_app(TEST + "\\Unterordner\\" + EXE, TEST, _windows)


def test_powershell_liste_wird_gelesen():
    text = "111|C:\\a\\" + EXE + "\r\n\r\n222|\r\nkaputt\r\n333|C:\\b\\" + EXE + "\r\n"
    assert akt.liste_aus_powershell(text) == [(111, "C:\\a\\" + EXE), (333, "C:\\b\\" + EXE)]


def _beenden(prozesse, ordner, an=True, eltern=None, selbst=999):
    gelaufen, zustand = [], {"an": an}

    def ausfuehren(befehl):
        gelaufen.append(befehl)
        zustand["an"] = False

    aus = akt.app_beenden(ordner, ausfuehren, lambda o: zustand["an"], warten=lambda s: None,
                          auflisten=lambda: prozesse, aufloesen=_windows,
                          eltern=lambda: eltern or {}, selbst=selbst)
    return aus, gelaufen


def test_beenden_nur_per_pid_der_eigenen_kopie():
    aus, gelaufen = _beenden([(111, LANG + "\\" + EXE),
                              (222, "C:\\Users\\KALLEN~1\\Desktop\\Testkopie\\" + EXE)], TEST)
    assert aus
    assert gelaufen == [["taskkill", "/F", "/PID", "222"]]


def test_beenden_ohne_treffer_kein_rueckfall_nach_namen():
    # Eigene Kopie nicht gefunden: früher taskkill /IM (traf alle). Jetzt
    # passiert gar nichts, der Updater bittet den SL ums Schließen.
    aus, gelaufen = _beenden([(111, LANG + "\\" + EXE)], TEST)
    assert not aus
    assert gelaufen == []
    assert not any("/IM" in b for b in gelaufen)


def test_quelltext_hat_kein_taskkill_nach_namen():
    import inspect
    assert '"/IM"' not in inspect.getsource(akt)


def test_prozesse_auflisten_ohne_windows_leer(monkeypatch):
    # Unter Linux scheitern ctypes und PowerShell - dann leere Liste, kein Absturz.
    monkeypatch.setattr(akt, "_prozesse_powershell", lambda: (_ for _ in ()).throw(OSError()))
    if os.name != "nt":
        assert akt.prozesse_auflisten() == []


def test_groessen_probe_scheitert_kein_api_rueckfall(monkeypatch):
    # Scheitert nur die Größen-Probe (nicht 404), nicht auf die API ausweichen –
    # dort sitzt das 60er-Limit. Größe kommt dann beim Download.
    def urlopen(anfrage, timeout=None):
        url = anfrage.full_url
        assert "api.github.com" not in url
        if url.endswith("/releases/latest"):
            return _Antwort(f"https://github.com/{akt.REPO}/releases/tag/v2.0.7")
        raise akt.urllib.error.HTTPError(url, 500, "Server Error", {}, None)
    monkeypatch.setattr(akt.urllib.request, "urlopen", urlopen)
    neu, url, groesse = akt.neueste_version()
    assert (neu, groesse) == ("2.0.7", 0)


def test_limit_meldung_sagt_nicht_keine_verbindung():
    limit = akt.urllib.error.HTTPError("u", 403, "rate limit exceeded", {}, None)
    text = "\n".join(akt.fehler_meldung(limit))
    assert "Keine Verbindung" not in text and "Limit" in text and "releases/latest" in text
    assert "Keine Verbindung" in akt.fehler_meldung(OSError("weg"))[0]
    assert akt.ist_limit(akt.urllib.error.HTTPError("u", 429, "Too Many", {}, None))
    assert not akt.ist_limit(akt.urllib.error.HTTPError("u", 403, "Forbidden", {}, None))


def test_tausch_skript_ohne_pfad_und_nur_ascii():
    text = akt.selbst_tausch_skript(4242)
    text.encode("ascii")
    assert '"PID eq 4242"' in text and "%~dp0" in text
    assert akt.SELBST_ORDNER in text and akt.SELBST_EXE in text and akt.WEG in text


def test_tausch_startet_nur_mit_neuen_dateien(tmp_path):
    assert akt.selbst_tausch_starten(tmp_path) is False


@pytest.mark.skipif(os.name != "nt", reason="cmd gibt es nur unter Windows")
def test_updater_tauscht_sich_selbst_nach_dem_schliessen(tmp_path):
    # Kalle: „über Aktualisieren.exe soll ALLES geupdatet werden" – auch der
    # Updater selbst, nicht erst beim nächsten App-Start.
    import subprocess, sys, time
    (tmp_path / "Aktualisieren.exe").write_text("alt")
    (tmp_path / "Aktualisieren.exe.neu").write_text("neu")
    (tmp_path / "_aktualisieren").mkdir()
    (tmp_path / "_aktualisieren" / "x.dll").write_text("alt")
    (tmp_path / "_aktualisieren.neu").mkdir()
    (tmp_path / "_aktualisieren.neu" / "x.dll").write_text("neu")
    # Stellvertreter für den laufenden Updater: lebt kurz, dann zu.
    updater = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3)"])
    skript = tmp_path / "tausch.weg-test.cmd"
    skript.write_text(akt.selbst_tausch_skript(updater.pid), encoding="ascii")
    lauf = subprocess.Popen(["cmd", "/c", str(skript)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    assert (tmp_path / "Aktualisieren.exe").read_text() == "alt"   # wartet noch
    updater.wait()
    lauf.wait(timeout=60)
    assert (tmp_path / "Aktualisieren.exe").read_text() == "neu"
    assert (tmp_path / "_aktualisieren" / "x.dll").read_text() == "neu"
    assert not (tmp_path / "Aktualisieren.exe.neu").exists()
    assert not (tmp_path / "_aktualisieren.neu").exists()
    assert not [p for p in tmp_path.iterdir() if akt.WEG in p.name]   # aufgeräumt, Skript weg


def test_beenden_verschont_den_updater_als_kind_der_app():
    # Kalle 17.11.2026: „⬆ Jetzt aktualisieren" startet den Updater als Kind der
    # App; taskkill /T beendete ihn mit, das Update blieb beim Tauschen stehen.
    # 222 = App, 300 = Updater (Kind), 301 = sein Kind, 400 = anderes App-Kind.
    eltern = {222: 10, 300: 222, 301: 300, 400: 222, 401: 400, 111: 10}
    aus, gelaufen = _beenden([(222, TEST + "\\" + EXE)], TEST, eltern=eltern, selbst=301)
    assert aus
    assert [b[-1] for b in gelaufen] == ["222", "400", "401"]
    assert all("/T" not in b for b in gelaufen)


def test_beenden_verschont_den_browser_der_app():
    # Kalle 09.12.2026: Edge im App-Modus war Kind der App (500) und starb mit -
    # nach dem Update war kein Fenster mehr da. Browser samt Kindern bleiben.
    eltern = {222: 10, 300: 222, 500: 222, 501: 500, 400: 222}
    namen = {222: "SunderedSkiesInitiative.exe", 300: "Aktualisieren.exe",
             500: "msedge.exe", 501: "msedge.exe", 400: "conhost.exe"}
    assert akt.zu_beenden([222], eltern, 300, namen) == [222, 400]
    assert akt.zu_beenden([222], eltern, 300, {500: "Chrome.EXE"}) == [222, 400]


def test_vorfahren_ueberleben_zyklen():
    assert akt.vorfahren(3, {3: 2, 2: 3}) == {2, 3}
    assert akt.zu_beenden([5], {5: 5}, 1) == [5]
