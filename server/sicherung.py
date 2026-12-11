"""Sicherung als Zip-Datei: die Daten (JSON) PLUS alle Bilder, die darin benutzt
werden.

Vorher war die Sicherung nur JSON mit Verweisen wie „/uploads/abc.png" - beim
Umzug auf einen anderen Laptop fehlten danach alle Charakter- und Gegnerbilder.
Alte JSON-Sicherungen lassen sich weiter einspielen (siehe lies_sicherung).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import threading
import time
import zipfile
from pathlib import Path
from typing import Optional

JSON_NAME = "sicherung.json"
# So benennt /api/upload die Dateien (uuid4.hex + Endung). Alles andere aus
# einer Zip-Datei wird ignoriert - kein Pfad-Trick kann so ausserhalb des
# Upload-Ordners schreiben.
BILD_NAME = re.compile(r"^[0-9a-f]{32}\.(png|jpg|jpeg|gif|webp)$")
MAX_BILD = 16 * 1024 * 1024          # je Bild
MAX_GESAMT = 400 * 1024 * 1024       # ausgepackt insgesamt (Schutz vor Zip-Bomben)


def bilder_der_sicherung(data: dict) -> set[str]:
    """Dateinamen aller Bilder, auf die die Sicherung verweist."""
    namen: set[str] = set()

    def merke(eintrag):
        if not isinstance(eintrag, dict):
            return
        for feld in ("image", "rueckseite"):     # eigene Kartenrückseite gehört mit rein
            url = eintrag.get(feld)
            if isinstance(url, str) and url.startswith("/uploads/"):
                name = url.rsplit("/", 1)[-1]
                if BILD_NAME.match(name):
                    namen.add(name)
        # Foto vom Papierbogen steckt im Bogen, nicht an der Figur.
        bogen = eintrag.get("bogen")
        if isinstance(bogen, dict) and isinstance(bogen.get("foto"), str) and bogen["foto"].startswith("/uploads/"):
            name = bogen["foto"].rsplit("/", 1)[-1]
            if BILD_NAME.match(name):
                namen.add(name)

    for feld in ("roster", "bestiary", "allies"):
        for e in data.get(feld) or []:
            merke(e)
    for begegnung in data.get("encounters") or []:
        for m in (begegnung.get("members") or []) if isinstance(begegnung, dict) else []:
            merke(m)
    # Die Kartenrückseite des Tisches (eigenes Bild des SL) steht bei den
    # Einstellungen - ohne sie zeigte der neue Laptop auf ein Bild, das fehlt.
    einst = data.get("settings")
    if isinstance(einst, dict):
        merke({"rueckseite": einst.get("rueckseiteBild")})
    # Bild von „Unser Schiff" - fehlte: nach dem Umzug auf einen anderen
    # Laptop war das Luftschiff ohne Bild (Extra-Prüfung 09.12.2026).
    schiff = data.get("schiff")
    if isinstance(schiff, dict):
        merke({"image": schiff.get("bild")})
    return namen


def baue_zip(data: dict, upload_dir: Path) -> tuple[bytes, int]:
    """Zip mit sicherung.json + uploads/<bild>. Liefert (Bytes, Anzahl Bilder).
    Bilder, die es auf der Platte nicht (mehr) gibt, werden still übersprungen."""
    puffer = io.BytesIO()
    anzahl = 0
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(JSON_NAME, json.dumps(data, ensure_ascii=False, indent=2))
        for name in sorted(bilder_der_sicherung(data)):
            pfad = upload_dir / name
            if pfad.is_file():
                # Bilder sind schon komprimiert - nochmal packen kostet nur Zeit.
                z.write(pfad, f"uploads/{name}", compress_type=zipfile.ZIP_STORED)
                anzahl += 1
    return puffer.getvalue(), anzahl


def lies_sicherung(roh: bytes, upload_dir: Path) -> tuple[dict, int]:
    """Zip ODER alte JSON-Sicherung einlesen. Bilder aus der Zip landen im
    Upload-Ordner (vorhandene gleichen Namens bleiben - der Name ist eine
    Zufalls-ID, gleiches Bild). Liefert (Daten, Anzahl neu abgelegter Bilder).
    Wirft ValueError bei unbrauchbarer Datei."""
    if not roh.startswith(b"PK"):
        try:
            return json.loads(roh.decode("utf-8")), 0
        except Exception as exc:
            raise ValueError("keine gültige Sicherung") from exc
    try:
        z = zipfile.ZipFile(io.BytesIO(roh))
    except zipfile.BadZipFile as exc:
        raise ValueError("kaputte Zip-Datei") from exc
    with z:
        try:
            data = json.loads(z.read(JSON_NAME).decode("utf-8"))
        except KeyError as exc:
            raise ValueError("keine Sicherung (sicherung.json fehlt)") from exc
        except Exception as exc:
            raise ValueError("sicherung.json unlesbar") from exc
        gesamt = 0
        neu = 0
        upload_dir.mkdir(parents=True, exist_ok=True)
        for info in z.infolist():
            teile = info.filename.replace("\\", "/").split("/")
            if len(teile) != 2 or teile[0] != "uploads" or not BILD_NAME.match(teile[1]):
                continue
            if info.file_size > MAX_BILD:
                continue
            gesamt += info.file_size
            if gesamt > MAX_GESAMT:
                break
            ziel = upload_dir / teile[1]
            if ziel.exists():
                continue
            ziel.write_bytes(z.read(info))
            neu += 1
    return data, neu


# --- Automatische Sicherung ----------------------------------------------------
# Kalle (04.11.2026): still im Hintergrund, etwa stündlich, ältere fliegen raus
# - der Ordner soll nicht stetig wachsen. Schützt vor Bedienfehlern (Charakter
# gelöscht, falsche Sicherung eingespielt), gegen die .bak und OneDrive nicht
# helfen: die überschreiben den Fehler beim nächsten Speichern brav mit.

AUTO_BEHALTEN = 10
AUTO_NAME = re.compile(r"^auto-\d{4}-\d{2}-\d{2}_\d{2}-\d{2}(-\d+)?\.zip$")
_STAND_DATEI = ".letzter-stand"
# Immer nur EINE Sicherung zur Zeit: Die stündliche läuft in einem Nebenfaden,
# „🌙 Abend beenden", „Zurückholen" und „vor dem Update" gleichzeitig daneben.
# Beide nahmen sonst denselben Namen (gleiche Minute, beide sahen ihn noch
# frei) und dieselbe .tmp-Datei - eine Sicherung ging verloren, die andere
# warf FileNotFoundError, und Zurückholen scheiterte (Nachttest 09.12.2026).
_SPERRE = threading.Lock()


def _stand(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def auto_sichern(data: dict, upload_dir: Path, ordner: Path, immer: bool = False,
                 behalten: int = AUTO_BEHALTEN) -> Optional[Path]:
    """Legt eine Zip-Sicherung in ``ordner`` an - nur wenn sich seit der
    letzten etwas geändert hat (sonst wären nach einem ruhigen Wochenende
    alle zehn Plätze mit demselben Stand belegt und die ältere, vielleicht
    gesuchte Fassung weg). ``immer`` = trotzdem (vor einem Zurückholen)."""
    with _SPERRE:
        return _auto_sichern(data, upload_dir, ordner, immer, behalten)


def _auto_sichern(data: dict, upload_dir: Path, ordner: Path, immer: bool,
                  behalten: int) -> Optional[Path]:
    ordner.mkdir(parents=True, exist_ok=True)
    stand = _stand(data)
    stand_datei = ordner / _STAND_DATEI
    try:
        alt = stand_datei.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        # Unlesbar = unbekannt: dann eben sichern. Vorher scheiterte JEDE
        # Auto-Sicherung an einer kaputten Merk-Datei (Nachttest 08.12.2026).
        alt = ""
    if stand == alt and not immer:
        return None
    body, _ = baue_zip(data, upload_dir)
    name = time.strftime("auto-%Y-%m-%d_%H-%M")
    ziel, n = ordner / f"{name}.zip", 1
    while ziel.exists():
        n += 1
        ziel = ordner / f"{name}-{n}.zip"
    tmp = ziel.with_suffix(".tmp")
    try:
        tmp.write_bytes(body)
        tmp.replace(ziel)
    except OSError:
        # Platte voll: Jede Stunde blieb sonst eine halbe .tmp (andere Minute,
        # anderer Name) liegen und fraß, was gerade wieder frei geworden war.
        tmp.unlink(missing_ok=True)
        raise
    _als_neueste(ziel, ordner)
    stand_datei.write_text(stand, encoding="utf-8")
    auto_aufraeumen(ordner, behalten)
    return ziel


def _als_neueste(ziel: Path, ordner: Path) -> None:
    """Die eben geschriebene Sicherung muss in der Liste oben stehen. Die
    Reihenfolge kommt aus der Dateizeit - hatte Windows die Uhr zurückgestellt
    (Zeitabgleich), war die frische Sicherung „älter" als die letzten, und das
    Aufräumen löschte sie sofort wieder: bis die Uhr aufgeholt hatte, überlebte
    keine neue (Extra-Prüfung 09.12.2026)."""
    try:
        andere = [e["zeit"] for e in auto_liste(ordner) if e["name"] != ziel.name]
        if andere and max(andere) >= int(ziel.stat().st_mtime * 1000):
            t = max(andere) / 1000 + 1
            os.utime(ziel, (t, t))
    except OSError:
        pass


def auto_liste(ordner: Path) -> list[dict]:
    """Automatische Sicherungen, neueste zuerst."""
    if not ordner.is_dir():
        return []
    raus = []
    for p in ordner.iterdir():
        if p.is_file() and AUTO_NAME.match(p.name):
            st = p.stat()
            raus.append({"name": p.name, "bytes": st.st_size, "zeit": int(st.st_mtime * 1000)})
    return sorted(raus, key=_reihenfolge, reverse=True)


# --- Was steckt drin? (Kalle 11.12.2026, Vorschlag „Sicherungen zeigen, was
# drin ist") Vorher stand in der Liste zehnmal „Heute 23:48 · 0,0 MB" - welche
# die richtige ist, musste man raten. Jetzt zählt die Liste den Inhalt, und die
# Oberfläche zeigt, was beim Zurückholen gegenüber jetzt fehlen würde.

_ABEND_DATEI = ".abend-ende"          # Namen der Sicherungen von „🌙 Abend beenden"
_INHALT_CACHE: dict[tuple, dict] = {}  # (Name, Zeit, Größe) -> Inhalt; Zips ändern sich nie


def inhalt(data) -> dict:
    """Kurze Zählung einer Sicherung (oder des jetzigen Stands)."""
    if not isinstance(data, dict):
        return {}

    def liste(k):
        v = data.get(k)
        return [e for e in v if isinstance(e, dict)] if isinstance(v, list) else []

    def fater(stand):
        n = stand.get("fater") if isinstance(stand, dict) else 0
        return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else 0

    roster = liste("roster")
    notizen = len(liste("gruppenNotizen")) + sum(
        len(r["notizen"]) for r in roster if isinstance(r.get("notizen"), list))
    kasse = data.get("gruppenkasse")
    return {
        "charaktere": [str(r.get("name") or "")[:60] for r in roster if r.get("name")],
        "notizen": notizen,
        "kaempfe": len(liste("encounters")),
        "protokolle": len(liste("protokolle")),
        "fater": sum(fater(r.get("geld")) for r in roster)
                 + (fater(kasse.get("stand")) if isinstance(kasse, dict) else 0),
    }


def _abend_namen(ordner: Path) -> list[str]:
    try:
        namen = json.loads((ordner / _ABEND_DATEI).read_text(encoding="utf-8"))
        return [n for n in namen if isinstance(n, str)] if isinstance(namen, list) else []
    except (OSError, ValueError):
        return []


def als_abend_merken(ordner: Path) -> None:
    """Die neueste Sicherung als „Abend beendet" markieren (auch wenn
    „Abend beenden" keine neue anlegen musste - dann ist es die letzte)."""
    liste = auto_liste(ordner)
    if not liste:
        return
    da = {e["name"] for e in liste}
    namen = [n for n in _abend_namen(ordner) if n in da]
    if liste[0]["name"] not in namen:
        namen.append(liste[0]["name"])
    try:
        (ordner / _ABEND_DATEI).write_text(json.dumps(namen), encoding="utf-8")
    except OSError:
        pass                                     # nur eine Anzeige - nie deswegen scheitern


def auto_liste_mit_inhalt(ordner: Path) -> list[dict]:
    """Wie auto_liste, je Eintrag plus ``inhalt`` (None = unlesbar) und
    ``abend`` (kam von „🌙 Abend beenden")."""
    abend = set(_abend_namen(ordner))
    raus = []
    for e in auto_liste(ordner):
        schluessel = (e["name"], e["zeit"], e["bytes"])
        if schluessel not in _INHALT_CACHE:
            try:
                with zipfile.ZipFile(ordner / e["name"]) as z:
                    if z.getinfo(JSON_NAME).file_size > MAX_GESAMT:
                        raise ValueError("zu groß")
                    _INHALT_CACHE[schluessel] = inhalt(json.loads(z.read(JSON_NAME).decode("utf-8")))
            except Exception:  # noqa: BLE001 - kaputte Sicherung: Zeile ohne Inhalt
                _INHALT_CACHE[schluessel] = None
        raus.append({**e, "inhalt": _INHALT_CACHE[schluessel], "abend": e["name"] in abend})
    return raus


def _reihenfolge(e: dict) -> tuple:
    """Nach Zeit, bei gleicher Zeit nach Name - die laufende Nummer aber als
    ZAHL: als Text stand „…-9" nach „…-13", und das Aufräumen löschte bei
    mehreren Sicherungen in derselben Minute die neuere (wackelnder Test
    test_auto_sicherung_…, Prüfung 05.11.2026)."""
    m = re.match(r"^(auto-\d{4}-\d{2}-\d{2}_\d{2}-\d{2})(?:-(\d+))?\.zip$", e["name"])
    basis, nr = (m.group(1), int(m.group(2) or 1)) if m else (e["name"], 0)
    return (e["zeit"], basis, nr)


def auto_aufraeumen(ordner: Path, behalten: int = AUTO_BEHALTEN) -> int:
    weg = 0
    for e in auto_liste(ordner)[behalten:]:
        try:
            (ordner / e["name"]).unlink()
            weg += 1
        except OSError:
            pass
    return weg
