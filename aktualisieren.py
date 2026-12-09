"""Aktualisieren.exe – holt die neueste Version von GitHub (Releases) und tauscht
nur die Programmdateien aus. Der Ordner ``data`` (Charaktere, Bilder,
Spielstand) bleibt unangetastet: man bleibt für immer im selben Ordner, statt
jedes Mal ein neues Zip zu entpacken und den Spielstand zu suchen.

Gebaut als Ordnerversion wie die App (Aktualisieren.spec, eigener Unterordner
``_aktualisieren``) – Einzeldatei-.exe starten aus %TEMP% und werden auf
Firmen-Laptops blockiert.

Sich selbst kann ein laufendes Programm nicht überschreiben (Windows sperrt
die geladenen Dateien). Neue Updater-Dateien landen deshalb als ``*.neu``
daneben; die App tauscht sie beim nächsten Start aus (``updater_nachziehen``),
dann läuft der Updater nicht.

Nur Standardbibliothek: die .exe bleibt klein.
"""
from __future__ import annotations

import json
import ntpath
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

REPO = "DonHelmut/Sundered-Skies-App"
APP_EXE = "SunderedSkiesInitiative.exe"
ZIP_NAME = "SunderedSkies-App.zip"
SELBST_EXE = "Aktualisieren.exe"
SELBST_ORDNER = "_aktualisieren"
# Nie anfassen: der Spielstand.
BEHALTEN = {"data"}
# Vorgänger des Updaters (1.4.1) – fliegen raus, sobald es die .exe gibt.
# Dazu die alten Netzwerk-Skripte (bis 1.5.16 lose im Hauptordner, jetzt in
# „Netzwerk-Hilfe"): das alte WLAN-Skript war kaputt, und doppelt herumliegende
# Skripte verwirren nur.
AUSGEMUSTERT = ("Aktualisieren.bat", "Aktualisieren.ps1", "Firewall-freigeben.bat",
                "Firewall-sperren.bat", "WLAN-Stromsparen-aus.bat")


# --- Reine Hilfsfunktionen (getestet) ---------------------------------------

def version_tupel(text: str | None) -> tuple[int, ...] | None:
    """„1.4.1" -> (1, 4, 1). Zahlen statt Text, sonst wäre 1.10 < 1.9."""
    if not text:
        return None
    m = re.match(r"^\s*v?(\d+(?:\.\d+)*)", text)
    return tuple(int(t) for t in m.group(1).split(".")) if m else None


def ist_neuer(neu: str | None, lokal: str | None) -> bool:
    n, l = version_tupel(neu), version_tupel(lokal)
    if n is None:
        return False
    if l is None:
        return True           # Version unbekannt -> lieber aktualisieren
    laenge = max(len(n), len(l))  # 1.4 == 1.4.0
    return n + (0,) * (laenge - len(n)) > l + (0,) * (laenge - len(l))


def version_aus_starthier(ordner: Path) -> str | None:
    """Die installierte Version steht in der ersten Zeile von START-HIER.txt
    (wird bei jedem Release mitgezogen)."""
    datei = ordner / "START-HIER.txt"
    try:
        zeile = datei.read_text(encoding="utf-8", errors="replace").splitlines()[0]
    except (OSError, IndexError):
        return None
    m = re.search(r"Version\s+(\d+(?:\.\d+)*)", zeile)
    return m.group(1) if m else None


def app_laeuft(ordner: Path) -> bool:
    """Läuft die App aus DIESEM Ordner? Ihre python*.dll ist dann geladen und
    lässt sich nicht zum Schreiben öffnen (Windows sperrt geladene DLLs)."""
    intern = ordner / "_internal"
    for dll in intern.glob("python3*.dll"):
        try:
            with open(dll, "r+b"):
                pass
        except PermissionError:
            return True
        except OSError:
            pass
    return False


# --- Nur die App aus DIESEM Ordner beenden ----------------------------------
#
# Vorgeschichte: bis 2.0.6 ``taskkill /IM`` - traf jede laufende
# SunderedSkiesInitiative.exe, auch eine zweite Kopie in einem anderen Ordner
# (Durchleuchtung 10.11.2026). 2.0.7 verglich dann in PowerShell ``$_.Path -eq``
# mit dem Ordner als Text - beim Release-Test 2.0.9 lag die Testkopie unter
# einem Windows-Kurzpfad (``C:\Users\KALLEN~1\…``), der Text passte nicht,
# „gezielt" beendete nichts, und der Rückfall ``taskkill /IM`` schoss Kalles
# echte App auf Port 8000 ab. Darum jetzt: Pfade erst auflösen (Kurz- ->
# Langname, Groß/Klein, Schrägstriche, Junctions/Symlinks), dann vergleichen,
# und nur noch per PID beenden. Einen Rückfall „alle mit dem Namen" gibt es
# nicht mehr: findet der Updater die eigene Kopie nicht, bittet er den SL, sie
# selbst zu schließen - lieber eine Frage mehr als eine fremde App weg.

def _windows_langpfad(pfad: str) -> str:
    """Kurzpfad (``KALLEN~1``) -> Langpfad. Nur unter Windows, sonst unverändert."""
    if os.name != "nt":
        return pfad
    try:
        import ctypes
        puffer = ctypes.create_unicode_buffer(32768)
        n = ctypes.windll.kernel32.GetLongPathNameW(pfad, puffer, len(puffer))
        return puffer.value if 0 < n < len(puffer) else pfad
    except Exception:  # noqa: BLE001 - dann eben ohne
        return pfad


def _aufloesen(pfad: str) -> str:
    # realpath folgt Junctions/Symlinks und liefert unter Windows auch den
    # Langnamen; GetLongPathNameW davor für den Fall, dass realpath an einer
    # gesperrten Stelle aufgibt.
    try:
        return os.path.realpath(_windows_langpfad(pfad))
    except (OSError, ValueError):
        return pfad


def pfad_schluessel(pfad, aufloesen=_aufloesen) -> str:
    """Vergleichbare Form eines Pfads: aufgelöst, Trenner vereinheitlicht,
    doppelte und abschließende Trenner weg, Groß/Klein egal. Windows-Pfade
    (Laufwerksbuchstabe oder ``\\``) werden nach Windows-Regeln behandelt -
    auch wenn der Test unter Linux läuft; ``aufloesen`` ist dort austauschbar."""
    text = aufloesen(str(pfad))
    if "\\" in text or re.match(r"^[A-Za-z]:", text):
        if text.startswith(("\\\\?\\", "\\\\.\\")):
            text = text[4:]  # „lange Pfade"-Präfix, sonst passt C:\x nicht zu \\?\C:\x
        text = ntpath.normcase(ntpath.normpath(text))
        return text.rstrip("\\") if len(text) > 3 else text
    text = posixpath.normpath(text)
    return text.rstrip("/") or "/"


def ist_eigene_app(exe_pfad, ordner, aufloesen=_aufloesen) -> bool:
    """Gehört dieser Prozess-Pfad zur App aus ``ordner``?"""
    if not exe_pfad:
        return False  # Pfad nicht lesbar (anderer Benutzer) -> nicht unsere
    return pfad_schluessel(exe_pfad, aufloesen) == pfad_schluessel(Path(ordner) / APP_EXE, aufloesen)


def eigene_pids(prozesse, ordner, aufloesen=_aufloesen) -> list[int]:
    """Aus ``[(pid, exe_pfad), …]`` die PIDs der App aus ``ordner`` - nur die
    mit passendem Pfad, nie bloß wegen des Namens."""
    return [pid for pid, pfad in prozesse if ist_eigene_app(pfad, ordner, aufloesen)]


def _prozesse_ctypes() -> list[tuple[int, str]]:
    """Alle Prozesse mit Programmpfad über die Windows-API - ohne PowerShell,
    die auf Firmen-Laptops gern gesperrt ist."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    pids = (wintypes.DWORD * 4096)()
    bytes_ = wintypes.DWORD()
    if not k32.K32EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(bytes_)):
        raise OSError("EnumProcesses ging nicht")
    liste = []
    for pid in pids[: bytes_.value // ctypes.sizeof(wintypes.DWORD)]:
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        try:
            puffer = ctypes.create_unicode_buffer(32768)
            groesse = wintypes.DWORD(len(puffer))
            if k32.QueryFullProcessImageNameW(h, 0, puffer, ctypes.byref(groesse)):
                liste.append((int(pid), puffer.value))
        finally:
            k32.CloseHandle(h)
    return liste


def liste_aus_powershell(text: str) -> list[tuple[int, str]]:
    """Ausgabe ``PID|Pfad`` je Zeile -> ``[(pid, pfad), …]``."""
    liste = []
    for zeile in text.splitlines():
        pid, _, pfad = zeile.strip().partition("|")
        if pid.isdigit() and pfad:
            liste.append((int(pid), pfad))
    return liste


def _prozesse_powershell() -> list[tuple[int, str]]:
    name = APP_EXE[:-4]
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command",
         f"Get-Process -Name '{name}' -ErrorAction SilentlyContinue | "
         "ForEach-Object { \"$($_.Id)|$($_.Path)\" }"],
        capture_output=True, text=True, timeout=30,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return liste_aus_powershell(r.stdout or "")


def prozesse_auflisten() -> list[tuple[int, str]]:
    for weg in (_prozesse_ctypes, _prozesse_powershell):
        try:
            return weg()
        except Exception:  # noqa: BLE001 - dann eben der nächste Weg
            continue
    return []


# --- Sich selbst dabei verschonen --------------------------------------------
#
# Kalle, 17.11.2026 (echtes Update 2.0.13 -> 2.0.14): der Dialog blieb bei
# „App kurz beenden, Dateien tauschen" stehen, die App war aus, nichts
# getauscht. Ursache: „⬆ Jetzt aktualisieren" startet Aktualisieren.exe als
# KIND der App, und ``taskkill /T`` beendet den ganzen Prozessbaum - also den
# Updater gleich mit. Bis 2.0.12 fiel das nicht auf, weil der Updater die App
# sofort beendete; seit 2.0.13 lädt er erst (App läuft weiter, Ladebalken).
# Jetzt: App per PID ohne /T beenden, ihre übrigen Nachfahren einzeln - nur
# den Updater selbst und seine Vorfahren nicht.

def _schnappschuss_ctypes() -> list[tuple[int, int, str]]:
    """[(pid, eltern_pid, exe_name)] aller Prozesse (Toolhelp-Schnappschuss)."""
    import ctypes
    from ctypes import wintypes

    class PE32(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == wintypes.HANDLE(-1).value:
        raise OSError("Prozess-Schnappschuss ging nicht")
    liste = []
    try:
        e = PE32()
        e.dwSize = ctypes.sizeof(PE32)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            liste.append((int(e.th32ProcessID), int(e.th32ParentProcessID), e.szExeFile))
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return liste


def eltern_auflisten() -> dict[int, int]:
    try:
        return {pid: vater for pid, vater, _ in _schnappschuss_ctypes()}
    except Exception:  # noqa: BLE001 - dann eben nur die App selbst
        return {}


def namen_auflisten() -> dict[int, str]:
    try:
        return {pid: name for pid, _, name in _schnappschuss_ctypes()}
    except Exception:  # noqa: BLE001 - dann wird eben nichts verschont
        return {}


# Kalle 09.12.2026: nach dem Update war das App-Fenster weg. Edge/Chrome im
# App-Modus startet die App selbst - ist der Browser vorher nicht offen, wird
# er KIND der App und starb hier mit (samt allen anderen Edge-Fenstern, die
# sich später an diesen Prozess gehängt haben). Der Browser bleibt jetzt: das
# App-Fenster verbindet sich von selbst mit der neuen Version.
BROWSER = {"msedge.exe", "chrome.exe", "firefox.exe", "brave.exe", "opera.exe"}


def vorfahren(pid: int, eltern: dict[int, int]) -> set[int]:
    """``pid`` und alle seine Vorfahren (gegen Zyklen/PID-Wiederverwendung abgesichert)."""
    kette = set()
    while pid and pid not in kette:
        kette.add(pid)
        pid = eltern.get(pid, 0)
    return kette


def zu_beenden(app_pids, eltern: dict[int, int], selbst: int,
               namen: dict[int, str] | None = None) -> list[int]:
    """Die App-PIDs und ihre Nachfahren - ohne ``selbst`` und dessen Vorfahren
    (der Updater ist Kind der App, wenn sie ihn gestartet hat) und ohne
    Browser samt deren Kindern (``BROWSER``). App zuerst."""
    namen = namen or {}
    schonen = vorfahren(selbst, eltern) - set(app_pids)
    kinder: dict[int, list[int]] = {}
    for pid, vater in eltern.items():
        if pid != vater:
            kinder.setdefault(vater, []).append(pid)
    liste, offen = [], list(app_pids)
    while offen:
        pid = offen.pop(0)
        if pid in liste or pid == selbst or pid in schonen:
            continue
        if pid not in app_pids and str(namen.get(pid, "")).lower() in BROWSER:
            continue
        liste.append(pid)
        offen.extend(kinder.get(pid, []))
    return liste


def app_beenden(ordner: Path, ausfuehren=None, laeuft=None, warten=time.sleep,
                auflisten=None, aufloesen=_aufloesen, eltern=None, selbst=None,
                namen=None) -> bool:
    """App aus ``ordner`` beenden (nur diese Kopie, per PID, samt ihren Kindern
    außer dem Updater selbst) und warten, bis ihre Dateien frei sind.
    Rückgabe: ob sie aus ist. Nie nach Namen beenden, nie mit ``/T``."""
    ausfuehren = ausfuehren or (lambda befehl: subprocess.run(
        befehl, capture_output=True, timeout=30,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
    laeuft = laeuft or app_laeuft
    auflisten = auflisten or prozesse_auflisten
    eltern = eltern or eltern_auflisten
    namen = namen or namen_auflisten
    pids = eigene_pids(auflisten(), ordner, aufloesen)
    ziel = zu_beenden(pids, eltern() if pids else {}, os.getpid() if selbst is None else selbst,
                      namen() if pids else {})
    for pid in ziel:
        try:
            ausfuehren(["taskkill", "/F", "/PID", str(pid)])
        except Exception:  # noqa: BLE001
            pass
    if pids:
        for _ in range(20):
            if not laeuft(ordner):
                return True
            warten(0.5)
    return not laeuft(ordner)


# --- Dateien tauschen, auch wenn Windows/OneDrive dazwischenfunkt -------------
#
# Vorgeschichte (1.5.35, Kalles App im OneDrive-Desktop): Der Updater hat erst
# gelöscht und dann denselben Namen neu angelegt. Unter Windows ist ein
# gelöschter Ordner aber nur „zum Löschen vorgemerkt", solange noch jemand
# (OneDrive, Virenscanner, Explorer) einen Griff darauf hat – ein neuer Ordner
# mit demselben Namen gibt dann „Zugriff verweigert" (WinError 5), bei jedem
# Versuch wieder. Beim App-Start wurde ``_aktualisieren`` gelöscht, das
# Umbenennen von ``.neu`` scheiterte – übrig blieb ein LEERER Updater-Ordner.
# Darum jetzt: nie löschen und gleich wieder anlegen. Alte Sachen werden nur
# beiseite UMBENANNT (frei gewordener Name sofort nutzbar), Neues kommt unter
# einem frischen Namen dazu und wird erst ganz am Ende eingesetzt. Klappt ein
# Schritt nicht, wird zurückgetauscht – die alte Version bleibt lauffähig.
# Weggeräumtes (``*.weg-…``) löscht der nächste Start, wenn nichts mehr sperrt.

WEG = ".weg-"         # beiseite gelegt, wird später gelöscht
KOMMT = ".kommt"      # neu kopiert, noch nicht eingesetzt
# Sperren durch OneDrive/Virenscanner lösen sich meist nach Sekunden.
GEDULD_S = 60.0
# Für Nebensachen (Updater-eigene Dateien) und beim App-Start nicht so lange.
GEDULD_KURZ_S = 5.0
PAUSE_S = 0.5


class AustauschFehler(RuntimeError):
    """``alt_heil``: die bisherige Version ist unverändert und startet weiter."""

    def __init__(self, text: str, alt_heil: bool):
        super().__init__(text)
        self.alt_heil = alt_heil


def _geduldig(aktion, geduld_s: float | None = None, was: str = ""):
    """``aktion`` wiederholen, solange Windows „gesperrt" meldet. Fehlende
    Dateien sind kein Sperren – die gehen sofort durch."""
    geduld = GEDULD_S if geduld_s is None else geduld_s
    ende = time.monotonic() + geduld
    gemeldet = False
    while True:
        try:
            return aktion()
        except FileNotFoundError:
            raise
        except OSError:
            if time.monotonic() >= ende:
                raise
            if was and not gemeldet:
                gemeldet = True
                print(f"  {was} ist gerade gesperrt (OneDrive/Virenscanner?) – warte …", flush=True)
            time.sleep(PAUSE_S)


def _schreibbar_machen(funktion, pfad, _info):
    """rmtree-Helfer: schreibgeschützte Dateien (OneDrive setzt das manchmal)
    freigeben und nochmal versuchen."""
    try:
        os.chmod(pfad, 0o700)
        funktion(pfad)
    except OSError:
        pass


def _loeschen(pfad: Path) -> bool:
    """Löschen, so gut es geht – ohne zu warten. Rückgabe: ob weg."""
    try:
        if pfad.is_dir() and not pfad.is_symlink():
            if sys.version_info >= (3, 12):
                shutil.rmtree(pfad, onexc=_schreibbar_machen)
            else:  # pragma: no cover
                shutil.rmtree(pfad, onerror=_schreibbar_machen)
        elif pfad.exists() or pfad.is_symlink():
            try:
                pfad.unlink()
            except PermissionError:
                os.chmod(pfad, 0o700)
                pfad.unlink()
    except OSError:
        pass
    return not (pfad.exists() or pfad.is_symlink())


def _freier_name(pfad: Path, endung: str) -> Path:
    stempel = time.strftime("%Y%m%d-%H%M%S")
    for n in range(1000):
        kandidat = pfad.with_name(f"{pfad.name}{endung}{stempel}{'-' + str(n) if n else ''}")
        if not (kandidat.exists() or kandidat.is_symlink()):
            return kandidat
    raise AustauschFehler(f"Kein freier Name für {pfad.name}", alt_heil=True)


def _beiseite(pfad: Path, geduld_s: float | None = None) -> Path:
    """Umbenennen statt löschen: der Name ist danach sofort frei."""
    weg = _freier_name(pfad, WEG)
    _geduldig(lambda: pfad.rename(weg), geduld_s, pfad.name)
    return weg


def _kopieren(quelle: Path, ziel: Path) -> None:
    if quelle.is_dir():
        # dirs_exist_ok: ein Wiederholungsversuch macht weiter, wo es hing.
        _geduldig(lambda: shutil.copytree(quelle, ziel, dirs_exist_ok=True), was=quelle.name)
    else:
        _geduldig(lambda: shutil.copy2(quelle, ziel), was=quelle.name)


def aufraeumen(ordner: Path) -> None:
    """Reste früherer Updates (``*.weg-…``, halbe ``*.kommt``) löschen, soweit
    nichts mehr sperrt. Was noch hängt, kommt beim nächsten Mal dran."""
    try:
        eintraege = list(ordner.iterdir())
    except OSError:
        return
    for p in eintraege:
        if WEG in p.name or p.name.endswith(KOMMT):
            _loeschen(p)


def _reihenfolge(name: str) -> tuple[int, str]:
    # START-HIER.txt (daraus liest der Updater die Version) zuletzt: steht dort
    # die neue Nummer, ist auch alles andere neu. Sonst hielte ein halber
    # Austausch sich für fertig, und ein zweiter Versuch täte nichts mehr.
    return (1 if name.lower() == "start-hier.txt" else 0, name.lower())


def austauschen(quelle: Path, ordner: Path) -> list[str]:
    """Neue Version aus ``quelle`` nach ``ordner`` bringen. ``data`` bleibt;
    ``_internal`` & Co. werden ganz ersetzt (keine Reste der alten Version).
    Die eigenen Dateien des Updaters kommen als ``*.neu`` daneben – und sind
    Nebensache: hakt es dort, wird die App trotzdem aktualisiert.

    1. Alles unter ``*.kommt`` in den App-Ordner kopieren (alte Version
       unberührt – scheitert das, ist nichts kaputt).
    2. Je Eintrag: alt beiseite umbenennen, neu einsetzen. Scheitert das,
       alles zurück.
    3. Beiseitegelegtes löschen, soweit es geht.

    Rückgabe: Liste der eingesetzten Einträge (für Anzeige/Tests)."""
    aufraeumen(ordner)
    plan = []          # (ziel, kommt, nebensache)
    for eintrag in sorted(quelle.iterdir(), key=lambda p: _reihenfolge(p.name)):
        name = eintrag.name
        if name in BEHALTEN:
            continue
        nebensache = name in (SELBST_EXE, SELBST_ORDNER)
        ziel = ordner / (name + ".neu" if nebensache else name)
        plan.append((eintrag, ziel, nebensache))

    # 1. Kopieren
    bereit = []
    for eintrag, ziel, nebensache in plan:
        kommt = _freier_name(ziel, KOMMT)
        try:
            _kopieren(eintrag, kommt)
        except OSError as fehler:
            _loeschen(kommt)
            if nebensache:
                continue
            for _, k, _n in bereit:
                _loeschen(k)
            raise AustauschFehler(f"Kopieren von {eintrag.name} ging nicht: {fehler}", alt_heil=True) from fehler
        bereit.append((ziel, kommt, nebensache))

    # 2. Einsetzen
    getauscht = []     # (ziel, beiseite oder None)
    weggeraeumt = []
    for ziel, kommt, nebensache in bereit:
        alt = None
        try:
            if ziel.exists() or ziel.is_symlink():
                alt = _beiseite(ziel, GEDULD_KURZ_S if nebensache else None)
            _geduldig(lambda: kommt.rename(ziel), GEDULD_KURZ_S if nebensache else None, ziel.name)
        except OSError as fehler:
            if alt is not None and not ziel.exists():
                try:
                    _geduldig(lambda: alt.rename(ziel))
                    alt = None
                except OSError:
                    pass
            _loeschen(kommt)
            if nebensache:
                if alt is not None:
                    weggeraeumt.append(alt)
                continue
            heil = _zuruecktauschen(getauscht) and alt is None
            for _, k, _n in bereit:
                _loeschen(k)
            raise AustauschFehler(f"Einsetzen von {ziel.name} ging nicht: {fehler}", alt_heil=heil) from fehler
        getauscht.append((ziel, alt))

    # 3. Aufräumen
    for _, alt in getauscht:
        if alt is not None:
            _loeschen(alt)
    for alt in weggeraeumt:
        _loeschen(alt)
    return [ziel.name for ziel, _ in getauscht]


def _zuruecktauschen(getauscht: list) -> bool:
    """Schon eingesetzte Einträge wieder gegen die alten tauschen."""
    heil = True
    for ziel, alt in reversed(getauscht):
        try:
            neu_weg = _beiseite(ziel)
            if alt is not None:
                _geduldig(lambda: alt.rename(ziel))
            _loeschen(neu_weg)
        except OSError:
            heil = False
    return heil


def updater_nachziehen(ordner: Path) -> bool:
    """Liegen neue Updater-Dateien (*.neu) bereit, jetzt einsetzen. Läuft beim
    Start der App (dann ist der Updater nicht offen) – darf den Start nicht
    lange aufhalten und nie einen kaputten Updater hinterlassen: der alte
    wird nur beiseite umbenannt und zurückgeholt, wenn der neue nicht passt.
    Repariert auch einen leeren ``_aktualisieren`` (Folge des alten Fehlers).
    Räumt außerdem Vorgänger und Reste weg. Rückgabe: ob etwas getauscht wurde."""
    getauscht = False
    for name in (SELBST_ORDNER, SELBST_EXE):
        neu = ordner / (name + ".neu")
        alt = ordner / name
        if not neu.exists():
            continue
        if neu.is_dir() and not any(neu.iterdir()):
            _loeschen(neu)          # leerer Rest eines gescheiterten Updates
            continue
        weg = None
        try:
            if alt.exists() or alt.is_symlink():
                weg = _beiseite(alt, GEDULD_KURZ_S)
            _geduldig(lambda: neu.rename(alt), GEDULD_KURZ_S)
            getauscht = True
        except OSError:
            if weg is not None and not alt.exists():
                try:
                    weg.rename(alt)
                except OSError:
                    pass
    try:
        if (ordner / SELBST_EXE).is_file():
            for name in AUSGEMUSTERT:
                _loeschen(ordner / name)
    except OSError:
        pass
    aufraeumen(ordner)
    return getauscht


def selbst_tausch_skript(pid: int) -> str:
    """cmd-Skript, das wartet, bis dieser Updater (``pid``) zu ist, und dann
    die ``*.neu``-Dateien des Updaters einsetzt. Kalle (09.11.2026): „Soll
    über Aktualisieren.exe ALLES geupdatet werden" – vorher kam der neue
    Updater erst beim nächsten App-Start an (``updater_nachziehen``), und wer
    danach gleich wieder Aktualisieren.exe startete, hatte noch den alten
    (bei 2.0.5: der mit dem API-Limit). ``updater_nachziehen`` bleibt als
    Rückfall, falls das Skript nicht drankommt (z.B. Sperre über Minuten).
    Alter Stand wird nur beiseite gelegt (``.weg-``, räumt die App weg) und
    zurückgeholt, wenn das Einsetzen scheitert – nie ein kaputter Updater."""
    zeilen = [
        "@echo off",
        "setlocal",
        # Skript liegt im App-Ordner: kein Pfad im Skript (Umlaute im Pfad
        # vertragen sich nicht mit der Codepage von cmd).
        'cd /d "%~dp0"',
        "set /a n=0",
        # Warten, bis der Updater zu ist (Fenster mit „Enter drücken" offen).
        ":warten",
        f'tasklist /FI "PID eq {pid}" /NH 2>nul | find "{pid}" >nul',
        "if errorlevel 1 goto los",
        "set /a n+=1",
        "if %n% GEQ 1800 goto ende",
        "ping -n 2 127.0.0.1 >nul",
        "goto warten",
        ":los",
        "set /a n=0",
        ":tauschen",
        "set fertig=1",
        f'call :eins "{SELBST_ORDNER}" d',
        f'call :eins "{SELBST_EXE}" f',
        'if "%fertig%"=="1" goto ende',
        "set /a n+=1",
        "if %n% GEQ 30 goto ende",
        "ping -n 3 127.0.0.1 >nul",
        "goto tauschen",
        # :eins <name> <d|f> – einen Eintrag tauschen
        ":eins",
        'if not exist "%~1.neu" exit /b',
        f'set "weg=%~1{WEG}tausch"',
        'if exist "%weg%" call :weg %2',
        'if exist "%~1" move /y "%~1" "%weg%" >nul 2>&1 || (set fertig=0& exit /b)',
        'move /y "%~1.neu" "%~1" >nul 2>&1 || (move /y "%weg%" "%~1" >nul 2>&1& set fertig=0& exit /b)',
        "call :weg %2",
        "exit /b",
        ":weg",
        'if "%~1"=="d" (rmdir /s /q "%weg%" 2>nul) else (del /f /q "%weg%" 2>nul)',
        "exit /b",
        ":ende",
        # Skript löscht sich selbst (klassischer cmd-Trick).
        '(goto) 2>nul & del "%~f0"',
    ]
    return "\r\n".join(zeilen) + "\r\n"


def selbst_tausch_starten(ordner: Path) -> bool:
    """Startet das Tausch-Skript unsichtbar und losgelöst. Nur unter Windows
    und nur, wenn neue Updater-Dateien bereitliegen."""
    if os.name != "nt" or not any((ordner / (n + ".neu")).exists() for n in (SELBST_ORDNER, SELBST_EXE)):
        return False
    try:
        skript = ordner / f"_updater-tausch{WEG}{os.getpid()}.cmd"
        skript.write_text(selbst_tausch_skript(os.getpid()), encoding="ascii")
        # NUR CREATE_NO_WINDOW, kein DETACHED_PROCESS: zusammen gewinnt
        # DETACHED, cmd hat dann gar keine Konsole, und jedes tasklist/find/
        # ping im Skript macht sich ein EIGENES sichtbares Fenster auf - bei
        # Kalle stand nach dem Update ein leeres Fenster „find "6796"" herum,
        # das Skript hing (Rauchtest 2.0.7). Mit CREATE_NO_WINDOW bekommt cmd
        # eine unsichtbare Konsole, die die Kinder erben. Losgelöst vom
        # Updater ist es trotzdem (eigene Prozessgruppe, kein Warten).
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(["cmd", "/c", str(skript)], creationflags=flags, close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False   # Rückfall: die App zieht beim Start nach


# --- Netz ---------------------------------------------------------------------

def _anfrage(url: str, methode: str = "GET") -> urllib.request.Request:
    return urllib.request.Request(url, headers={"User-Agent": "SunderedSkies-Aktualisieren"}, method=methode)


def _tag_aus_adresse(adresse: str) -> str | None:
    """…/releases/tag/v2.0.4  ->  "v2.0.4" (sonst None)."""
    m = re.search(r"/releases/tag/([^/?#]+)", adresse)
    return urllib.parse.unquote(m.group(1)) if m else None


def _neueste_ueber_link() -> tuple[str, str, int]:
    """Über den normalen Release-Link statt über die GitHub-API: die API
    erlaubt ohne Anmeldung nur 60 Abfragen pro Stunde je Internetanschluss
    („HTTP Error 403: rate limit exceeded“, Kalle 09.11.2026). Der Link
    …/releases/latest leitet auf …/releases/tag/vX weiter, der Download liegt
    unter …/releases/download/vX/<Zip> – beides ohne dieses Limit."""
    with urllib.request.urlopen(_anfrage(f"https://github.com/{REPO}/releases/latest", "HEAD"), timeout=20) as r:
        tag = _tag_aus_adresse(r.geturl())
    if not tag:
        raise RuntimeError("Kein Release gefunden.")
    url = f"https://github.com/{REPO}/releases/download/{tag}/{ZIP_NAME}"
    # Größe nur nachschauen, nicht davon abhängen: scheitert diese Probe aus
    # anderem Grund als „Zip fehlt", ginge es sonst auf die API zurück – genau
    # dorthin, wo das Limit sitzt. Die Größe liefert der Download notfalls selbst.
    groesse = 0
    try:
        with urllib.request.urlopen(_anfrage(url, "HEAD"), timeout=20) as r:
            groesse = int(r.headers.get("Content-Length") or 0)
    except urllib.error.HTTPError as fehler:
        if fehler.code == 404:
            raise RuntimeError(f"Im neuesten Release fehlt {ZIP_NAME}.") from fehler
    except Exception:
        pass
    return tag.lstrip("v"), url, groesse


def _neueste_ueber_api() -> tuple[str, str, int]:
    with urllib.request.urlopen(_anfrage(f"https://api.github.com/repos/{REPO}/releases/latest"), timeout=20) as r:
        info = json.load(r)
    zip_ = next((a for a in info.get("assets", []) if a.get("name") == ZIP_NAME), None)
    if not zip_:
        raise RuntimeError(f"Im neuesten Release fehlt {ZIP_NAME}.")
    return info.get("tag_name", "").lstrip("v"), zip_["browser_download_url"], int(zip_.get("size") or 0)


def neueste_version() -> tuple[str, str, int]:
    """(Version, Download-Adresse, Größe) des neuesten Releases. Erst über den
    Release-Link (kein Abfrage-Limit), nur wenn das scheitert über die API."""
    try:
        return _neueste_ueber_link()
    except Exception as fehler_link:
        try:
            return _neueste_ueber_api()
        except Exception:
            raise fehler_link


def ist_limit(fehler: Exception) -> bool:
    """GitHub bremst (403 „rate limit exceeded" / 429) – das Netz ist da."""
    return isinstance(fehler, urllib.error.HTTPError) and (
        fehler.code == 429 or (fehler.code == 403 and "limit" in str(fehler).lower()))


def fehler_meldung(fehler: Exception) -> list[str]:
    """Zeilen für den Fall, dass die neueste Version nicht zu holen war. Ein
    Limit ist kein Verbindungsproblem – früher stand dann trotzdem „Ist der
    Laptop im Internet?" da (Kalle 09.11.2026) und schickte auf die falsche Spur."""
    if ist_limit(fehler):
        return ["GitHub lässt gerade keine weiteren Abfragen zu (Limit, kein Netzproblem).",
                "In einer Stunde nochmal versuchen – oder die neue Version selbst holen:",
                f"https://github.com/{REPO}/releases/latest",
                "Zip entpacken und den Ordner data hineinkopieren.",
                f"({fehler})"]
    return ["Keine Verbindung zu GitHub. Ist der Laptop im Internet?", f"({fehler})"]


# --- Fortschritt für die App (Ladebalken im Update-Dialog) ---------------------
#
# Vorgeschichte: Nach „⬆ Jetzt aktualisieren" sah der SL in der App nur „im
# schwarzen Fenster sieht man den Fortschritt" - und das Fenster lag oft hinter
# dem App-Fenster (Kalle 16.11.2026: „da fehlt ne Art Ladebalken"). Jetzt
# schreibt der Updater seinen Stand in eine kleine JSON-Datei, die App liest sie
# und malt Balken und Schritte selbst. Die Datei überlebt das Beenden der App:
# die NEU gestartete App liest daraus auch „fertig" oder den Fehler.

STAND: Path | None = None      # --stand <datei>, nur aus der App heraus


def stand_schreiben(**werte) -> None:
    """Schreibt den Stand für die App. Wirft nie - der Balken ist Beiwerk, das
    Update selbst darf daran nicht scheitern. Erst in eine Nebendatei, dann
    umbenennen: die App liest sonst mal eine halb geschriebene Datei."""
    if STAND is None:
        return
    try:
        neu = STAND.with_name(STAND.name + ".tmp")
        neu.write_text(json.dumps({**werte, "zeit": time.time()}, ensure_ascii=False), encoding="utf-8")
        os.replace(neu, STAND)
    except Exception:  # noqa: BLE001
        pass


def stand_aus_argumenten(argv: list[str]) -> Path | None:
    if "--stand" in argv:
        i = argv.index("--stand")
        if i + 1 < len(argv):
            return Path(argv[i + 1])
    return None


def konsole_zeigen() -> None:
    """Aus der App heraus startet das schwarze Fenster minimiert (der Balken
    ist ja in der App). Muss der SL doch etwas darin lesen oder Enter drücken,
    holen wir es nach vorn - sonst wartet es unsichtbar in der Taskleiste."""
    if os.name != "nt":
        return
    try:
        import ctypes
        fenster = ctypes.windll.kernel32.GetConsoleWindow()
        if fenster:
            ctypes.windll.user32.ShowWindow(fenster, 9)          # SW_RESTORE
            ctypes.windll.user32.SetForegroundWindow(fenster)
    except Exception:  # noqa: BLE001
        pass


def fortschritt_balken(geladen: int, groesse: int, breite: int = 30, zeichen: str = "█░") -> str:
    """Eine Zeile wie  [██████████░░░░░░░░░░]  52 %   13,4 / 25,9 MB"""
    anteil = min(1.0, geladen / groesse) if groesse else 0.0
    voll = round(anteil * breite)
    mb = lambda n: f"{n / 1024 / 1024:.1f}".replace(".", ",")
    return f"  [{zeichen[0] * voll}{zeichen[1] * (breite - voll)}] {round(anteil * 100):3d} %   {mb(geladen)} / {mb(groesse)} MB"


def herunterladen(url: str, ziel: Path, groesse: int, melden=None) -> None:
    # Ein Balken, der sich in DERSELBEN Zeile füllt (\r) - statt zehn Zeilen
    # „… 10 %", „… 20 %" (Stefan: sieht besser aus). Ohne echtes Konsolenfenster
    # (umgeleitete Ausgabe, Tests) nur ab und zu eine Zeile, sonst Zeichenmüll.
    fenster = sys.stdout.isatty()
    with urllib.request.urlopen(_anfrage(url), timeout=60) as r, open(ziel, "wb") as f:
        groesse = groesse or int(r.headers.get("Content-Length") or 0)
        geladen, zuletzt, zuletzt_zeit = 0, -1, 0.0
        while True:
            stueck = r.read(128 * 1024)
            if not stueck:
                break
            f.write(stueck)
            geladen += len(stueck)
            if melden:
                melden(geladen, groesse)
            if not groesse:
                continue
            if fenster:
                jetzt = time.monotonic()
                if jetzt - zuletzt_zeit > 0.08 or geladen >= groesse:
                    zuletzt_zeit = jetzt
                    print("\r" + fortschritt_balken(geladen, groesse), end="", flush=True)
            else:
                zehntel = min(10, geladen * 10 // groesse)
                if zehntel != zuletzt:
                    zuletzt = zehntel
                    # Umgeleitet schreibt Windows in cp1252 - dort gibt es █/░ nicht.
                    print(fortschritt_balken(geladen, groesse, zeichen="#-"), flush=True)
        if fenster and groesse:
            print("\r" + fortschritt_balken(groesse, groesse), flush=True)


# --- Ablauf -------------------------------------------------------------------

def app_starten(ordner: Path, ausfuehren=None, tauscht_selbst: bool = False) -> bool:
    """Die App nach dem Update wieder starten (nur bei ``--auto``). Ohne neues
    Fenster (SWI_NO_BROWSER): das alte App-Fenster ist noch offen, verbindet
    sich von selbst wieder und lädt die neue Version - sonst stünden zwei da."""
    try:
        (ausfuehren or subprocess.Popen)(
            [str(ordner / APP_EXE)], cwd=str(ordner), close_fds=True,
            # SWS_UPDATER_TAUSCHT: das Tausch-Skript setzt die neuen
            # Updater-Dateien ein, sobald dieses Fenster zu ist. Die App
            # startet aber schon vorher - zöge sie gleichzeitig nach
            # (updater_nachziehen), griffen beide nach denselben Dateien.
            # SWS_NACH_UPDATE: kommt das alte Fenster nicht wieder, öffnet
            # die App selbst eins (server/run.py, fenster_falls_keins).
            env={**os.environ, "SWI_NO_BROWSER": "1", "SWS_NACH_UPDATE": "1", **({"SWS_UPDATER_TAUSCHT": "1"} if tauscht_selbst else {})},
            creationflags=getattr(subprocess, "DETACHED_PROCESS", 0)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
        return True
    except Exception:  # noqa: BLE001 - dann startet der SL eben von Hand
        return False


def _ende(code: int, pause: bool = True) -> None:
    print()
    if pause and not os.environ.get("SWS_OHNE_PAUSE"):          # (Tests)
        konsole_zeigen()
        try:
            input("Enter drücken zum Schließen … ")
        except EOFError:
            pass
    sys.exit(code)


class _Melder:
    """Meldet den Download an die App, höchstens alle 0,25 s - die App fragt
    ohnehin nur zweimal je Sekunde nach, öfter schreiben wäre nur Plattenlast."""

    def __init__(self, neu: str):
        self.neu, self.zuletzt = neu, 0.0

    def __call__(self, geladen: int, groesse: int) -> None:
        jetzt = time.monotonic()
        if jetzt - self.zuletzt >= 0.25 or (groesse and geladen >= groesse):
            self.zuletzt = jetzt
            stand_schreiben(schritt="laden", neu=self.neu, geladen=geladen, groesse=groesse)


def main() -> None:
    global STAND
    # Nie an einem Zeichen scheitern, das die Konsole nicht kennt.
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    ordner = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path.cwd()
    # --auto: aus der App heraus gestartet („⬆ Jetzt aktualisieren"). Der SL hat
    # dort schon Ja gesagt - also nicht nochmal fragen, und am Ende die App
    # wieder starten: er sitzt vor dem App-Fenster, nicht vor dem Ordner.
    auto = "--auto" in sys.argv[1:]
    STAND = stand_aus_argumenten(sys.argv[1:]) if auto else None
    print("============================================")
    print("  Sundered Skies – Initiative: Aktualisieren")
    print("============================================")
    print()
    if not (ordner / APP_EXE).is_file():
        print(f"Hier liegt keine {APP_EXE} – Aktualisieren.exe gehört in den App-Ordner.")
        stand_schreiben(schritt="fehler", fehler=f"Im App-Ordner fehlt {APP_EXE}.", alt_heil=True)
        _ende(1)

    lokal = version_aus_starthier(ordner)
    stand_schreiben(schritt="laden", neu="", geladen=0, groesse=0)
    try:
        neu, url, groesse = neueste_version()
    except Exception as fehler:  # kein Netz, GitHub down, Proxy, Limit …
        zeilen = fehler_meldung(fehler)
        for zeile in zeilen:
            print(zeile)
        # Aus der App heraus: die App läuft noch und zeigt den Fehler selbst -
        # kein unsichtbares Fenster, das auf Enter wartet.
        stand_schreiben(schritt="fehler", fehler=zeilen[0], alt_heil=True)
        _ende(1, pause=not auto)
    print(f"Installiert: {lokal or 'unbekannt'}")
    print(f"Neueste:     {neu}")
    print()
    if not ist_neuer(neu, lokal):
        print("Du hast schon die neueste Version. Nichts zu tun.")
        stand_schreiben(schritt="fehler", fehler="Du hast schon die neueste Version.", alt_heil=True)
        _ende(0, pause=not auto)

    # Erst laden und entpacken, DANN die App beenden: so läuft sie während der
    # ~83 MB weiter (früher war sie die ganze Minute aus) und der SL sieht in
    # ihr den Balken. Nur der Tausch selbst braucht sie aus.
    beendet = False
    # ignore_cleanup_errors: ein Virenscanner, der noch im Download liest, darf
    # nach geglücktem Austausch keinen „Fehler" mehr erzeugen.
    with tempfile.TemporaryDirectory(prefix="sws-update-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        datei = tmp / "app.zip"
        try:
            print(f"Lade Version {neu} herunter" + (f" ({round(groesse / 1024 / 1024)} MB)" if groesse else "") + " …")
            herunterladen(url, datei, groesse, _Melder(neu))
            print("Entpacke …")
            stand_schreiben(schritt="entpacken", neu=neu)
            with zipfile.ZipFile(datei) as z:
                z.extractall(tmp / "neu")
            quelle = next((p.parent for p in (tmp / "neu").rglob(APP_EXE)), None)
            if quelle is None:
                raise RuntimeError(f"Im Download fehlt {APP_EXE}.")

            if app_laeuft(ordner):
                print("Die App läuft noch. Sie muss zum Aktualisieren kurz beendet werden.")
                # Nur den ersten Buchstaben werten - unsichtbare Zeichen (BOM aus
                # umgeleiteter Eingabe, Leerzeichen) dürfen kein „Nein" erzeugen.
                if not auto:
                    antwort = re.sub(r"[^a-z]", "", input("Jetzt beenden? (j/n) ").lower())
                    if not antwort.startswith(("j", "y")):
                        print("Abgebrochen – nichts geändert.")
                        _ende(1)
                stand_schreiben(schritt="tauschen", neu=neu)
                if not app_beenden(ordner):
                    # Eigene Kopie nicht gefunden (oder sie wehrt sich): NICHT nach
                    # Namen beenden - das träfe auch andere Kopien. Der SL schließt sie.
                    if auto:
                        # Die App läuft ja noch: sie zeigt, was zu tun ist.
                        print("Konnte die App nicht selbst beenden – nichts geändert.")
                        stand_schreiben(schritt="fehler", alt_heil=True, fehler=(
                            "Die App ließ sich nicht selbst beenden. Bitte die App beenden "
                            "(Symbol neben der Uhr > Beenden) und im App-Ordner Aktualisieren.exe starten."))
                        _ende(1, pause=False)
                    print("Konnte die App nicht selbst beenden. Bitte das App-Fenster schließen")
                    print("(bzw. Symbol neben der Uhr > Beenden), dann hier Enter drücken.")
                    for _ in range(5):
                        try:
                            input()
                        except EOFError:
                            break
                        if not app_laeuft(ordner):
                            break
                        print("Läuft noch - bitte schließen, dann Enter.")
                    if app_laeuft(ordner):
                        print("Abgebrochen – nichts geändert.")
                        _ende(1)
                beendet = True
            stand_schreiben(schritt="tauschen", neu=neu)
            print("Tausche Programmdateien aus (data bleibt) …")
            austauschen(quelle, ordner)
        except AustauschFehler as fehler:
            print()
            print(f"FEHLER: {fehler}")
            stand_schreiben(schritt="fehler", alt_heil=fehler.alt_heil, fehler=(
                f"{fehler} Meist sperrt OneDrive oder ein Virenscanner die Dateien – "
                "ein paar Minuten warten und nochmal versuchen."))
            neu_gestartet = False
            if fehler.alt_heil:
                print(f"Nichts kaputt – Version {lokal or 'bisher'} startet wie gewohnt.")
                if auto and beendet:
                    neu_gestartet = app_starten(ordner)
            print()
            print("Meist sperrt OneDrive (synchronisiert gerade) oder ein Virenscanner die")
            print("Dateien. Ein paar Minuten warten oder OneDrive kurz anhalten (Wolke unten")
            print("rechts > Synchronisierung anhalten) und Aktualisieren.exe nochmal starten.")
            if not fehler.alt_heil:
                print("Falls die App nicht startet: neueste SunderedSkies-App.zip von")
                print(f"https://github.com/{REPO}/releases/latest holen und den Ordner data hineinkopieren.")
            # Läuft die App (wieder), zeigt sie den Fehler; sonst ist dieses
            # Fenster das Einzige, was der SL sieht - dann nach vorn und warten.
            _ende(1, pause=not (auto and (neu_gestartet or not beendet)))
        except Exception as fehler:
            print()
            print(f"FEHLER: {fehler}")
            print(f"Nichts geändert – Version {lokal or 'bisher'} startet wie gewohnt.")
            stand_schreiben(schritt="fehler", alt_heil=True, fehler=f"Nichts geändert. ({fehler})")
            neu_gestartet = auto and beendet and app_starten(ordner)
            print("Falls die App jetzt nicht startet: neueste SunderedSkies-App.zip von")
            print(f"https://github.com/{REPO}/releases/latest holen und den Ordner data hineinkopieren.")
            _ende(1, pause=not (auto and (neu_gestartet or not beendet)))

    tauscht_selbst = selbst_tausch_starten(ordner)
    print()
    stand_schreiben(schritt="fertig", neu=neu)
    if auto and app_starten(ordner, tauscht_selbst=tauscht_selbst):
        # Kein „Enter drücken": das Fenster soll von selbst verschwinden, die
        # App ist ja wieder da. Kurz stehen lassen, damit man „Fertig" sieht.
        print(f"Fertig – jetzt Version {neu}. Die App startet wieder …")
        time.sleep(4)
        sys.exit(0)
    print(f"Fertig – jetzt Version {neu} (auch Aktualisieren.exe selbst, sobald dieses")
    print("Fenster zu ist). Starten wie immer mit START.bat")
    print(f"oder {APP_EXE}.")
    _ende(0)


if __name__ == "__main__":
    main()
