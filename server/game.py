"""Autoritativer Spielzustand, Aktionen und Persistenz.

Der Server hält *einen* Zustand (ein Tisch). Alle Änderungen laufen über
``Game.apply`` und werden anschließend an alle verbundenen Geräte gesendet.
Charakterliste (Roster) und laufender Kampf werden als JSON auf Platte
gespeichert, damit nach einem Neustart fortgesetzt werden kann.
"""

from __future__ import annotations

import copy
import hashlib
import re
import secrets
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Optional

from . import engine, geld, kampf_import, karte, schiff, uhr
from .paths import BASE_DIR

# Standard: data/ neben der .exe. Über SWI_DATA_DIR umlegbar (z. B. für Tests).
# Ist der Ort nicht beschreibbar (App liegt in C:\Programme, wird direkt AUS dem
# Zip gestartet, gesperrter Ordner), weichen wir aus statt abzustuerzen - sonst
# blitzt das Fenster nur kurz auf und es gibt nicht mal ein Log zum Nachsehen.
def _dir_beschreibbar(p: Path) -> bool:
    try:
        p.mkdir(parents=True, exist_ok=True)
        probe = p / ".schreibtest"
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def _waehle_data_dir() -> tuple[Path, Optional[str]]:
    """(Datenordner, ausgewichen_von). Reihenfolge: SWI_DATA_DIR -> neben der
    .exe -> AppData. Zweiter Rueckgabewert ist gesetzt, wenn ausgewichen wurde."""
    kandidaten = []
    env = os.environ.get("SWI_DATA_DIR")
    if env:
        kandidaten.append(Path(env))
    kandidaten.append(BASE_DIR / "data")
    heim = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    kandidaten.append((Path(heim) if heim else Path.home()) / "SunderedSkies" / "data")
    for nr, k in enumerate(kandidaten):
        if _dir_beschreibbar(k):
            return k, (str(kandidaten[0]) if nr > 0 else None)
    # Nichts beschreibbar: trotzdem weiterlaufen (nur im Speicher, ohne Sichern).
    return kandidaten[0], str(kandidaten[0])


DATA_DIR, DATA_DIR_AUSGEWICHEN_VON = _waehle_data_dir()
ROSTER_FILE = DATA_DIR / "roster.json"
BESTIARY_FILE = DATA_DIR / "bestiary.json"   # dauerhafte Gegner-Vorlagen (mit Bild)
ALLIES_FILE = DATA_DIR / "allies.json"        # dauerhafte Verbündeten-Vorlagen (mit Bild)
ENCOUNTERS_FILE = DATA_DIR / "encounters.json"  # gespeicherte Begegnungen (Gegner-Gruppen)
PROTOKOLLE_FILE = DATA_DIR / "protokolle.json"  # Spielabend-Protokolle (SL fügt ein, gibt frei)
GRUPPEN_NOTIZEN_FILE = DATA_DIR / "gruppen_notizen.json"  # 👥 Notizen, die alle Spieler sehen
GRUPPENKASSE_FILE = DATA_DIR / "gruppenkasse.json"  # 👥 Geld der Gruppe (Stand + Verlauf)
SCHIFF_FILE = DATA_DIR / "schiff.json"  # 👥 Unser Luftschiff (stellt der SL ein)
KARTE_FILE = DATA_DIR / "karte.json"  # 🗺 Himmelskarte: Lage der Orte + Reiseroute
SESSION_FILE = DATA_DIR / "session.json"
SETTINGS_FILE = DATA_DIR / "settings.json"   # dauerhafte SL-Voreinstellungen
# Zug-Uhr im Kampf. Früher 6 s – Kalle (29.11.2026): zu kurz, 10 s als
# Standard. Wer noch die alte 6 gespeichert hat, hat sie fast sicher nie
# selbst gewählt (war nur der Standard) und wird einmalig auf 10 gehoben;
# danach merkt sich settings.json die Umstellung, eine bewusst gewählte 6 bleibt.
TIMER_STANDARD = 10
_TIMER_ALT = 6
UPLOAD_DIR = DATA_DIR / "uploads"

MAX_MESSAGES = 50      # SL-Nachrichten, die JEDES Handy höchstens im Verlauf hat
MAX_MELDUNGEN = 30     # Kampf-/Mimi-Meldungen (nur kurz als Toast gebraucht)
MAX_NACHRICHTEN = 400  # harte Obergrenze für alles zusammen
MAX_ANFRAGEN = 40       # offene Spieler-Anfragen beim SL
# Was ein Handy anfragen darf (siehe Game._anfrage_sauber).
ANFRAGE_ARTEN = ("benny", "status", "recover", "attack")
# Zeichen je Notiz-Liste (eigene je Charakter, Gruppe), alle Einträge zusammen.
# Bis 2.0.32 waren es 8000 und 200 Einträge - gut zwei A4-Seiten für die ganze
# Kampagne; mit Steckbriefen (Orte, Leute samt Feldern) war die Gruppe nach
# ein paar Abenden „voll" (DAU-Test 29.11.2026). Geht bei jedem Stand an alle
# Handys mit, darum nicht unbegrenzt.
MAX_NOTIZEN = 50000
MAX_NOTIZ_EINTRAEGE = 400
MAX_NOTIZ_LAENGE = 1000  # Zeichen je Eintrag
MAX_NOTIZ_FELDER = 12    # Steckbrief-Felder je Eintrag („Exportschlager", eigene …)
MAX_NOTIZ_FELD_NAME = 30
MAX_NOTIZ_FELD_WERT = 500
MAX_PROTOKOLL = 60000   # Zeichen je Protokoll (1–2 Seiten sind ~6000; Schutz vor Versehen)


COUNTDOWN_MAX = 99
# Sekunden nach „Fortsetzen", in denen ein getrenntes Handy noch nicht als
# „weg" gilt (Karte nicht vom Server aufdecken) - so lange brauchen die Handys
# höchstens, um sich nach einem Neustart wieder anzumelden.
FORTSETZEN_GNADE = 30


def _countdown_sauber(roh) -> Optional[dict]:
    """⏳ Countdown prüfen: kurzer Text (Pille am Handy hat wenig Platz) und
    1..99 Runden. Unbrauchbares -> None (aus alten/kaputten Sitzungen)."""
    if not isinstance(roh, dict):
        return None
    text = roh.get("text")
    text = " ".join(text.split())[:40] if isinstance(text, str) else ""
    try:
        runden = int(roh.get("runden"))
    except (TypeError, ValueError):
        return None
    if isinstance(roh.get("runden"), bool) or not 0 <= runden <= COUNTDOWN_MAX:
        return None
    return {"text": text or "Countdown", "runden": runden}


def _rueckseite_gueltig(wert) -> bool:
    """Rückseite: eigenes hochgeladenes Bild oder „gruen" (schlicht). Alles
    andere (fremde Adressen) wird verworfen -> Standardbild."""
    return wert == "gruen" or (isinstance(wert, str) and wert.startswith("/uploads/"))


def _figur_rueckseite(wert) -> Optional[str]:
    """Rückseite, die sich ein Spieler für SEINE Karten aussucht:
    None = automatisch (Charakterbild, falls vorhanden, sonst die des Tisches -
    Stefan: das Porträt hinten war gut, wer eins hat), „standard" = bewusst
    die des Tisches (Inseln), „profil" = das Charakterbild, oder ein eigenes
    hochgeladenes Bild. Alles andere -> None."""
    if wert in ("standard", "profil") or (isinstance(wert, str) and wert.startswith("/uploads/")):
        return wert
    return None



# Verletzungstabelle (SWADE): 2W6, bei Bauch und Kopf entscheidet ein W6.
VERLETZUNG_DAUER = {"immer": "bleibt für immer", "wunden": "bis alle Wunden heil",
                    "24h": "24 Stunden"}


def verletzung_aus(summe: int, w6: int, seite: str = "rechter") -> tuple[str, str]:
    """(Ort, Folge) zur Summe der 2W6 - menschliche Wörter statt Fachbegriffe."""
    if summe <= 2:
        return "Unterleib", "Schmerzhaft, sonst ohne Folgen"
    if summe <= 4:
        return "Arm", f"{seite.capitalize()} Arm nicht nutzbar"
    if summe <= 9:
        return "Bauch", ("Geschicklichkeit" if w6 <= 2 else "Konstitution" if w6 <= 4 else "Stärke") + " −1 Würfel"
    if summe == 10:
        return "Bein", "Humpelt: langsamer"
    # Kopf nach SWADE 1–3/4–5/6 (vorher gleichmäßig 1–2/3–4/5–6 wie beim
    # Bauch – sonst kam Verstand −1 doppelt so oft wie im Buch).
    return "Kopf", ("Hässliche Narbe" if w6 <= 3 else "Ein Auge blind" if w6 <= 5 else "Verstand −1 Würfel")

def _verletzung_text(v) -> str:
    """Selbst eingetragene Verletzung: ein Satz, ohne Zeilenumbrüche."""
    return " ".join(str(v).split())[:60] if isinstance(v, str) else ""


def default_status() -> dict:
    """Kampfzustand eines Teilnehmers: Angeschlagen / Wunden / Ausgeschaltet
    plus schnelle Zusatz-Zustände."""
    return {
        "shaken": False, "wounds": 0, "out": False,
        "vulnerable": False, "distracted": False, "prone": False, "stunned": False,
    }


def _wunden_stand(st: dict) -> list:
    """Wunden/Angeschlagen/K.O. als Liste - übersteht das Speichern als JSON
    unverändert (ein Tupel käme als Liste zurück und wäre nie mehr gleich)."""
    return [int(st.get("wounds", 0) or 0), bool(st.get("shaken")), bool(st.get("out"))]


def _kann_laufen(c: dict) -> bool:
    """Darf ein Spieler seine Figur selbst über die Zonen ziehen? Nicht, wenn
    sie ausgeschaltet, pausiert oder betäubt ist (SWADE: Betäubt = keine
    Bewegung, bis die Probe geschafft ist). Vorher bot das Handy einem K.O.
    gegangenen Spieler weiter „→ hierher"/„🏃 Rennen" an, und der Server
    nahm es an - die bewusstlose Figur lief in den Nahkampf (Nachtlauf 3,
    15.12.2026). Der SL setzt weiter frei (Aufstellung, Wegschleifen)."""
    st = c.get("status") or {}
    return not (st.get("out") or st.get("stunned") or c.get("benched"))


def _kampfwert(v) -> Optional[int]:
    """Parade/Robustheit/Panzer einer Vorlage: ganze Zahl 0..30 oder None
    (leer = nicht eingetragen)."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        return max(0, min(30, int(str(v).strip())))
    except (TypeError, ValueError):
        return None


SPIELWERTE_MAX = 3000


def _spielwerte(v) -> str:
    """Freitext-Spickzettel einer Gegner-/Verbündeten-Vorlage (Attribute,
    Angriffe, Sonderfähigkeiten …). Bewusst Freitext: so lässt sich der
    Werteblock aus dem Regelbuch einfach hineinkopieren."""
    return str(v or "").replace("\r\n", "\n").strip()[:SPIELWERTE_MAX]


def _kampfwerte(quelle: dict) -> dict:
    werte = {k: _kampfwert(quelle.get(k)) for k in ("parade", "robustheit", "panzer")}
    # Spielwerte reisen mit Parade & Co. überall hin mit (Vorlage → Kampf →
    # vorbereiteter Kampf). Nur wenn vorhanden - sonst trüge jede Figur ein
    # leeres Feld in jedem Update mit.
    spick = _spielwerte(quelle.get("spielwerte"))
    if spick:
        werte["spielwerte"] = spick
    return werte


# Regelbuch: Statisten sind bei der ersten Wunde raus.
STATISTEN_STANDARD = 1


def max_wounds(c: dict, statisten_ko: int = STATISTEN_STANDARD) -> int:
    """Wie viele Wunden vertraegt die Figur? Wild Card 3 (bei der 4. raus).
    Statisten: Regelbuch = bei der 1. Wunde raus (Standard seit Kalle,
    29.12.2026 - vorher 3). Hausregeln 2. oder 3. stellt der SL ein (statisten_ko)."""
    return 3 if c.get("isWildCard") else max(0, statisten_ko - 1)


# Zusatz-Zustände, die als Chips umgeschaltet werden können.
CONDITIONS = {
    "vulnerable": "Verwundbar",
    "distracted": "Abgelenkt",
    "prone": "Am Boden",
    "stunned": "Betäubt",
}

# Zustände, die nach SWADE von selbst enden: „bis zum Ende seines nächsten
# Zugs" (Abgelenkt, Verwundbar). Vorher blieben sie stehen, bis der SL sie
# von Hand wegklickte - am Tisch vergaß man das, und Pirat 1 war in Runde 3
# noch verwundbar (Werktags-Vorschlag B, Kalle 04.12.2026).
ZUSTAND_BIS_ZUGENDE = ("vulnerable", "distracted")

# Talent-Metadaten für die Oberfläche (Schlüssel -> Anzeigename + Hinweis).
TALENTS: dict[str, dict[str, str]] = {
    "schnell": {"label": "Schnell", "kind": "draw"},
    "kuehler_kopf": {"label": "Kühler Kopf", "kind": "draw"},
    "sehr_kuehler_kopf": {"label": "Sehr Kühler Kopf", "kind": "draw"},
    "zoegerlich": {"label": "Zögerlich", "kind": "draw"},
    "berechnend": {"label": "Berechnend", "kind": "hint"},
    "maechtiger_hieb": {"label": "Mächtiger Hieb", "kind": "hint"},
    "volltreffer": {"label": "Volltreffer", "kind": "hint"},
    "energieschub": {"label": "Energieschub", "kind": "hint"},
}

# Aktionen, die nur Bibliotheken/vorbereitete Kämpfe ändern, nie den Tisch.
# Sie beenden die „Fortsetzen?"-Möglichkeit nicht (siehe apply).
BIBLIOTHEK_AKTIONEN = {
    "bestiary_upsert", "bestiary_delete", "ally_upsert", "ally_delete",
    "encounter_upsert", "encounter_copy", "delete_encounter", "encounter_import",
}

# Kampfzonen: fünf abstrakte Entfernungsstufen (innen -> außen). Index = Zone.
ZONES = [
    {"key": "melee", "label": "Nahkampf", "emoji": "⚔️"},
    {"key": "near", "label": "Nahbereich", "emoji": "👣"},
    {"key": "far", "label": "Fernbereich", "emoji": "🏹"},
    {"key": "distant", "label": "Weitbereich", "emoji": "🎯"},
    {"key": "out", "label": "Außer Reichweite", "emoji": "🚫"},
]
ZONE_MIN, ZONE_MAX = 0, len(ZONES) - 1
DEFAULT_ZONE = 1          # Fallback (Backfill alter Sitzungen)
DEFAULT_ZONE_PLAYER = 1   # Spieler starten im Nahbereich
DEFAULT_ZONE_NPC = 4      # Gegner starten „Außer Reichweite"


def now_ms() -> int:
    return uhr.jetzt_ms()   # springt nicht mit, wenn Windows die Uhr stellt


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _read_json(path: Path) -> Optional[Any]:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        # ValueError statt nur JSONDecodeError: Strom weg mitten im Schreiben
        # kann auch Bytes hinterlassen, die kein UTF-8 sind - der
        # UnicodeDecodeError ging sonst durch und die App startete gar nicht
        # mehr (Nachttest 08.12.2026).
        return None


def _lade_liste(path: Path) -> list:
    """Dauerhafte Liste (Charaktere, Bibliotheken) laden - ist die Datei kaputt,
    die .bak nehmen. Laptop-Akku leer oder Strom weg mitten im Speichern: dann
    stand die Datei voller Nullbytes da, die App startete mit LEERER
    Charakterliste, und die erste Änderung überschrieb auch noch die .bak mit
    dem Müll - alle Charaktere weg."""
    daten = _read_json(path)
    if isinstance(daten, list):
        # Nur Einträge, die Objekte sind: eine Zahl oder ein Text in der Liste
        # liess sonst jedes snapshot werfen - die App war für alle tot.
        return [x for x in daten if isinstance(x, dict)]
    if path.exists():
        reserve = _read_json(path.with_suffix(path.suffix + ".bak"))
        try:
            # Kaputte Datei aufheben statt wegwerfen (zum Nachsehen).
            path.replace(path.with_suffix(path.suffix + ".kaputt"))
        except OSError:
            pass
        from . import diag
        diag.log(f"DATEI KAPUTT: {path.name} unlesbar -> "
                 f"{'Sicherung (.bak) geladen' if isinstance(reserve, list) else 'keine brauchbare .bak'}")
        if isinstance(reserve, list):
            return [x for x in reserve if isinstance(x, dict)]
    return []


def _write_json(path: Path, data: Any, backup: bool = False) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            # Erst wirklich auf die Platte, dann tauschen: ohne das kann nach
            # einem Stromausfall der Tausch schon passiert sein, der Inhalt aber
            # noch nicht - übrig bleibt eine Datei voller Nullbytes.
            fh.flush()
            os.fsync(fh.fileno())
        # Bei dauerhaften Dateien (Roster/Bibliotheken) die ALTE Version als .bak
        # behalten -> schützt gegen einen kaputten Schreibvorgang. Original bleibt
        # bis zum atomaren Tausch unangetastet. Nur eine LESBARE alte Version
        # wird zur .bak - sonst ersetzte Müll die letzte gute Sicherung.
        if backup and path.exists() and _read_json(path) is not None:
            try:
                path.with_suffix(path.suffix + ".bak").write_bytes(path.read_bytes())
            except OSError:
                pass
        tmp.replace(path)
    except OSError as e:
        # Platte voll: die halbe .tmp nicht liegen lassen (sie frisst den Rest)
        # und es ins Log schreiben - vorher ging das Speichern still verloren,
        # und niemand wusste nach dem Abend, warum der Stand alt war
        # (Extra-Prüfung 09.12.2026). Einmal je Datei, nicht bei jedem Klick.
        try:
            tmp.unlink(missing_ok=True)
        except (OSError, UnboundLocalError):
            pass
        if path.name not in _SCHREIBFEHLER:
            _SCHREIBFEHLER.add(path.name)
            from . import diag
            diag.log(f"SPEICHERN FEHLGESCHLAGEN: {path.name}: {e!r}")
    else:
        _SCHREIBFEHLER.discard(path.name)


_SCHREIBFEHLER: set = set()


# Würfelwerte im Charakterbogen: nicht nur W4-W12, sondern auch mit Zuschlag
# („W6+2", „W8-1") und für Schaden mehrere Würfel („2W6+1") - am Tisch stehen
# solche Werte auf jedem Bogen. Das „W" darf man weglassen: „6" wird zu „W6",
# „6+2" zu „W6+2" - am Handy tippt niemand gern Buchstaben.
WUERFEL_MUSTER = re.compile(r"^(\d{0,2})[wWdD]?(4|6|8|10|12)\s*([+-]\s*\d{1,2})?$")


def wuerfel_wert(v, mehrere: bool = False) -> str:
    """Prüft eine Würfelangabe und schreibt sie einheitlich. Unsinn wird zu "".
    ``mehrere`` erlaubt die Anzahl davor (2W6) - das gibt es nur beim Schaden."""
    roh = str(v or "").strip().replace(" ", "")
    if not roh:
        return ""
    m = WUERFEL_MUSTER.match(roh)
    if not m:
        return ""
    anzahl, seiten, zuschlag = m.group(1), m.group(2), (m.group(3) or "").replace(" ", "")
    if anzahl in ("", "0", "1"):
        anzahl = ""
    elif not mehrere:
        return ""
    return f"{anzahl}W{seiten}{zuschlag}"


SL_ANSICHT_SCHLUESSEL = ("collapsed", "panelAnordnung", "skin", "jokerStile", "reveal")


def _sl_ansicht_sauber(roh) -> dict:
    """Nur bekannte Schlüssel, nur Text, Länge gedeckelt - der Browser liefert
    die Werte so, wie er sie selbst speichert (JSON-Text bzw. Name)."""
    if not isinstance(roh, dict):
        return {}
    return {k: v[:20000] for k, v in roh.items()
            if k in SL_ANSICHT_SCHLUESSEL and isinstance(v, str)}


# So heißen Uploads (app.py /api/upload) - nichts anderes darf als Foto gelten.
BOGEN_FOTO = re.compile(r"^/uploads/[0-9a-f]{32}\.(png|jpe?g|gif|webp)$")


def _bogen_sauber(roh: dict) -> dict:
    """Charakterbogen vom Handy prüfen und begrenzen - er kommt ungefiltert vom
    Spieler, also Längen und Anzahlen deckeln und nur bekannte Felder behalten."""
    def txt(v, n=40):
        return str(v or "").strip()[:n]

    def zeilen(v, n=40, maxz=30):
        return [z for z in (txt(x, n) for x in (v if isinstance(v, list) else [])) if z][:maxz]

    # Zeilen-Längen großzügig: bei 40 Zeichen schnitt der Server Talente wie
    # „Kampfreflexe (+2 auf Erholung von Angeschlagen)" still ab - am Handy
    # stand nach dem Speichern „… von Angesc" (Nachtlauf 3, 16.12.2026).
    # Die Felder haben keine Zeichenbremse, also merkte das keiner beim Tippen.
    attr_roh = roh.get("attribute") if isinstance(roh.get("attribute"), dict) else {}
    attribute = {k: wuerfel_wert(attr_roh.get(k)) for k in ("ge", "ve", "wi", "st", "ko")}
    fert = []
    for f in (roh.get("fertigkeiten") if isinstance(roh.get("fertigkeiten"), list) else [])[:30]:
        if isinstance(f, dict) and txt(f.get("name")):
            fert.append({"name": txt(f.get("name"), 60), "wert": wuerfel_wert(f.get("wert"))})
    waffen = []
    for w in (roh.get("waffen") if isinstance(roh.get("waffen"), list) else [])[:12]:
        if isinstance(w, dict) and txt(w.get("name")):
            waffen.append({"name": txt(w.get("name"), 60),
                           # Nah- oder Fernkampf: davon haengt ab, wogegen man
                           # wuerfelt (Parade bzw. 4) - steht jetzt im Tipp.
                           "art": "fern" if w.get("art") == "fern" else "nah",
                           "fertigkeit": txt(w.get("fertigkeit"), 40),
                           "schaden": txt(w.get("schaden"), 30),
                           "info": txt(w.get("info"), 120)})
    bogen = {
        "parade": txt(roh.get("parade"), 6),
        "robustheit": txt(roh.get("robustheit"), 6),
        "panzer": txt(roh.get("panzer"), 6),
        "tempo": txt(roh.get("tempo"), 6),
        "rennen": wuerfel_wert(roh.get("rennen")),
        "attribute": attribute,
        "fertigkeiten": fert,
        "waffen": waffen,
        "talente": zeilen(roh.get("talente"), 160),
        "handicaps": zeilen(roh.get("handicaps"), 160),
        "ausruestung": zeilen(roh.get("ausruestung"), 160, 40),
    }
    # Foto vom Papierbogen (Kalle 10.11.2026): wer seinen Bogen auf Papier
    # führt, will ihn nicht abtippen. Nur ein eigener Upload, und das Feld nur,
    # wenn es eins gibt - alte Bögen und Sicherungen bleiben, wie sie waren.
    foto = roh.get("foto")
    if isinstance(foto, str) and BOGEN_FOTO.match(foto):
        bogen["foto"] = foto
    return bogen


# Steckbrief für den Reiter „Gruppe" (Kalle 28.11.2026): was die Mitspieler über
# einen Charakter wissen dürfen - bewusst ohne Werte und Geld („sonst zu
# transparent"). Der Spieler füllt ihn selbst aus; Längen gedeckelt.
STECKBRIEF_FELDER = {"volk": 40, "satz": 140, "aussehen": 600, "geschichte": 2000}


def _steckbrief_sauber(roh) -> dict:
    roh = roh if isinstance(roh, dict) else {}
    return {k: str(roh.get(k) or "").strip()[:n] for k, n in STECKBRIEF_FELDER.items()}



def _schluessel_uebernehmen(p: dict, jetzt: Optional[dict]) -> None:
    """Der Geräte-Schlüssel eines JETZT verbundenen Handys gilt weiter, auch
    wenn ein älterer Stand (Undo, Fortsetzen) einen anderen oder keinen hat -
    sonst stünde das Handy beim nächsten Verbinden ohne seine Figur da."""
    if jetzt and jetzt.get("schluessel"):
        p["schluessel"] = jetzt["schluessel"]


def _nachricht_an(target, player_id) -> bool:
    """Geht eine Nachricht mit diesem Ziel an diesen Spieler? Ziel ist "all",
    eine Spieler-ID oder eine Liste davon (Flüstern an mehrere)."""
    if target == "all":
        return True
    if not player_id:
        return False
    return target == player_id or (isinstance(target, list) and player_id in target)


def _nachrichten_kuerzen(nachrichten) -> list:
    """Alte Nachrichten wegwerfen - aber getrennt nach Art und Empfänger.
    Vorher galt EIN Topf mit 50 für alles: Kampf-Meldungen (jeder Treffer,
    jede Heilung, jedes Angriffsergebnis schreibt eine, oft zwei) und Mimi
    drückten nach einem längeren Kampf alle SL-Nachrichten aus dem ✉-Verlauf,
    und 50 Flüsterer an einen Spieler löschten den Verlauf aller anderen
    (Nachtlauf 2, 17.12.2026). Jetzt: von den Meldungen die letzten
    MAX_MELDUNGEN; von den SL-Nachrichten bleibt jede, die für irgendeinen
    Empfänger noch unter seinen letzten MAX_MESSAGES ist."""
    if not isinstance(nachrichten, list):
        return []
    behalten, meldungen, alle = [], 0, 0
    je_spieler: dict = {}
    for m in reversed(nachrichten):
        if not isinstance(m, dict):
            continue
        if m.get("sender") in ("kampf", "mimi"):
            meldungen += 1
            if meldungen <= MAX_MELDUNGEN:
                behalten.append(m)
            continue
        ziel = m.get("target")
        if ziel == "all":
            # Sieht jeder - zählt bei allen mit.
            if alle < MAX_MESSAGES:
                behalten.append(m)
            alle += 1
            continue
        ids = [t for t in (ziel if isinstance(ziel, list) else [ziel]) if isinstance(t, str)]
        if any(alle + je_spieler.get(t, 0) < MAX_MESSAGES for t in ids):
            behalten.append(m)
        for t in ids:
            je_spieler[t] = je_spieler.get(t, 0) + 1
    behalten.reverse()
    return behalten[-MAX_NACHRICHTEN:]


def _notiz_eintrag(e, i: int) -> Optional[dict]:
    """Ein Notiz-Eintrag {id, text, thema, erledigt}, bereinigt. Alte Einträge
    (reiner Text) bekommen eine feste ID aus ihrer Position - sonst hätte jedes
    Lesen neue IDs erfunden und ein offener ✎ am Handy ins Leere gezeigt."""
    if isinstance(e, str):
        e = {"text": e}
    if not isinstance(e, dict) or not isinstance(e.get("text"), str):
        return None
    text = e["text"].replace("\r\n", "\n").strip()[:MAX_NOTIZ_LAENGE]
    if not text:
        return None
    nid = e.get("id")
    nid = nid[:40] if isinstance(nid, str) and nid.strip() else f"alt{i}"
    thema = e.get("thema")
    thema = " ".join(thema.split())[:30] if isinstance(thema, str) else ""
    # Festes Thema „NSC" heißt seit 2.0.20 „Leute" (Kalle 22.11.2026: zu
    # technisch). Alte Einträge hier umbenennen - sonst stünden am Handy zwei
    # Reiter für dasselbe da.
    if thema.lower() == "nsc":
        thema = "Leute"
    # Aufträge, Eigentum, Schiff sind seit 06.12.2026 feste Themen. Wer sie
    # vorher selbst angelegt hatte („⚓ Schiff", „📜 Auftrag"), bekommt sie hier
    # umbenannt - sonst stünden zwei Reiter für dasselbe da.
    thema = FESTE_THEMEN.get(re.sub(r"^[\W_]+", "", thema).strip().lower(), thema)
    eintrag = {"id": nid, "text": text, "thema": thema, "erledigt": bool(e.get("erledigt"))}
    # Woher (z. B. SL-Nachricht, „📝 Merken") - damit dort „✓ In Notizen" steht.
    if isinstance(e.get("quelle"), str) and e["quelle"]:
        eintrag["quelle"] = e["quelle"][:40]
    # Gruppen-Notizen: wer sie geschrieben hat (Charakter), steht klein darunter.
    for feld in ("von", "vonId"):
        if isinstance(e.get(feld), str) and e[feld]:
            eintrag[feld] = e[feld][:60]
    # Wann (Gruppen-Notizen zeigen Schreiber + Uhrzeit, 16.11.2026).
    if isinstance(e.get("ts"), (int, float)) and e["ts"] > 0:
        eintrag["ts"] = int(e["ts"])
    # Zuletzt geändert („Alle" zeigt die frischesten Einträge, 28.11.2026).
    if isinstance(e.get("geaendert"), (int, float)) and e["geaendert"] > 0:
        eintrag["geaendert"] = int(e["geaendert"])
    felder = _notiz_felder(e.get("felder"))
    if felder:
        eintrag["felder"] = felder
    return eintrag


FESTE_THEMEN = {"schiff": "Schiff", "aufträge": "Aufträge", "auftraege": "Aufträge", "auftrag": "Aufträge",
                "eigentum": "Eigentum", "beute": "Beute"}


def _notiz_felder(wert) -> list:
    """Steckbrief-Felder [[Name, Wert], …] (Kalle 28.11.2026: Orte mit
    Exportschlager, „Was wir dort tun können" usw., dazu eigene Felder).
    Leere fallen weg - am Handy stehen die festen beim Bearbeiten trotzdem da."""
    if not isinstance(wert, list):
        return []
    aus, namen = [], set()
    for f in wert:
        if not (isinstance(f, (list, tuple)) and len(f) == 2 and all(isinstance(x, str) for x in f)):
            continue
        name = " ".join(f[0].split())[:MAX_NOTIZ_FELD_NAME]
        inhalt = f[1].replace("\r\n", "\n").strip()[:MAX_NOTIZ_FELD_WERT]
        if not name or not inhalt or name.lower() in namen:
            continue
        namen.add(name.lower())
        aus.append([name, inhalt])
        if len(aus) >= MAX_NOTIZ_FELDER:
            break
    return aus


def _notiz_groesse(e: dict) -> int:
    """Platz, den ein Eintrag braucht: Text plus Steckbrief-Felder - sonst
    passten über die Felder beliebig viele Zeichen an der Grenze vorbei."""
    return len(e["text"]) + sum(len(k) + len(v) for k, v in e.get("felder", []))


def _notizen_liste(wert) -> list:
    """Notizen als Liste von Einträgen. Bis 1.5.35 war es EIN Freitext (fühlte
    sich an wie eine .txt bearbeiten, Kalle 04.11.2026) - der wird beim Lesen
    zeilenweise in Einträge ohne Thema zerlegt, leere Zeilen fallen weg.
    Gespeichert wird die neue Form erst, wenn der Spieler etwas ändert."""
    if isinstance(wert, str):
        wert = [z for z in wert.replace("\r\n", "\n").split("\n")]
    if not isinstance(wert, list):
        return []
    liste, ids, summe = [], set(), 0
    for i, e in enumerate(wert[:MAX_NOTIZ_EINTRAEGE * 2]):
        e = _notiz_eintrag(e, i)
        if not e or summe + _notiz_groesse(e) > MAX_NOTIZEN:
            continue
        if e["id"] in ids:
            e["id"] = f"{e['id']}-{i}"
        ids.add(e["id"])
        summe += _notiz_groesse(e)
        liste.append(e)
        if len(liste) >= MAX_NOTIZ_EINTRAEGE:
            break
    return liste


# Teile der App, die der SL für seine Runde ein- und ausschalten kann
# (Kalle 08.11.2026: „was wir alles verwenden möchten – mit Toggle", z. B. nur
# Karten austeilen + Zonen, Würfeln/Treffer/Wunden am Tisch). Ausgeschaltet
# heißt nur ausgeblendet: Wunden, Bennies, Notizen bleiben gespeichert und sind
# beim Wiedereinschalten wieder da. Zusatz-Zustände und Spieler-Anfragen haben
# ihre alten eigenen Schalter (conditionsEnabled/requestsEnabled) behalten.
FUNKTIONEN = ("zonen", "timer", "angriff", "wunden", "bennies", "jokerlohn",
              "aufnahme", "notizen", "nachrichten", "boegen", "regeln", "geld", "schiff", "karte")



def protokoll_saeubern(text: str) -> str:
    """Was Gemini (der SL nimmt es, Kalle 02.12.2026) gern mitliefert, raus:
    Zitiermarken „[cite_start]…[cite: 12]" und ein Code-Block drumherum
    („```markdown" … „```"). Sonst stand beides in der Chronik, und der
    Titel aus „# …" wurde nicht erkannt, weil die erste Zeile „```" war."""
    text = re.sub(r"\[cite(?:_start|_end)?(?::[^\]]*)?\]", "", text)
    zeilen = [z for z in text.split("\n") if not re.match(r"\s*```", z)]
    return "\n".join(zeilen).strip()


# Kennungen sind immer Texte, Namen auch. Eine Liste als „id" (nur von Hand
# gebaute Nachrichten, kein Browser schickt so etwas) landete sonst z. B. per
# roster_upsert im Spielstand - danach scheiterte JEDES Verteilen des Stands
# („unhashable type") und auch das Fortsetzen nach dem Neustart: die App war
# für alle tot, bis jemand roster.json von Hand reparierte (Nachttest 07.12.2026).
_ID_FELDER = ("id", "combatantId", "activeId", "vonId", "characterId", "targetId", "groupId")
_TEXT_FELDER = ("name", "text", "label")


def _aktion_sauber(action) -> Optional[dict]:
    if not isinstance(action, dict):
        return None
    for f in _ID_FELDER:
        if f in action and action[f] is not None and not isinstance(action[f], str):
            return None
    if action.get("ids") is not None and not isinstance(action["ids"], list):
        return None
    if action.get("ids") and not all(isinstance(x, str) for x in action["ids"]):
        action = {**action, "ids": [x for x in action["ids"] if isinstance(x, str)]}
    for f in _TEXT_FELDER:
        v = action.get(f)
        if v is not None and not isinstance(v, str):
            # Zahl als Name geht (str), Listen/Objekte sind Müll.
            action = {**action, f: str(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None}
    return action

class Game:
    def __init__(self) -> None:
        # Darf NIE den Start verhindern - ohne Schreibrechte laeuft die Runde
        # eben nur im Speicher (Sichern schlaegt still fehl, siehe _write_json).
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

        self.roster: list[dict] = _lade_liste(ROSTER_FILE)
        self.bestiary: list[dict] = _lade_liste(BESTIARY_FILE)
        self.allies: list[dict] = _lade_liste(ALLIES_FILE)
        self.encounters: list[dict] = _lade_liste(ENCOUNTERS_FILE)
        # Wie die Bibliotheken dauerhaft und NICHT Teil der Sitzung: ein
        # „Verwerfen" beim Start oder ein Rückgängig darf kein Protokoll kosten.
        self.protokolle: list[dict] = _lade_liste(PROTOKOLLE_FILE)
        # 👥 Gruppen-Notizen: gehören keinem Charakter, sondern der Runde -
        # dauerhaft wie die Protokolle, ein „Verwerfen" beim Start kostet sie nicht.
        self.gruppen_notizen: list[dict] = _notizen_liste(_lade_liste(GRUPPEN_NOTIZEN_FILE))
        # Schreiber gelöschter 👥 Notizen (ID -> von/vonId/ts), damit Rückgängig
        # den echten Schreiber zurückbringt - nur im Speicher, wenige Einträge.
        self._geloeschte_gruppen_notizen: dict[str, dict] = {}
        # 👥 Gruppenkasse: wie die Gruppen-Notizen dauerhaft und kein Teil der
        # Sitzung - ein „Verwerfen" beim Start darf kein Geld kosten.
        self.gruppenkasse: dict = geld.kasse(_read_json(GRUPPENKASSE_FILE))
        # 👥 Unser Schiff: ebenso dauerhaft - das Schiff überlebt jeden Kampf.
        self.schiff: dict = schiff.sauber(_read_json(SCHIFF_FILE))
        # 🗺 Himmelskarte: auch dauerhaft - die Reise geht über alle Abende.
        self.karte: dict = karte.sauber(_read_json(KARTE_FILE))
        self.combatants: list[dict] = []
        self.players: list[dict] = []
        self.messages: list[dict] = []
        self.requests: list[dict] = []      # Spieler-Anfragen an den SL
        self.tv_image: Optional[dict] = None  # Bild großflächig auf dem TV/Beamer
        self.round: int = 0
        # Zählt jeden Kampfbeginn (Runde 0 -> 1). Die Handys springen damit
        # einmal je Kampf auf ⚔ Kampf und erkennen auch nach Neuladen, ob sie
        # diesen Kampf schon kannten (Kalle, 25.11.2026).
        self.kampf_nr: int = 0
        self.deck: list[dict] = engine.shuffle(engine.full_deck())
        self.discard: list[dict] = []
        self.phase: str = "idle"           # idle | running | gate
        self.active_id: Optional[str] = None
        self.timer_seconds: int = TIMER_STANDARD  # wird gleich aus Einstellungen überschrieben
        self.timer_ends_at: Optional[int] = None
        # Angeschlagen zu Zugbeginn (Kalle, 25.11.2026): die Uhr startet erst,
        # wenn die Erholungs-Probe entschieden ist - geschafft, Benny oder
        # verpatzt. Vorher lief sie ab der Freigabe, und wer erst würfelte,
        # hatte für den eigentlichen Zug kaum noch Zeit.
        self.probe_wartet_id: Optional[str] = None    # wessen Uhr auf die Probe wartet
        self.probe_verpatzt_id: Optional[str] = None  # wer sie in diesem Zug verpatzt hat
        self.joker_active: bool = False
        self.joker_flash: int = 0          # zählt bei jedem Joker-Zug hoch (für Effekt)
        # Letzter 🃏 Joker-Lohn: nr zählt hoch, die Handys spielen dann die Münze.
        self.joker_lohn: Optional[dict] = None
        self.reshuffle_next: bool = False  # nach Joker: vor nächster Runde komplett mischen
        self.sound_enabled: bool = True
        self.benny_start: int = 3          # Standard-Startwert je Wild Card
        self.sl_bennies: int = 0           # Benny-Pool des Spielleiters
        # ⏳ Countdown für alle (Kalle, 23.11.2026): „Schiff bricht · noch 3".
        # {"text": str, "runden": int} oder None. Zählt bei „Neue Runde" selbst
        # runter, bleibt bei 0 als „jetzt!" stehen, bis der SL ihn wegnimmt -
        # sonst verschwände der wichtigste Moment, bevor jemand ihn sieht.
        self.countdown: Optional[dict] = None
        # 🩹 Heilen-Runde nach dem Kampf (Kalle, 25.11.2026, Variante A): der SL
        # trägt K.O.-Probe, Heilen und Rast je Verletztem ein, die App würfelt
        # die Verletzungstabelle. None = keine Heilen-Runde offen.
        self.heilrunde: Optional[dict] = None
        self.auto_incap: bool = True       # zu viele Wunden -> automatisch K.O.
        self.statisten_ko: int = 1         # Statisten raus bei dieser Wunde (1-3); Standard = Regelbuch (1)
        self.conditions_enabled: bool = True   # Zusatz-Zustaende ueberhaupt verwenden?
        self.requests_enabled: bool = True     # duerfen Spieler ueberhaupt anfragen?
        # Optionale Kampfhilfen - der SL entscheidet (Stefan: „nur mit Option"):
        self.schaden_rechnen: bool = False      # Schaden eintippen, App rechnet mit Robustheit
        self.gruppen_karte: bool = False        # gleiche Statisten teilen sich eine Karte
        self.spieler_angriff: bool = True       # Spieler wählen am Handy selbst ihr Ziel (Probe)
        self.funktionen: dict = {k: True for k in FUNKTIONEN}
        self.benny_to_gm: bool = True      # Hausregel: Spieler-Benny -> SL-Pool
        self.auto_release: bool = False    # naechsten Zug ohne Klick freigeben
        # Gruppen: mehrere Figuren zusammenfassen und gemeinsam bewegen
        # ("die drei Orks ruecken vor"). Jede Figur traegt hoechstens eine
        # Gruppe (c["groupId"]); die Namen liegen hier.
        self.groups: list[dict] = []
        # Abgelaufene Dauer-Effekte, damit der SL einen Hinweis bekommt (nur
        # fluechtig, nicht gespeichert - nach einem Neustart ist das egal).
        self.effekt_meldungen: list[dict] = []

        # Dauerhafte SL-Voreinstellungen (letzter Timer-/Benny-Startwert bleibt Default).
        settings = _read_json(SETTINGS_FILE)
        if not isinstance(settings, dict):
            # Kaputte/fremde settings.json: lieber Standardwerte als ein Start,
            # der mit AttributeError abbricht.
            settings = {}
        roh = settings.get("timerSeconds", TIMER_STANDARD)
        self._timer_alt_anheben = (settings.get("timerStandard") != TIMER_STANDARD
                                   and roh == _TIMER_ALT)
        if self._timer_alt_anheben:
            roh = TIMER_STANDARD
        try:
            self.timer_seconds = max(1, min(600, int(roh)))
        except (TypeError, ValueError):
            self.timer_seconds = TIMER_STANDARD
        try:
            self.benny_start = max(0, min(20, int(settings.get("bennyStart", 3))))
        except (TypeError, ValueError):
            self.benny_start = 3
        self.auto_incap = bool(settings.get("autoIncap", True))
        try:
            self.statisten_ko = self._statisten_ko_aus(settings, STATISTEN_STANDARD)
        except (TypeError, ValueError):
            self.statisten_ko = STATISTEN_STANDARD
        self.conditions_enabled = bool(settings.get("conditionsEnabled", True))
        self.auto_release = bool(settings.get("autoRelease", False))
        self.requests_enabled = bool(settings.get("requestsEnabled", True))
        self.schaden_rechnen = bool(settings.get("schadenRechnen", False))
        self.gruppen_karte = bool(settings.get("gruppenKarte", False))
        self.spieler_angriff = bool(settings.get("spielerAngriff", True))
        gespeichert = settings.get("funktionen")
        if isinstance(gespeichert, dict):
            for k in FUNKTIONEN:
                if k in gespeichert:
                    self.funktionen[k] = bool(gespeichert[k])
        # Eigenes Rückseitenbild (vom SL hochgeladen, liegt nur in data/uploads -
        # kommt also nie ins öffentliche Repo oder Paket).
        # None = mitgeliefertes Standardbild, "gruen" = schlichte grüne Rückseite.
        rs = settings.get("rueckseiteBild")
        self.rueckseite_bild: Optional[str] = rs if _rueckseite_gueltig(rs) else None
        self.benny_to_gm = bool(settings.get("bennyToGm", True))
        # Ton-Schalter des SL: gehoert zu den Einstellungen, nicht zum Kampf.
        # Stand frueher nur in der Sitzung - nach „Verwerfen" war er wieder an.
        self.sound_enabled = bool(settings.get("soundEnabled", True))
        # Name des Kleingelds: Kalle kannte ihn am 18.11.2026 noch nicht -
        # darum einstellbar statt fest „Münzen".
        self.muenz_name: str = geld.muenz_name(settings.get("muenzName"))
        # Ansicht des SL-Laptops (Panel-Anordnung, aufgeklappte Panels, Design,
        # Joker-/Aufdeck-Stil). Der Browser merkt sich das pro ADRESSE - startet
        # die App einmal auf Port 8001 statt 8000, sah alles zurueckgesetzt aus.
        # Darum hier zusaetzlich eine Kopie, die der Browser bei Bedarf uebernimmt.
        self.sl_ansicht: dict = _sl_ansicht_sauber(settings.get("slAnsicht"))

        # Gab es beim Start eine frühere Sitzung auf Platte? (für "Fortsetzen?")
        self.resume_available: bool = SESSION_FILE.exists()

        # Mehrstufiges Rückgängig: Stapel vollständiger Zustands-Kopien.
        self._history: list[dict] = []
        self._history_cap = 40

    # --- Undo / Verlauf ------------------------------------------------------

    # Felder, die eine Aktion verändern kann und die für Undo gesichert werden.
    _SNAPSHOT_FIELDS = (
        "combatants", "players", "messages", "round", "deck", "discard",
        "roster", "bestiary", "allies", "encounters", "groups",
        "phase", "active_id", "timer_seconds", "timer_ends_at", "joker_active",
        "sound_enabled", "benny_start", "sl_bennies", "reshuffle_next",
        "requests", "tv_image", "countdown", "probe_wartet_id", "probe_verpatzt_id", "heilrunde",
    )

    def _capture(self) -> dict:
        return {f: copy.deepcopy(getattr(self, f)) for f in self._SNAPSHOT_FIELDS}

    def _restore(self, snap: dict) -> None:
        # Wer JETZT verbunden ist, ist keine Spielhandlung - das darf Undo nicht
        # zurückdrehen. Sonst galt nach einem Undo über einen Wiederbeitritt
        # hinweg die alte, längst getrennte Spieler-ID als „verbunden", und der
        # Spieler stand vor seinem eigenen Charakter mit „wird gespielt".
        jetzt = {p["id"]: p for p in self.players}
        # Was die SPIELER selbst pflegen (Notizen, Charakterbogen, Rückseite),
        # ist kein Spielzug des SL und darf sein ↶ nicht mitnehmen. Vorher
        # stellte Rückgängig die ganze Charakterliste von VOR der letzten
        # SL-Aktion wieder her - eine Notiz oder ein Bogen, die ein Handy
        # seitdem gespeichert hatte, war still weg (Stresstest 04.11.2026).
        # Geld genauso: jede Buchung steht im Verlauf, ein ↶ des SL soll sie
        # nicht still wegnehmen (Fehlbuchung = Gegenbuchung).
        spieler_felder = ("notizen", "bogen", "rueckseite", "geld", "geldVerlauf", "faterSteine", "steckbrief")
        eigen_roster = {r.get("id"): {f: r[f] for f in spieler_felder if f in r}
                        for r in self.roster if isinstance(r, dict)}
        eigen_figur = {c.get("id"): {f: c[f] for f in ("bogen", "rueckseite") if f in c}
                       for c in self.combatants}
        for f, v in snap.items():
            setattr(self, f, copy.deepcopy(v))
        for r in self.roster:
            if isinstance(r, dict) and r.get("id") in eigen_roster:
                for f in spieler_felder:
                    r.pop(f, None)
                r.update(eigen_roster[r["id"]])
        for c in self.combatants:
            if c.get("id") in eigen_figur:
                c.update(eigen_figur[c["id"]])
        for p in self.players:
            p["connected"] = bool(jetzt.get(p["id"], {}).get("connected"))
            _schluessel_uebernehmen(p, jetzt.get(p["id"]))
        # Verbundene Geräte, die es im alten Stand noch nicht gab, bleiben
        # angemeldet (ohne Figur) - sie wählen ihren Charakter einfach neu.
        bekannt = {p["id"] for p in self.players}
        self.players += [copy.deepcopy(p) for pid, p in jetzt.items()
                         if pid not in bekannt and p.get("connected")]
        self._verbundene_behalten_figur()

    def _verbundene_behalten_figur(self) -> None:
        """Nach ↶: wer JETZT mit einem Charakter verbunden ist, behält seine
        Figur. Trat ein Handy erst nach dem zurückgeholten Stand bei, fehlte
        seine Figur danach - mitten im Kampf stand der Spieler wieder vor der
        Beitrittsseite (Durchleuchtung 10.11.2026). Beitreten ist kein Spielzug
        des SL. Die Figur kommt ohne Karte zurück, wie bei einem Nachzügler."""
        for p in self.players:
            if not p.get("connected") or any(c.get("playerId") == p["id"] for c in self.combatants):
                continue
            cid = p.get("characterId")
            char = next((r for r in self.roster if isinstance(r, dict) and r.get("id") == cid), None)
            if not char:
                continue
            figur = next((c for c in self.combatants if c.get("characterId") == cid), None)
            if figur is None:
                self.add_combatant_from_character(char, p["id"], player_name=p.get("name", ""))
                continue
            alt = next((x for x in self.players if x["id"] == figur.get("playerId")), None)
            if not (alt and alt.get("connected")):
                figur["playerId"] = p["id"]
                figur["playerName"] = p.get("name", "")

    def _in_verlauf(self, char: dict, felder: Optional[dict] = None) -> None:
        """Was ein SPIELER an seinem Charakter pflegt, auch in alle
        Rückgängig-Stände eintragen - sonst nimmt das ↶ des SL es wieder weg,
        obwohl es nie sein Spielzug war. So geschehen (Durchleuchtung
        10.11.2026): Spieler legt sich am Handy einen Charakter an, füllt den
        Bogen, der SL drückt ↶ über eine Aktion von davor - Charakter samt
        Bogen und Notizen aus der Liste gelöscht, auch auf der Platte.
        Ohne ``felder``: der Charakter selbst (neu angelegt) fehlt dort noch.
        Mit ``felder`` (Talente, Glück, Bild): am Charakter und an seiner Figur."""
        for snap in self._history:
            roster = snap.get("roster")
            if not isinstance(roster, list):
                continue
            alt = next((r for r in roster if isinstance(r, dict) and r.get("id") == char.get("id")), None)
            if alt is None:
                roster.append(copy.deepcopy(char))
            elif felder:
                alt.update(copy.deepcopy(felder))
            if felder:
                for c in snap.get("combatants") or []:
                    if c.get("characterId") == char.get("id"):
                        c.update(copy.deepcopy(felder))

    def _push_history(self) -> None:
        self._history.append(self._capture())
        if len(self._history) > self._history_cap:
            self._history.pop(0)

    # --- Persistenz ----------------------------------------------------------

    def save_roster(self) -> None:
        _write_json(ROSTER_FILE, self.roster, backup=True)

    def save_bestiary(self) -> None:
        _write_json(BESTIARY_FILE, self.bestiary, backup=True)

    def save_allies(self) -> None:
        _write_json(ALLIES_FILE, self.allies, backup=True)

    def save_encounters(self) -> None:
        _write_json(ENCOUNTERS_FILE, self.encounters, backup=True)

    def save_protokolle(self) -> None:
        _write_json(PROTOKOLLE_FILE, self.protokolle, backup=True)

    def save_gruppen_notizen(self) -> None:
        _write_json(GRUPPEN_NOTIZEN_FILE, self.gruppen_notizen, backup=True)

    def save_settings(self) -> None:
        """Sichert die dauerhaften Voreinstellungen (Timer-/Benny-Startwert)."""
        _write_json(SETTINGS_FILE, {
            "timerSeconds": self.timer_seconds,
            "timerStandard": TIMER_STANDARD,
            "bennyStart": self.benny_start,
            "autoIncap": self.auto_incap,
            "statistenKo": self.statisten_ko,
            "statistenStandard": STATISTEN_STANDARD,
            "bennyToGm": self.benny_to_gm,
            "conditionsEnabled": self.conditions_enabled,
            "requestsEnabled": self.requests_enabled,
            "autoRelease": self.auto_release,
            "soundEnabled": self.sound_enabled,
            "slAnsicht": self.sl_ansicht,
            "schadenRechnen": self.schaden_rechnen,
            "gruppenKarte": self.gruppen_karte,
            "spielerAngriff": self.spieler_angriff,
            "funktionen": self.funktionen,
            "rueckseiteBild": self.rueckseite_bild,
            "muenzName": self.muenz_name,
        })

    def save_gruppenkasse(self) -> None:
        _write_json(GRUPPENKASSE_FILE, self.gruppenkasse, backup=True)

    def save_schiff(self) -> None:
        _write_json(SCHIFF_FILE, self.schiff, backup=True)

    def save_karte(self) -> None:
        _write_json(KARTE_FILE, self.karte, backup=True)

    def export_data(self) -> dict:
        """Alles Dauerhafte (Charaktere + Bibliotheken + Begegnungen + Einstellungen)
        in einem Objekt – für die Sicherung."""
        return {
            "type": "sundered-skies-backup", "version": 1,
            "roster": self.roster, "bestiary": self.bestiary,
            "allies": self.allies, "encounters": self.encounters,
            "protokolle": self.protokolle,
            "gruppenNotizen": self.gruppen_notizen,
            "gruppenkasse": self.gruppenkasse,
            "schiff": self.schiff,
            "karte": self.karte,
            # ALLE Einstellungen des Tisches. Bis 2.0.6 nur die ersten vier:
            # nach einem Laptop-Umzug waren Spielmodus (🎛), Hausregeln und
            # Kartenrückseite wieder auf Anfang (Durchleuchtung 10.11.2026).
            # Nicht dabei: die Ansicht des SL-Laptops (gehört zum Gerät).
            "settings": {"bennyStart": self.benny_start,
                         "autoIncap": self.auto_incap,
                         "statistenKo": self.statisten_ko,
                         "statistenStandard": STATISTEN_STANDARD,
                         "timerSeconds": self.timer_seconds,
                         "bennyToGm": self.benny_to_gm,
                         "conditionsEnabled": self.conditions_enabled,
                         "requestsEnabled": self.requests_enabled,
                         "autoRelease": self.auto_release,
                         "soundEnabled": self.sound_enabled,
                         "schadenRechnen": self.schaden_rechnen,
                         "gruppenKarte": self.gruppen_karte,
                         "spielerAngriff": self.spieler_angriff,
                         "funktionen": dict(self.funktionen),
                         "muenzName": self.muenz_name,
                         "rueckseiteBild": self.rueckseite_bild},
        }

    @staticmethod
    def _gepruefte_liste(roh) -> tuple[list, int]:
        """Nur Eintraege mit brauchbarem Namen uebernehmen. Eine kaputte oder
        fremde Datei soll die Charakterliste nicht mit Muell fuellen -
        Importieren ERSETZT sie schliesslich."""
        gut, verworfen = [], 0
        gesehen: set = set()
        for e in roh:
            if isinstance(e, dict) and isinstance(e.get("name"), str) and e["name"].strip():
                # Ohne (eindeutige) ID warf der naechste Beitritt mit KeyError -
                # dann kam KEIN Spieler mehr an seinen Charakter (Datei von Hand
                # gebaut oder aus einem anderen Werkzeug).
                if not isinstance(e.get("id"), str) or not e["id"] or e["id"] in gesehen:
                    e = {**e, "id": _new_id("imp")}
                gesehen.add(e["id"])
                gut.append(e)
            else:
                verworfen += 1
        return gut, verworfen

    def import_data(self, data: dict) -> dict:
        """Stellt eine Sicherung wieder her (ersetzt Charaktere + Bibliotheken +
        Begegnungen). Laufender Kampf bleibt unberührt.

        Rueckgabe: Bericht, was uebernommen und was verworfen wurde - damit der
        SL nicht raten muss, ob die Datei wirklich gepasst hat."""
        bericht: dict = {"ok": False, "uebernommen": {}, "verworfen": 0, "fehler": None}
        if not isinstance(data, dict):
            bericht["fehler"] = "Das ist keine Sicherungsdatei."
            return bericht

        touched = False
        felder = (("roster", "Charaktere", self.save_roster),
                  ("bestiary", "Gegner-Vorlagen", self.save_bestiary),
                  ("allies", "Verbündeten-Vorlagen", self.save_allies),
                  ("encounters", "Begegnungen", self.save_encounters),
                  ("protokolle", "Protokolle", self.save_protokolle))
        for schluessel, anzeige, sichern in felder:
            roh = data.get(schluessel)
            if not isinstance(roh, list):
                continue
            gut, schlecht = self._gepruefte_liste(roh)
            setattr(self, schluessel, gut)
            sichern()
            bericht["uebernommen"][anzeige] = len(gut)
            bericht["verworfen"] += schlecht
            touched = True
        if isinstance(data.get("gruppenNotizen"), list):
            self.gruppen_notizen = _notizen_liste(data["gruppenNotizen"])
            self.save_gruppen_notizen()
            bericht["uebernommen"]["Gruppen-Notizen"] = len(self.gruppen_notizen)
            touched = True
        if isinstance(data.get("gruppenkasse"), dict):
            self.gruppenkasse = geld.kasse(data["gruppenkasse"])
            self.save_gruppenkasse()
            bericht["uebernommen"]["Gruppenkasse"] = 1
            touched = True
        if isinstance(data.get("schiff"), dict):
            self.schiff = schiff.sauber(data["schiff"])
            self.save_schiff()
            bericht["uebernommen"]["Schiff"] = 1
            touched = True
        if isinstance(data.get("karte"), dict):
            self.karte = karte.sauber(data["karte"])
            self.save_karte()
            bericht["uebernommen"]["Himmelskarte"] = 1
            touched = True
        s = data.get("settings")
        if isinstance(s, dict):
            try:
                self.benny_start = max(0, min(20, int(s.get("bennyStart", self.benny_start))))
                self.timer_seconds = max(1, min(600, int(s.get("timerSeconds", self.timer_seconds))))
            except (TypeError, ValueError):
                pass
            self.auto_incap = bool(s.get("autoIncap", self.auto_incap))
            try:
                self.statisten_ko = self._statisten_ko_aus(s, self.statisten_ko)
            except (TypeError, ValueError):
                pass
            # Nur was in der Sicherung steht - alte Sicherungen (bis 2.0.6)
            # kennen diese Schalter nicht und lassen sie, wie sie sind.
            for schluessel, feld in (("bennyToGm", "benny_to_gm"), ("conditionsEnabled", "conditions_enabled"),
                                     ("requestsEnabled", "requests_enabled"), ("autoRelease", "auto_release"),
                                     ("soundEnabled", "sound_enabled"), ("schadenRechnen", "schaden_rechnen"),
                                     ("gruppenKarte", "gruppen_karte"), ("spielerAngriff", "spieler_angriff")):
                if isinstance(s.get(schluessel), bool):
                    setattr(self, feld, s[schluessel])
            if isinstance(s.get("funktionen"), dict):
                for k in FUNKTIONEN:
                    if isinstance(s["funktionen"].get(k), bool):
                        self.funktionen[k] = s["funktionen"][k]
                bericht["uebernommen"]["Einstellungen"] = 1
            if isinstance(s.get("muenzName"), str):
                self.muenz_name = geld.muenz_name(s["muenzName"])
            if "rueckseiteBild" in s:
                rs = s["rueckseiteBild"]
                self.rueckseite_bild = rs if _rueckseite_gueltig(rs) else None
            self.save_settings()
            touched = True

        if not touched:
            bericht["fehler"] = ("In der Datei stand nichts Verwertbares "
                                 "(weder Charaktere noch Bibliotheken).")
            return bericht
        # Die Rückgängig-Stände kennen noch die Listen von VOR dem Einspielen.
        # Ein ↶ danach (eigentlich für den letzten Kampfschritt gedacht) holte
        # sonst Charaktere, Bibliotheken und Begegnungen von vorher zurück und
        # schrieb sie auf die Platte - die zurückgeholte Sicherung war still
        # halb weg, Notizen/Kasse aber blieben aus ihr (Nachtlauf 11.12.2026).
        # Das Einspielen ist kein Spielzug: in alle Stände übernehmen.
        ersetzt = [s for s, _a, _f in felder if isinstance(data.get(s), list) and s in self._SNAPSHOT_FIELDS]
        for snap in self._history:
            for f in ersetzt + ["timer_seconds", "sound_enabled", "benny_start"]:
                snap[f] = copy.deepcopy(getattr(self, f))
        bericht["ok"] = True
        return bericht

    def save_session(self) -> None:
        # Solange die alte Sitzung auf „Fortsetzen?" wartet, NICHT überschreiben.
        # Sonst meldeten sich nach einem Neustart die Handys automatisch wieder an
        # (Beitritt speichert) - schneller, als der SL klicken kann - und der
        # gespeicherte Kampf war durch den fast leeren Neustart-Stand ersetzt.
        if self.resume_available:
            return
        _write_json(SESSION_FILE, {
            "combatants": self.combatants,
            "players": [{**p, "connected": False} for p in self.players],
            "messages": self.messages,
            "requests": self.requests,
            "tvImage": self.tv_image,
            "round": self.round,
            "kampfNr": self.kampf_nr,
            "deck": self.deck,
            "discard": self.discard,
            "phase": self.phase,
            "activeId": self.active_id,
            "timerSeconds": self.timer_seconds,
            "jokerActive": self.joker_active,
            "reshuffleNext": self.reshuffle_next,
            "soundEnabled": self.sound_enabled,
            "bennyStart": self.benny_start,
            "slBennies": self.sl_bennies,
            "groups": self.groups,
            "countdown": self.countdown,
            "heilrunde": self.heilrunde,
        })

    def resume_session(self) -> bool:
        data = _read_json(SESSION_FILE)
        if not isinstance(data, dict) or not data:
            # Unlesbare Sitzung (Strom weg beim Speichern): Fortsetzen geht
            # nicht - dann wenigstens die Abfrage beenden. Sonst blieb sie
            # stehen, Spieler-Aktionen zählten nicht, und gespeichert wurde
            # den ganzen Abend nichts (save_session wartet auf die Antwort).
            self.resume_available = False
            return False
        self.combatants = data.get("combatants", [])
        for c in self.combatants:
            merged = default_status()
            merged.update(c.get("status") or {})
            c["status"] = merged
            # Neue Felder für ältere Sitzungen nachziehen.
            c.setdefault("zone", DEFAULT_ZONE)
            c.setdefault("ran", False)
            c.setdefault("moved", False)
            c.setdefault("image", None)
            c.setdefault("rueckseite", None)
            c.setdefault("draw", None)
            c.setdefault("benched", False)
            c.setdefault("ally", False)
            c.setdefault("note", "")
            c.setdefault("anon", False)
            c.setdefault("groupId", None)
        self.groups = data.get("groups", [])
        # Verwaiste Zuordnungen loesen (Gruppe geloescht, Figur blieb).
        gueltig = {g["id"] for g in self.groups}
        for c in self.combatants:
            if c.get("groupId") not in gueltig:
                c["groupId"] = None
        # Handys, die sich vor dem „Fortsetzen" schon wieder angemeldet haben,
        # bleiben verbunden - sonst galten sie als weg, und ihr Charakter war
        # für jedes andere Gerät frei zum Übernehmen.
        jetzt = {p["id"]: p for p in self.players if p.get("connected")}
        self.players = data.get("players", [])
        for p in self.players:
            p["connected"] = p["id"] in jetzt
            _schluessel_uebernehmen(p, jetzt.get(p["id"]))
        bekannt = {p["id"] for p in self.players}
        self.players += [p for pid, p in jetzt.items() if pid not in bekannt]
        self.requests = data.get("requests", [])
        self.tv_image = data.get("tvImage")
        self.messages = _nachrichten_kuerzen(data.get("messages", []))
        self.round = data.get("round", 0)
        self.kampf_nr = data.get("kampfNr", 0)
        self.deck = data.get("deck") or engine.shuffle(engine.full_deck())
        self.discard = data.get("discard", [])
        self.phase = "gate" if data.get("phase") == "running" else data.get("phase", "idle")
        self.active_id = data.get("activeId")
        self.timer_seconds = data.get("timerSeconds", TIMER_STANDARD)
        # Alte Sitzung mit der alten Standard-6 → wie in den Einstellungen anheben.
        if getattr(self, "_timer_alt_anheben", False) and self.timer_seconds == _TIMER_ALT:
            self.timer_seconds = TIMER_STANDARD
        self.timer_ends_at = None  # Timer läuft nach Neustart nicht weiter.
        self.joker_active = data.get("jokerActive", False)
        self.reshuffle_next = data.get("reshuffleNext", False)
        # (Ton kommt aus den Einstellungen, nicht aus der alten Sitzung.)
        self.benny_start = data.get("bennyStart", 3)
        self.sl_bennies = data.get("slBennies", 0)
        self.countdown = _countdown_sauber(data.get("countdown"))
        hr = data.get("heilrunde")
        self.heilrunde = hr if isinstance(hr, dict) and isinstance(hr.get("e"), dict) else None
        self.resume_available = False
        self._fortgesetzt_um = time.monotonic()
        # Was die Spieler selbst pflegen, gilt vom Charakter: Bogen, Talente,
        # Rückseite und Bild durften sie schon VOR dem Fortsetzen speichern (dann am
        # Charakter, die gespeicherte Sitzung bleibt unberührt) - die Figur aus
        # der Datei trüge sonst den alten Stand und überschriebe ihn.
        roster = {r.get("id"): r for r in self.roster if isinstance(r, dict)}
        for c in self.combatants:
            char = roster.get(c.get("characterId"))
            if char:
                for f in ("bogen", "rueckseite", "talents", "gluck", "grosses_gluck", "image"):
                    if f in char:
                        c[f] = copy.deepcopy(char[f])
        for c in self.combatants:
            c.setdefault("bennies", self.benny_start if c.get("isWildCard") else 0)
            c.setdefault("gluck", False)
            c.setdefault("grosses_gluck", False)
        return True

    def spieler_bekannt(self, player_id: Optional[str]) -> bool:
        """Kennt dieser Server das Gerät - aus der laufenden Sitzung oder aus der
        gespeicherten, die noch auf „Fortsetzen" wartet? Für das STILLE
        Wiederbeitreten: ein Browser mit gemerkter ID aus einer ganz anderen
        Installation (alter Test, anderer Laptop) soll nicht ungefragt als Gast
        auftauchen (so geschehen: „Probe Schnell" im frisch entpackten 1.4.2)."""
        if not player_id:
            return False
        if any(p.get("id") == player_id for p in self.players):
            return True
        if self.resume_available:
            gespeichert = _read_json(SESSION_FILE)
            spieler = gespeichert.get("players") if isinstance(gespeichert, dict) else None
            return any(isinstance(p, dict) and p.get("id") == player_id for p in spieler or [])
        return False

    def saved_session_info(self) -> Optional[dict]:
        """Kurzinhalt der wartenden Sitzung fürs „Fortsetzen?"-Kärtchen (Runde,
        Helden, Gegner, Speicherzeit) - sonst wusste der SL nicht, was er
        verwirft. Unlesbar/leer: None, dann zeigt die Karte nur die Knöpfe."""
        if not self.resume_available:
            return None
        key = (SESSION_FILE.stat().st_mtime_ns if SESSION_FILE.exists() else 0)
        if getattr(self, "_info_cache", (None,))[0] == key:
            return self._info_cache[1]
        info = None
        data = _read_json(SESSION_FILE)
        if isinstance(data, dict) and data:
            fig = [c for c in data.get("combatants") or [] if isinstance(c, dict)]
            helden = [str(c.get("name", "?")) for c in fig
                      if c.get("kind") == "player" or c.get("ally")]
            gegner = [c for c in fig if c.get("kind") == "npc" and not c.get("ally")]
            runde = data.get("round")
            info = {"runde": runde if isinstance(runde, int) else 0,
                    "helden": helden[:6], "heldenMehr": max(0, len(helden) - 6),
                    "gegner": len(gegner),
                    "zeit": int(key / 1e6)}
        self._info_cache = (key, info)
        return info

    def discard_saved_session(self) -> None:
        """Fängt eine frische Sitzung an, ohne die alte zu laden."""
        try:
            SESSION_FILE.unlink(missing_ok=True)
        except OSError:
            pass
        self.resume_available = False

    # --- Helfer --------------------------------------------------------------

    @staticmethod
    def _statisten_ko_aus(quelle: dict, sonst: int) -> int:
        """„Statisten raus bei" aus Einstellungen/Sicherung. Bis 2.0.94 war 3
        der Standard und wurde immer mitgespeichert - ohne Merker bliebe jeder
        alte Tisch bei der 3, auch wenn sie nie jemand gewählt hat. Fehlt
        „statistenStandard", wird die alte 3 darum einmal zum Regelbuch-Wert;
        eine danach gewählte 3 bleibt (wie beim Timer-Standard)."""
        if "statistenKo" not in quelle:
            return sonst
        wert = max(1, min(3, int(quelle["statistenKo"])))
        if wert == 3 and quelle.get("statistenStandard") != STATISTEN_STANDARD:
            return STATISTEN_STANDARD
        return wert

    def _combatant(self, cid: str) -> Optional[dict]:
        return next((c for c in self.combatants if c["id"] == cid), None)

    @staticmethod
    def _edge_bonus(src: dict) -> int:
        """Benny-Bonus aus Glück (+1) / Großes Glück (+2)."""
        if src.get("grosses_gluck"):
            return 2
        if src.get("gluck"):
            return 1
        return 0

    def _starting_bennies(self, src: dict) -> int:
        return self.benny_start + self._edge_bonus(src)

    def _gruppenschluessel(self, c: dict):
        """Nur bei eingeschalteter Gruppenkarte: Statisten (keine Wild Cards)
        derselben Seite mit gleichem Namen („Ork 1" … „Ork 11") gehören zusammen."""
        if not self.gruppen_karte or c.get("kind") != "npc" or c.get("isWildCard"):
            return None
        return (bool(c.get("ally")), self._grundname(c.get("name", "")))

    def kartengruppe(self, c: Optional[dict]) -> list:
        """Alle Figuren, die mit ``c`` eine Gruppenkarte teilen (inkl. ``c``)."""
        if not c or not c.get("card") or not self._gruppenschluessel(c):
            return [c] if c else []
        kid = c["card"].get("id")
        return [x for x in self.combatants if x.get("card") and x["card"].get("id") == kid
                and self._gruppenschluessel(x) == self._gruppenschluessel(c)]

    def _resort(self) -> None:
        order = engine.sort_order(self.combatants)
        pos = {cid: i for i, cid in enumerate(order)}
        self.combatants.sort(key=lambda c: pos[c["id"]])

    def _karte_ablegen(self, c: dict) -> None:
        """Karte einer Figur auf den Ablagestapel. Nicht bei einer Gruppenkarten-
        KOPIE: die Karte liegt einmal beim Ersten der Gruppe - zweimal abgelegt
        waere sie doppelt im Deck (fiel auf, als ausgeschaltete Gegner beim
        Austeilen automatisch verschwanden)."""
        if c.get("card") and not c.get("karteGeteilt"):
            # Teilen sich andere die Karte noch (Gruppenkarte), übernimmt die
            # erste Kopie sie. Sonst lag die Karte im Stapel UND vor „Ork 2"
            # - beim nächsten Mischen konnte sie ein Zweiter ziehen (Nachtlauf
            # 12.12.2026: „Wolf 1" pausiert, Wolf 2 hielt den Joker weiter).
            kopie = next((x for x in self.combatants if x is not c and x.get("karteGeteilt")
                          and x.get("card") and x["card"].get("id") == c["card"].get("id")), None)
            if kopie is not None:
                kopie["karteGeteilt"] = False
            else:
                self.discard.append(c["card"])
        c["karteGeteilt"] = False

    def _collect_cards(self, ausser: Optional[set] = None) -> None:
        for c in self.combatants:
            if ausser and c["id"] in ausser:
                continue        # wartet ab und behält die Karte (siehe _deal)
            # Mitglieder einer Gruppenkarte tragen nur eine KOPIE - die Karte
            # liegt einmal beim ersten der Gruppe und kommt nur einmal auf den Stapel.
            if c.get("card") and not c.get("karteGeteilt"):
                self.discard.append(c["card"])
            c["karteGeteilt"] = False
            c["card"] = None
            c["draw"] = None
            c["held"] = False
            c["done"] = False
            c["revealed"] = False

    # --- Serialisierung für Clients -----------------------------------------

    def _tarnname(self, c: dict) -> str:
        """Unleserlicher Platzhalter statt des echten Gegnernamens.

        Der echte Name verlaesst den Laptop damit gar nicht erst - blosses
        Weichzeichnen im Browser waere nur Kosmetik. Aus der Figuren-ID
        abgeleitet, damit er bei jeder Aktualisierung gleich bleibt (sonst
        flackert die Zeile bei jedem Zustands-Update)."""
        roh = hashlib.md5(c["id"].encode("utf-8")).hexdigest()
        laenge = max(4, min(11, len(c.get("name") or "")))
        ab = "abcdefghijklmnopqrstuvwxyz"
        return "".join(ab[int(roh[i * 2:i * 2 + 2], 16) % 26] for i in range(laenge)).capitalize()

    def _fuer_spieler(self, combatants: list[dict]) -> list[dict]:
        """Gegner unkenntlich machen: Tarnname statt echtem Namen, Bild als
        'verdeckt' markiert. Verbuendete und Spielerfiguren bleiben normal -
        die eigene Seite soll man ja erkennen."""
        raus = []
        for c in combatants:
            feind = c.get("kind") == "npc" and not c.get("ally")
            if c.get("note"):
                # SL-Notiz („flieht bei 2 Wunden", „Boss erst in Runde 2
                # aufdecken") zeigt nur der Laptop - sie ging aber bis 2.0.0 an
                # jedes Handy und den Beamer mit (Komplett-Test 04.11.2026).
                c = {k: v for k, v in c.items() if k != "note"}
            if c.get("kind") == "npc" and c.get("wegstecken"):
                # Ob ein Gegner gerade wegstecken könnte, geht nur den SL an.
                c = {k: v for k, v in c.items() if k != "wegstecken"}
            if feind and (c.get("anon") or c.get("spielwerte")):
                kopie = dict(c)
                # Spielwerte der Gegner sind Spickzettel des SL - am Handy
                # verrieten sie Angriffe und Sonderfähigkeiten.
                kopie.pop("spielwerte", None)
                if c.get("anon"):
                    kopie["name"] = self._tarnname(c)
                    kopie["anon"] = True         # Client zeichnet das weich
                raus.append(kopie)
            else:
                raus.append(c)
        return raus

    def nachrichten_fuer(self, player_id: str | None) -> list[dict]:
        """Nachrichten, die EIN Handy sehen darf: an alle plus die an diesen
        Spieler. Geflüstertes an andere bleibt auf dem Server - nur im Handy
        ausblenden reichte nicht, im Entwicklerwerkzeug stand sonst alles."""
        return [m for m in self.messages if _nachricht_an(m.get("target"), player_id)]

    # --- Spielabend-Protokolle ------------------------------------------------
    # Der SL fügt das fertige Protokoll (aus Claude, siehe Aufnahme-Panel) ein
    # und gibt es frei, wann ER will. Im Zustand stehen nur Titel und Stand: der
    # Text (1–2 Seiten je Abend) ginge sonst bei JEDEM Update an jedes Handy.
    # Die Handys holen ihn einzeln über /api/protokoll/<id>.

    def protokoll_liste(self, fuer_spieler: bool) -> list[dict]:
        return [{"id": p["id"], "name": p.get("name", ""), "datum": p.get("datum", ""),
                 "freigegeben": bool(p.get("freigegeben")), "stand": p.get("stand", 0),
                 "zeichen": len(p.get("text") or "")}
                for p in self.protokolle
                if isinstance(p, dict) and p.get("id") and (not fuer_spieler or p.get("freigegeben"))]

    def protokoll_text(self, pid: str, fuer_spieler: bool) -> Optional[dict]:
        """Ganzes Protokoll - für Spieler nur, wenn freigegeben. Unfreigegebenes
        bleibt auf dem Laptop (nur im Handy ausblenden reichte nicht)."""
        p = next((x for x in self.protokolle if isinstance(x, dict) and x.get("id") == pid), None)
        if not p or (fuer_spieler and not p.get("freigegeben")):
            return None
        return {"id": p["id"], "name": p.get("name", ""), "datum": p.get("datum", ""),
                "text": p.get("text") or "", "stand": p.get("stand", 0),
                "freigegeben": bool(p.get("freigegeben"))}

    def protokoll_vorher(self, start_ms: Optional[int]) -> Optional[dict]:
        """Das Protokoll des Abends VOR einer Aufnahme (für den Prompt: „was
        bisher geschah" - Namen, Orte und offene Fäden bleiben so gleich).
        Vor der Aufnahme angelegt; alte Protokolle ohne Anlegezeit zählen, wenn
        ihr Datum vor dem Aufnahmetag liegt."""
        if not start_ms:
            return None
        tag = time.strftime("%Y-%m-%d", time.localtime(start_ms / 1000))
        for p in self.protokolle:     # neuestes zuerst
            if not isinstance(p, dict) or not (p.get("text") or "").strip():
                continue
            erstellt = p.get("erstellt")
            if (erstellt and erstellt < start_ms) or (not erstellt and str(p.get("datum") or "") < tag):
                return {"name": p.get("name", ""), "datum": p.get("datum", ""), "text": p["text"]}
        return None

    def protokoll_aktion(self, a: dict) -> None:
        t = a.get("type")
        p = next((x for x in self.protokolle if isinstance(x, dict) and x.get("id") == a.get("id")), None)
        if t == "protokoll_speichern":
            text = protokoll_saeubern(str(a.get("text") or "").replace("\r\n", "\n"))[:MAX_PROTOKOLL]
            name = str(a.get("name") or "").strip()[:80]
            if not text:
                return
            if not name and p is not None:
                name = p.get("name", "")
            if not name:
                # Der Titel entsteht erst beim Schreiben (Kalle 02.11.2026): der
                # Prompt lässt Claude oben „# Titel" setzen - den nehmen.
                kopf = re.match(r"\s*#{1,3}\s+(.+)", text)
                name = kopf.group(1).strip().strip("*#").strip()[:80] if kopf else ""
            if not name:
                name = "Spielabend " + time.strftime("%d.%m.%Y")
            if p is None:
                p = {"id": _new_id("prot"), "datum": time.strftime("%Y-%m-%d"), "freigegeben": False,
                     "erstellt": now_ms()}
                # Neuestes zuerst - so steht es auch am Handy oben.
                self.protokolle.insert(0, p)
            p.update({"name": name, "text": text, "stand": now_ms()})
            if "freigegeben" in a:
                p["freigegeben"] = bool(a["freigegeben"])
        elif t == "protokoll_freigeben" and p is not None:
            p["freigegeben"] = bool(a.get("an", True))
            # Stand hochzählen: das 📜 am Handy zeigt den Punkt für „neu".
            if p["freigegeben"]:
                p["stand"] = now_ms()
        elif t == "protokoll_loeschen" and p is not None:
            self.protokolle.remove(p)
        else:
            return
        self.save_protokolle()

    def snapshot(self, fuer_spieler: bool = False, player_id: str | None = None) -> dict:
        # Handys und Beamer bekommen die Figuren bereinigt (_fuer_spieler):
        # ohne SL-Notizen, verdeckte Gegner mit Tarnnamen.
        return {
            "serverNow": now_ms(),   # zum Ausgleich von Uhren-Versatz der Clients
            "round": self.round,
            "kampfNr": self.kampf_nr,
            "phase": self.phase,
            "activeId": self.active_id,
            "timerSeconds": self.timer_seconds,
            "timerEndsAt": self.timer_ends_at,
            "probeWartet": self.probe_wartet_id,
            "probeVerpatzt": self.probe_verpatzt_id,
            "jokerActive": self.joker_active,
            # Misch-Moment (15.12.2026): Handys zeigen „neu gemischt" im
            # Rundenband, wenn das vor der neuen Runde anstand.
            "reshuffleNext": self.reshuffle_next,
            "jokerFlash": self.joker_flash,
            "jokerLohn": self.joker_lohn,
            "soundEnabled": self.sound_enabled,
            "bennyStart": self.benny_start,
            "slBennies": self.sl_bennies,
            "countdown": self.countdown,
            "heilrunde": self.heilrunde,
            "autoIncap": self.auto_incap,
            "statistenKo": self.statisten_ko,
            "bennyToGm": self.benny_to_gm,
            "conditionsEnabled": self.conditions_enabled,
            "requestsEnabled": self.requests_enabled,
            "autoRelease": self.auto_release,
            "schadenRechnen": self.schaden_rechnen,
            "gruppenKarte": self.gruppen_karte,
            "spielerAngriff": self.spieler_angriff,
            "funktionen": dict(self.funktionen),
            "rueckseiteBild": self.rueckseite_bild,
            "deckCount": len(self.deck),
            "hasSavedSession": self.resume_available,
            "savedInfo": self.saved_session_info(),
            "canUndo": len(self._history) > 0,
            # Eigene Notizen der Spieler (am Charakter) gehen nur an den
            # Besitzer - kommen einzeln als „meineNotizen" (notizen_fuer).
            # Auch nicht an den SL: am Handy steht „nur du siehst das".
            # Geld ebenso: die eigene Börse kommt einzeln als „meinGeld", die
            # Börsen aller sieht nur der SL („geldAlle").
            "roster": [{k: v for k, v in r.items() if k not in ("notizen", "geld", "geldVerlauf", "faterSteine")} for r in self.roster],
            "meineNotizen": self.notizen_fuer(player_id) if fuer_spieler else [],
            "meinGeld": self.geld_fuer(player_id) if fuer_spieler else None,
            "geldAlle": {} if fuer_spieler else {r["id"]: self._geld_von(r) for r in self.roster if isinstance(r, dict) and r.get("id")},
            "gruppenkasse": self.gruppenkasse,
            "muenzName": self.muenz_name,
            "gruppenNotizen": self.gruppen_notizen,
            "schiff": self.schiff,
            "karte": self.karte,
            "bestiary": [] if fuer_spieler else self.bestiary,
            # Vorbereitung des SL geht die Handys nichts an: gespeicherte
            # Begegnungen verrieten sonst geplante Kämpfe samt echter Namen
            # verdeckter Gegner (fiel im Stresstest auf).
            "allies": [] if fuer_spieler else self.allies,
            "encounters": [] if fuer_spieler else self.encounters,
            "protokolle": self.protokoll_liste(fuer_spieler),
            # Ohne Geräte-Schlüssel: er beweist beim Wiederbeitreten, dass das
            # Handy wirklich dieses Gerät ist (siehe schluessel_passt).
            "players": [{k: v for k, v in p.items() if k != "schluessel"} for p in self.players],
            "groups": self.groups,
            "effektMeldungen": [] if fuer_spieler else self.effekt_meldungen,
            "slAnsicht": {} if fuer_spieler else self.sl_ansicht,
            "combatants": self._fuer_spieler(self.combatants) if fuer_spieler else self.combatants,
            "messages": self.nachrichten_fuer(player_id) if fuer_spieler else self.messages,
            "requests": self.requests,
            "tvImage": self.tv_image,
            "talents": TALENTS,
            "conditions": CONDITIONS if self.conditions_enabled else {},
            "zones": ZONES,
        }

    # --- Aktionen ------------------------------------------------------------

    def apply(self, action: dict) -> None:
        """Führt eine SL-Aktion aus. ``action['type']`` bestimmt das Verhalten."""
        action = _aktion_sauber(action)
        if action is None:
            return
        t = action.get("type")

        if t == "undo":
            if self._history:
                self._restore(self._history.pop())
                self.save_session()
                # Bibliotheken liegen in eigenen Dateien -> mitziehen, sonst
                # gewinnt beim naechsten Start wieder der alte Dateistand.
                self.save_roster()
                self.save_bestiary()
                self.save_allies()
                self.save_encounters()
            return

        # Aufdecken einer Karte: nur ein Sicht-Flag, KEIN Undo-Ziel, kein Reset des
        # Fortsetzen-Status. Wird von Spielern (eigene Karte) und SL genutzt.
        if t == "reveal":
            c = self._combatant(action.get("id"))
            if c and c.get("card") and not c.get("revealed"):
                c["revealed"] = True
                self._joker_lohn_pruefen()
                self.save_session()
            return

        # Zug-Timer anhalten (Spieler tippt „Angreifen"): kein Undo-Ziel - das ↶
        # des SL soll nicht zuerst eine angehaltene Uhr zurückdrehen.
        if t == "timer_halt":
            self._timer_anhalten(action.get("id"))
            self.save_session()
            return

        # Charakterbogen (Spickzettel): pflegt der SPIELER selbst. Bewusst kein
        # Undo-Ziel - sonst drehte das ↶ des SL als Erstes den Bogen eines
        # Spielers zurück statt seiner eigenen letzten Aktion.
        if t == "sheet_update":
            self.bogen_setzen(action.get("id"), action.get("bogen"))
            return
        # Steckbrief (Reiter „Gruppe"): ebenso Sache des Spielers, kein Undo-Ziel.
        if t == "steckbrief_setzen":
            self.steckbrief_setzen(action.get("id"), action.get("steckbrief"))
            return
        # Kartenrückseite der eigenen Figur: reine Optik, die sich der Spieler
        # selbst aussucht - ebenfalls kein Undo-Ziel.
        if t == "set_figur_rueckseite":
            self.figur_rueckseite_setzen(action.get("id"), action.get("wert"))
            return
        # Ansicht des SL-Laptops sichern: kein Spielzug, also weder Rückgängig-
        # Schritt noch Ende der „Fortsetzen?"-Möglichkeit (Panel aufklappen vor
        # dem Fortsetzen durfte die gespeicherte Sitzung nicht verwerfen).
        if t == "set_sl_ansicht":
            neu = _sl_ansicht_sauber(action.get("werte"))
            if neu != self.sl_ansicht:
                self.sl_ansicht = neu
                self.save_settings()
            return

        # Protokolle: dauerhaft wie die Bibliotheken, darum kein Undo-Ziel - und
        # sie zählen nicht als „erste Aktion" (die verwirft die gespeicherte
        # Sitzung; wer vor dem Fortsetzen das Protokoll vom letzten Mal
        # freigibt, verlöre sonst den Kampf).
        if t in ("protokoll_speichern", "protokoll_freigeben", "protokoll_loeschen"):
            self.protokoll_aktion(action)
            return

        # Geld: dauerhaft am Charakter bzw. in der Gruppenkasse, mit eigenem
        # Verlauf - kein Undo-Ziel und keine „erste Aktion" (siehe oben).
        if t == "geld":
            self.geld_sl(action)
            return
        # 👥 Unser Schiff: dauerhaft wie die Gruppenkasse - kein Undo-Ziel und
        # keine „erste Aktion" (wer vor dem Fortsetzen den Schaden vom letzten
        # Mal einträgt, verlöre sonst den gespeicherten Kampf).
        if t == "schiff":
            neu = schiff.aendern(self.schiff, action)
            if neu is not None:
                self.schiff = neu
                self.save_schiff()
            return
        # 🗺 Himmelskarte: dauerhaft wie das Schiff - kein Undo-Ziel, keine
        # „erste Aktion".
        if t == "karte":
            self.karte_sl(action)
            return
        if t == "set_muenz_name":
            self.muenz_name = geld.muenz_name(action.get("name"))
            self.save_settings()
            return

        # Eigene Initiative-Talente (Schnell, Kühler Kopf …) + Glück: pflegt der
        # Spieler ebenfalls selbst - aus demselben Grund kein Undo-Ziel.
        if t == "talents_update":
            self.talente_setzen(action.get("id"), action.get("talents"),
                                action.get("gluck"), action.get("grosses_gluck"))
            return

        # 🎛 Teile der App an/aus: eine Einstellung wie Design oder Ton, kein
        # Spielzug. Darum kein Undo-Ziel und keine „erste Aktion" - wer zu
        # Beginn des Abends erst „Nur Reihenfolge" wählt und dann fortsetzen
        # will, verlöre sonst den gespeicherten Kampf.
        if t == "set_funktionen":
            self._do_set_funktionen(action)
            if not self.resume_available:
                self.save_session()
            return

        if self._veraltet(action):
            return

        handler = getattr(self, f"_do_{t}", None)
        if handler:
            # Bibliothek pflegen, solange „Fortsetzen?" noch offen ist (z. B. am
            # Spielabend erst den unterwegs geschriebenen Kampf einfügen): kein
            # Spielzug - sonst galt das als erste Aktion, und der gespeicherte
            # Kampf vom letzten Mal war weg. Auch kein Rückgängig-Schritt: der
            # zeigte auf den leeren Stand VOR dem Fortsetzen.
            if not (self.resume_available and t in BIBLIOTHEK_AKTIONEN):
                # Erste Aktion = frische Sitzung begonnen -> keine Fortsetzen-Abfrage mehr.
                self.resume_available = False
                # Zustand vor der Änderung sichern (für Rückgängig).
                self._push_history()
            war_dran = self.active_id
            war_ko = self._ist_ko(war_dran)
            handler(action)
            self._ko_im_zug(war_dran, war_ko)
            self._anfragen_pruefen()
            self._wegstecken_pruefen()
            self._probe_pruefen()
            self._offline_aufdecken()
            self._ko_aufdecken()
            self._joker_lohn_pruefen()
            self._blutet_pruefen()
            if self._verletzungen_pruefen() or self._bennies_merken() or t == "benny_refresh":
                self.save_roster()
            self.save_session()

    def _joker_lohn_pruefen(self) -> None:
        """🃏 Joker-Lohn (Setting-Regel „Joker's Wild", Kalle 13.12.2026): liegt
        ein frisch gezogener Joker OFFEN, bekommt jeder Spieler +1 Benny und der
        SL-Pool +1 je Wild-Card-Gegner. Erst beim Aufdecken, nicht beim
        Austeilen - sonst verriete die Münze den Joker, bevor der Spieler seine
        Karte umdreht. „jokerLohnOffen" setzt nur das Ziehen; so zahlt ein
        Joker genau einmal (auch nicht nochmal, wenn er per Abwarten in die
        nächste Runde mitgeht, oder bei Rückgängig + erneutem Aufdecken)."""
        for c in self.combatants:
            if not c.get("jokerLohnOffen"):
                continue
            if not engine.is_joker(c.get("card")):
                c.pop("jokerLohnOffen", None)
                continue
            if not c.get("revealed"):
                continue
            c.pop("jokerLohnOffen", None)
            if not (self.funktion("bennies") and self.funktion("jokerlohn")):
                continue
            # Nach Regel (SWADE): zieht ein Spieler (oder Verbündeter) den Joker,
            # bekommen alle Spieler +1 und der SL nichts; zieht ihn ein Gegner,
            # bekommt der SL +1 plus +1 je Wild-Card-Gegner und die Spieler
            # nichts. Vorher zahlte jeder Joker beiden Seiten (Kalle 29.12.).
            spieler_seite = c.get("kind") == "player" or bool(c.get("ally"))
            spieler: list = []
            gegner = 0
            if spieler_seite:
                spieler = [x for x in self.combatants
                           if x.get("kind") == "player" and x.get("isWildCard") and not x.get("benched")]
                for x in spieler:
                    x["bennies"] = max(0, int(x.get("bennies", 0) or 0)) + 1
            else:
                gegner = 1 + sum(1 for x in self.combatants
                                 if x.get("kind") != "player" and not x.get("ally")
                                 and x.get("isWildCard") and not x.get("benched"))
                self.sl_bennies += gegner
            self.joker_lohn = {"nr": int((self.joker_lohn or {}).get("nr", 0)) + 1,
                               "von": c.get("name"), "spieler": [x["id"] for x in spieler], "sl": gegner}

    def _anfragen_pruefen(self) -> None:
        """Anfragen, deren Figur oder Angriffsziel nicht mehr im Kampf ist,
        verwerfen. Sonst blieb ein Angriff auf einen entfernten Gegner (✕,
        „Ausgeschaltete weg", Kampf abräumen) beim SL liegen, und das Handy
        zeigte „Angriff auf ? gemeldet" ohne ⚔ Angreifen, bis der SL ihn von
        Hand wegtippte (Nachtlauf 2, 12.12.2026)."""
        da = {c["id"] for c in self.combatants}
        bleiben = [r for r in self.requests
                   if r.get("combatantId") in da
                   and (r.get("kind") != "attack"
                        or (r.get("detail") or {}).get("targetId") in (None, *da))]
        if len(bleiben) != len(self.requests):
            self.requests = bleiben

    def _veraltet(self, a: dict) -> bool:
        """Zug-Aktionen, die zu einem Stand gehören, der schon vorbei ist.
        Doppelt gedrückte Leertaste, „Zug beenden" am Handy im selben Moment
        wie der SL, oder der Timer läuft ab, während der Spieler gerade
        beendet: dann kamen ZWEI „Zug zu Ende" an, und der zweite beendete
        still den Zug des Nächsten - der kam in dieser Runde gar nicht dran.
        Ebenso „Neue Runde" doppelt geklickt: zwei Runden auf einmal, Effekte
        liefen doppelt ab. Der Browser schickt mit, für wen bzw. welche Runde
        er es meint; ohne Angabe (altes Gerät) gilt es wie bisher."""
        t = a.get("type")
        if t in ("confirm_turn", "timeout") and "fuer" in a and a.get("fuer") != self.active_id:
            return True
        if t == "timeout" and "endsAt" in a and (self.phase != "running"
                                                 or a.get("endsAt") != self.timer_ends_at):
            return True
        if t == "new_round" and "runde" in a and a.get("runde") != self.round:
            return True
        return False

    # Roster ------------------------------------------------------------------

    def _do_roster_upsert(self, a: dict) -> None:
        char_id = a.get("id") or _new_id("char")
        prev = next((r for r in self.roster if r.get("id") == char_id), None)
        entry = {
            "id": char_id,
            "name": (a.get("name") or "Unbenannt").strip() or "Unbenannt",
            "isWildCard": bool(a.get("isWildCard", True)),
            "talents": [t for t in a.get("talents", []) if t in TALENTS],
            "gluck": bool(a.get("gluck", False)),
            "grosses_gluck": bool(a.get("grosses_gluck", False)),
            # Char-Bild beim Bearbeiten NICHT verlieren.
            "image": a.get("image", (prev or {}).get("image")),
        }
        # Alles, was der Bearbeiten-Dialog nicht kennt, vom alten Stand
        # übernehmen (Bennies, Bogen, Notizen, Geld, Verletzungen …). Vorher
        # stand hier eine feste Liste - die Verletzungen fehlten darin: SL
        # benennt den Charakter um, die dauerhafte Verletzung war beim nächsten
        # Beitritt weg (Nachtlauf 12.12.2026). Jedes neue Feld am Charakter
        # hätte dasselbe Loch gehabt.
        for feld, wert in (prev or {}).items():
            entry.setdefault(feld, wert)
        for i, r in enumerate(self.roster):
            if r["id"] == entry["id"]:
                self.roster[i] = entry
                break
        else:
            self.roster.append(entry)
        # Aktive Teilnehmer, die auf diesem Charakter basieren, mitziehen.
        for c in self.combatants:
            if c.get("characterId") == entry["id"]:
                c["name"] = entry["name"]
                c["isWildCard"] = entry["isWildCard"]
                self._wunden_einpassen(c)
                c["talents"] = entry["talents"]
                c["gluck"] = entry["gluck"]
                c["grosses_gluck"] = entry["grosses_gluck"]
        self.save_roster()

    def _do_roster_delete(self, a: dict) -> None:
        self.roster = [r for r in self.roster if r["id"] != a.get("id")]
        self.save_roster()

    def _do_add_from_roster(self, a: dict) -> None:
        """SL setzt einen Charakter aus der Liste direkt in den Kampf (SL-gesteuert,
        ohne dass ein Spieler beitreten muss)."""
        char = next((r for r in self.roster if r["id"] == a.get("id")), None)
        # Schon im Kampf (z. B. per Handy beigetreten)? Dann nicht ein zweites
        # Mal: im Test 02.11.2026 standen sonst zwei „Mira" mit je eigener Karte
        # in der Reihenfolge, und nur eine davon hing am Handy.
        if char and not any(c.get("characterId") == char["id"] for c in self.combatants):
            self.add_combatant_from_character(char, None, player_name="", zone=a.get("zone"))

    # Gegner-Bibliothek (Bestiarium) – dauerhafte Vorlagen, wie das Roster ------

    def _do_bestiary_upsert(self, a: dict) -> None:
        ent_id = a.get("id") or _new_id("npc")
        prev = next((r for r in self.bestiary if r.get("id") == ent_id), None)
        entry = {
            "id": ent_id,
            "name": (a.get("name") or "Gegner").strip() or "Gegner",
            "isWildCard": bool(a.get("isWildCard", False)),
            "talents": [t for t in a.get("talents", []) if t in TALENTS],
            "gluck": bool(a.get("gluck", False)),
            "grosses_gluck": bool(a.get("grosses_gluck", False)),
            "image": a.get("image", (prev or {}).get("image")),   # Bild beim Bearbeiten behalten
            # Kampfwerte der Vorlage (Stefan: Standard-Gegner „quasi speichern") -
            # stehen dann in der Treffer-Auswahl, statt im Regelbuch zu blättern.
            **_kampfwerte(a),
        }
        for i, r in enumerate(self.bestiary):
            if r["id"] == entry["id"]:
                self.bestiary[i] = entry
                break
        else:
            self.bestiary.append(entry)
        self.save_bestiary()

    def _do_bestiary_delete(self, a: dict) -> None:
        self.bestiary = [r for r in self.bestiary if r.get("id") != a.get("id")]
        self.save_bestiary()

    def _do_add_npc_from_bestiary(self, a: dict) -> None:
        """SL holt eine Gegner-Vorlage schnell in den Kampf (inkl. Bild)."""
        tmpl = next((r for r in self.bestiary if r.get("id") == a.get("id")), None)
        if not tmpl:
            return
        self._do_add_npc({
            "name": tmpl.get("name"),
            "isWildCard": tmpl.get("isWildCard", False),
            "talents": tmpl.get("talents", []),
            "gluck": tmpl.get("gluck", False),
            "grosses_gluck": tmpl.get("grosses_gluck", False),
            "zone": a.get("zone"),
            "anon": a.get("anon", tmpl.get("anon", False)),
            "count": a.get("count", 1),
            "image": tmpl.get("image"),
            **_kampfwerte(tmpl),
        })

    # Verbündeten-Bibliothek – wie das Bestiarium, aber auf Spielerseite --------

    def _do_ally_upsert(self, a: dict) -> None:
        ent_id = a.get("id") or _new_id("ally")
        prev = next((r for r in self.allies if r.get("id") == ent_id), None)
        entry = {
            "id": ent_id,
            "name": (a.get("name") or "Verbündeter").strip() or "Verbündeter",
            "isWildCard": bool(a.get("isWildCard", False)),
            "talents": [t for t in a.get("talents", []) if t in TALENTS],
            "gluck": bool(a.get("gluck", False)),
            "grosses_gluck": bool(a.get("grosses_gluck", False)),
            "image": a.get("image", (prev or {}).get("image")),
            **_kampfwerte(a),
        }
        for i, r in enumerate(self.allies):
            if r["id"] == entry["id"]:
                self.allies[i] = entry
                break
        else:
            self.allies.append(entry)
        self.save_allies()

    def _do_ally_delete(self, a: dict) -> None:
        self.allies = [r for r in self.allies if r.get("id") != a.get("id")]
        self.save_allies()

    def _do_add_ally_from_library(self, a: dict) -> None:
        """SL holt einen Verbündeten in den Kampf (NPC auf Spielerseite)."""
        tmpl = next((r for r in self.allies if r.get("id") == a.get("id")), None)
        if not tmpl:
            return
        self._do_add_npc({
            "name": tmpl.get("name"),
            "isWildCard": tmpl.get("isWildCard", False),
            "talents": tmpl.get("talents", []),
            "gluck": tmpl.get("gluck", False),
            "grosses_gluck": tmpl.get("grosses_gluck", False),
            "zone": a.get("zone", DEFAULT_ZONE_PLAYER),   # Verbündete starten wie Spieler
            "image": tmpl.get("image"),
            "ally": True,
            "count": a.get("count", 1),
            **_kampfwerte(tmpl),
        })

    # Begegnungen (gespeicherte Gegner-/Verbündeten-Gruppen) ------------------

    def _do_save_encounter(self, a: dict) -> None:
        """Speichert die AKTUELLEN NSCs (Gegner + Verbündete) als benannte
        Begegnung – als Schnappschuss, damit sie unabhängig von den Bibliotheken
        wieder eingesetzt werden kann. Spieler bleiben außen vor (die treten bei)."""
        members = []
        for c in self.combatants:
            if c.get("kind") != "npc":
                continue
            members.append({
                "name": c.get("name", "Gegner"),
                "isWildCard": bool(c.get("isWildCard", False)),
                "talents": list(c.get("talents", [])),
                "gluck": bool(c.get("gluck", False)),
                "grosses_gluck": bool(c.get("grosses_gluck", False)),
                "zone": c.get("zone", DEFAULT_ZONE_NPC),
                "ally": bool(c.get("ally", False)),
                "image": c.get("image"),
                "note": c.get("note", ""),
                # Verdeckt bleibt verdeckt - sonst stand der geheime Boss beim
                # erneuten Einsetzen mit echtem Namen auf den Handys.
                "anon": bool(c.get("anon", False)),
                **_kampfwerte(c),
            })
        # Charaktere mit ihrer Zone gleich mit - der Kampf lässt sich so exakt
        # wieder aufbauen (wer fehlt, wird beim Start einfach entfernt).
        charaktere = [{"characterId": c["characterId"], "zone": c.get("zone", DEFAULT_ZONE_PLAYER)}
                      for c in self.combatants if c.get("kind") != "npc" and c.get("characterId")]
        if not members and not charaktere:
            return
        self.encounters.append({
            "id": _new_id("enc"),
            "name": (a.get("name") or "Kampf").strip() or "Kampf",
            "note": "",
            "members": members,
            "charaktere": charaktere,
        })
        self.save_encounters()

    # Kämpfe vorbereiten (Baukasten beim SL) -----------------------------------
    # Ein vorbereiteter Kampf entsteht OHNE den laufenden Kampf anzufassen:
    # Gegner/Verbündete aus den Bibliotheken (Anzahl, Zone, verdeckt) plus die
    # Charaktere mit Startzone. Gespeichert wie eine Begegnung („encounters").

    @staticmethod
    def _zone_oder(wert, standard: int) -> int:
        try:
            return max(ZONE_MIN, min(ZONE_MAX, int(wert)))
        except (TypeError, ValueError):
            return standard

    def _kampf_mitglied(self, m) -> Optional[dict]:
        """Ein Gegner/Verbündeter eines vorbereiteten Kampfes, bereinigt (die
        Daten kommen vom Browser)."""
        if not isinstance(m, dict) or not str(m.get("name") or "").strip():
            return None
        bild = m.get("image")
        return {
            "name": str(m["name"]).strip()[:40],
            "isWildCard": bool(m.get("isWildCard", False)),
            "talents": [t for t in (m.get("talents") or []) if t in TALENTS],
            "gluck": bool(m.get("gluck", False)),
            "grosses_gluck": bool(m.get("grosses_gluck", False)),
            "zone": self._zone_oder(m.get("zone"), DEFAULT_ZONE_NPC),
            "ally": bool(m.get("ally", False)),
            "image": bild if isinstance(bild, str) and bild.startswith("/uploads/") else None,
            "note": str(m.get("note") or "")[:200],
            "anon": bool(m.get("anon", False)) and not m.get("ally"),
            # Herkunft aus der Bibliothek - damit der Baukasten beim Bearbeiten
            # gleiche Figuren wieder zu „Skree ×4" zusammenfasst.
            "vorlage": m.get("vorlage") if isinstance(m.get("vorlage"), str) else None,
            **_kampfwerte(m),
        }

    def _do_encounter_upsert(self, a: dict) -> None:
        members = [x for x in (self._kampf_mitglied(m) for m in (a.get("members") or [])[:80]) if x]
        bekannte = {r.get("id") for r in self.roster}
        charaktere, gesehen = [], set()
        for ch in a.get("charaktere") or []:
            cid = ch.get("characterId") if isinstance(ch, dict) else None
            if cid in bekannte and cid not in gesehen:
                gesehen.add(cid)
                charaktere.append({"characterId": cid, "zone": self._zone_oder(ch.get("zone"), DEFAULT_ZONE_PLAYER)})
        if not members and not charaktere:
            return
        eintrag = {
            "id": a.get("id") or _new_id("enc"),
            "name": (str(a.get("name") or "").strip() or "Kampf")[:60],
            "note": str(a.get("note") or "")[:300],
            "members": members,
            "charaktere": charaktere,
        }
        for i, e in enumerate(self.encounters):
            if e.get("id") == eintrag["id"]:
                self.encounters[i] = eintrag
                break
        else:
            self.encounters.append(eintrag)
        self.save_encounters()

    def _gleichnamige_vorlage(self, g: dict) -> Optional[dict]:
        liste = self.allies if g["ally"] else self.bestiary
        name = g["name"].strip().lower()
        return next((r for r in liste if str(r.get("name", "")).strip().lower() == name), None)

    def kampf_import_vorschau(self, text: str) -> dict:
        gelesen = kampf_import.kampf_aus_text(text, TALENTS)
        # Die Vorschau sagt dazu, welche Gegner schon in der Bibliothek stehen
        # (deren Werte kommen dann von dort, der Text braucht sie nicht).
        for k in gelesen["kaempfe"]:
            for g in k["gruppen"]:
                g["inBibliothek"] = self._gleichnamige_vorlage(g) is not None
        return gelesen

    def _vorlage_fuer_import(self, g: dict, anlegen: bool) -> Optional[dict]:
        """Bibliotheks-Vorlage zum Gegner aus dem Text. Gibt es eine
        gleichnamige, gilt die (Kalle 06.11.2026: unterwegs nur „Wolkenpirat,
        Anzahl 4" diktieren - Parade & Co. stehen in der Bibliothek oder kommen
        später). Nennt der Text doch Werte, frischen sie die Vorlage auf; Leeres
        löscht nichts. Ohne Vorlage auf Wunsch neu anlegen."""
        alt = self._gleichnamige_vorlage(g)
        if not anlegen:
            return alt
        neu = {**alt} if alt else {"name": g["name"], "id": _new_id("ally" if g["ally"] else "npc")}
        for feld in ("parade", "robustheit", "panzer"):
            if g[feld] is not None:
                neu[feld] = g[feld]
        if g["spielwerte"]:
            neu["spielwerte"] = g["spielwerte"]
        if g["talents"]:
            neu["talents"] = g["talents"]
        if g["isWildCard"]:
            neu["isWildCard"] = True
        (self._do_ally_upsert if g["ally"] else self._do_bestiary_upsert)(neu)
        liste = self.allies if g["ally"] else self.bestiary
        return next((r for r in liste if r.get("id") == neu["id"]), None)

    def _do_encounter_import(self, a: dict) -> None:
        """Kampf (oder mehrere) aus Text als vorbereitete Kämpfe anlegen.
        Charaktere wie beim neuen Kampf im Baukasten: alle dabei, Nahbereich -
        wer fehlt, wird im Spiel entfernt."""
        gelesen = kampf_import.kampf_aus_text(a.get("text"), TALENTS)
        for k in gelesen["kaempfe"]:
            members = []
            for g in k["gruppen"]:
                v = self._vorlage_fuer_import(g, bool(a.get("bibliothek")))
                # Werte: was der Text sagt, sonst die der Vorlage (wie beim
                # Baukasten, wenn man einen Gegner aus der Bibliothek holt).
                figur = {**g}
                if v:
                    figur.update({"vorlage": v["id"], "image": v.get("image"), "name": v.get("name") or g["name"],
                                  "isWildCard": g["isWildCard"] or bool(v.get("isWildCard")),
                                  "talents": g["talents"] or v.get("talents") or [],
                                  "gluck": v.get("gluck", False), "grosses_gluck": v.get("grosses_gluck", False),
                                  "spielwerte": g["spielwerte"] or v.get("spielwerte") or ""})
                    for feld in ("parade", "robustheit", "panzer"):
                        if figur[feld] is None:
                            figur[feld] = v.get(feld)
                for _ in range(g["anzahl"]):
                    m = self._kampf_mitglied(figur)
                    if m:
                        members.append(m)
            self._do_encounter_upsert({
                "name": k["name"], "note": k["note"], "members": members,
                "charaktere": [{"characterId": r["id"], "zone": DEFAULT_ZONE_PLAYER} for r in self.roster],
            })

    def _do_encounter_copy(self, a: dict) -> None:
        enc = next((e for e in self.encounters if e.get("id") == a.get("id")), None)
        if not enc:
            return
        kopie = json.loads(json.dumps(enc))
        kopie["id"] = _new_id("enc")
        kopie["name"] = f"{enc.get('name', 'Kampf')} (Kopie)"[:60]
        self.encounters.append(kopie)
        self.save_encounters()

    def _do_delete_encounter(self, a: dict) -> None:
        self.encounters = [e for e in self.encounters if e.get("id") != a.get("id")]
        self.save_encounters()

    def _do_start_encounter(self, a: dict) -> None:
        """Begegnung einsetzen UND sofort losspielen: optional die alten Gegner
        wegräumen, pausierte Spieler zurückholen, dann austeilen. Das waren
        bisher drei bis vier Klicks an drei Stellen."""
        if a.get("ersetzen"):
            weg = {c["id"] for c in self.combatants if c.get("kind") == "npc"}
            for c in self.combatants:
                if c["id"] in weg:
                    self._karte_ablegen(c)
            self.combatants = [c for c in self.combatants if c["id"] not in weg]
            self.requests = [r for r in self.requests if r.get("combatantId") not in weg]
            self.groups = []
            # Spieler/Verbündete, die in einer (jetzt gelöschten) Gruppe waren,
            # nicht mit einem Verweis ins Leere zurücklassen (fiel im Stresstest auf).
            for c in self.combatants:
                c["groupId"] = None
        self._do_add_encounter(a)
        for c in self.combatants:
            c["benched"] = False
        self._deal(new_round=True)

    def _vorlage_spielwerte(self, m: dict) -> dict:
        vid = m.get("vorlage")
        if not isinstance(vid, str):
            return {}
        v = next((r for r in (*self.bestiary, *self.allies) if r.get("id") == vid), None)
        spick = _spielwerte((v or {}).get("spielwerte"))
        return {"spielwerte": spick} if spick else {}

    def _do_add_encounter(self, a: dict) -> None:
        """Setzt eine gespeicherte Begegnung komplett in den Kampf."""
        enc = next((e for e in self.encounters if e.get("id") == a.get("id")), None)
        if not enc:
            return
        for m in enc.get("members", []):
            self._do_add_npc({
                "name": m.get("name"),
                "isWildCard": m.get("isWildCard", False),
                "talents": m.get("talents", []),
                "gluck": m.get("gluck", False),
                "grosses_gluck": m.get("grosses_gluck", False),
                "zone": m.get("zone"),
                "anon": bool(m.get("anon", False)) and not m.get("ally"),
                **_kampfwerte(m),
                # Spielwerte frisch aus der Bibliothek: wer die Vorlage nach dem
                # Vorbereiten ergänzt, soll das im Kampf auch sehen.
                **self._vorlage_spielwerte(m),
            })
            if self.combatants:
                if m.get("ally"):
                    self.combatants[-1]["ally"] = True
                if m.get("image"):
                    self.combatants[-1]["image"] = m["image"]
                if m.get("note"):
                    self.combatants[-1]["note"] = m["note"]
        # Charaktere an ihre Startzone: wer schon da ist (verbunden oder
        # pausiert), rückt dorthin; wer fehlt, kommt aus der Charakterliste
        # dazu - tritt der Spieler später bei, übernimmt er seine Figur
        # (register_player). Wer gar nicht kommt: SL entfernt ihn (Stefan).
        for ch in enc.get("charaktere") or []:
            cid = ch.get("characterId")
            char = next((r for r in self.roster if r.get("id") == cid), None)
            if not char:
                continue
            zone = self._zone_oder(ch.get("zone"), DEFAULT_ZONE_PLAYER)
            vorhanden = next((c for c in self.combatants if c.get("characterId") == cid), None)
            if vorhanden:
                vorhanden["zone"] = zone
                vorhanden["benched"] = False
            else:
                self.add_combatant_from_character(char, None, player_name="", zone=zone)

    # Teilnehmer --------------------------------------------------------------

    def add_combatant_from_character(self, char: dict, player_id: Optional[str],
                                     player_name: str = "", zone: Optional[int] = None) -> dict:
        is_wc = char.get("isWildCard", True)
        try:
            start_zone = DEFAULT_ZONE_PLAYER if zone is None else max(ZONE_MIN, min(ZONE_MAX, int(zone)))
        except (TypeError, ValueError):
            start_zone = DEFAULT_ZONE_PLAYER
        c = {
            "id": _new_id("cbt"),
            "name": char["name"],
            "playerName": player_name,
            "kind": "player",
            "isWildCard": is_wc,
            "talents": list(char.get("talents", [])),
            "gluck": bool(char.get("gluck", False)),
            "grosses_gluck": bool(char.get("grosses_gluck", False)),
            # Gemerkter Stand vom Charakter (letzter Abend, Neu-Beitritt) vor Startwert.
            "bennies": (int(char["bennies"]) if "bennies" in char else self._starting_bennies(char)) if is_wc else 0,
            "characterId": char.get("id"),
            "bogen": char.get("bogen"),
            "verletzungen": list(char.get("verletzungen") or []),
            "playerId": player_id,
            "card": None,
            "held": False,
            "done": False,
            "revealed": False,
            "zone": start_zone,
            "ran": False,
            "moved": False,
            "benched": False,
            "ally": False,
            "note": "",
            "image": char.get("image"),
            "rueckseite": _figur_rueckseite(char.get("rueckseite")),
            "status": default_status(),
            "createdAt": now_ms(),
        }
        self.combatants.append(c)
        return c

    _NUMMER_AM_ENDE = re.compile(r"^(.*?)\s+(\d+)$")

    def _grundname(self, name: str) -> str:
        """'Ork 3' -> 'Ork'. Damit zaehlt der naechste Ork richtig weiter,
        egal ob schon nummeriert wurde."""
        treffer = self._NUMMER_AM_ENDE.match(name.strip())
        return treffer.group(1) if treffer else name.strip()

    def _nummeriere(self, name: str) -> str:
        """Mehrere gleiche Gegner auseinanderhalten: der erste heisst weiter
        'Ork', sobald der zweite dazukommt werden daraus 'Ork 1' und 'Ork 2'."""
        grund = self._grundname(name)
        gleiche = [c for c in self.combatants
                   if c.get("kind") == "npc" and self._grundname(c.get("name", "")) == grund]
        if not gleiche:
            return grund

        # Den ersten rueckwirkend mitnummerieren - sonst stuenden "Ork" und
        # "Ork 2" nebeneinander, was niemand versteht.
        hoechste = 0
        for c in gleiche:
            treffer = self._NUMMER_AM_ENDE.match(c.get("name", "").strip())
            if treffer:
                hoechste = max(hoechste, int(treffer.group(2)))
            else:
                c["name"] = f"{grund} 1"
                hoechste = max(hoechste, 1)
        return f"{grund} {hoechste + 1}"

    def _do_add_npc(self, a: dict) -> None:
        # Mehrere auf einmal ("3 Orks") - jeder bekommt seine eigene Nummer.
        try:
            anzahl = max(1, min(20, int(a.get("count", 1))))
        except (TypeError, ValueError):
            anzahl = 1
        if anzahl > 1:
            einzeln = dict(a)
            einzeln.pop("count", None)
            for _ in range(anzahl):
                self._do_add_npc(einzeln)
            return

        is_wc = bool(a.get("isWildCard", False))
        edges = {"gluck": bool(a.get("gluck", False)), "grosses_gluck": bool(a.get("grosses_gluck", False))}
        # Gegner starten „Außer Reichweite", sofern der SL keine Zone vorgibt.
        try:
            npc_zone = int(a.get("zone", DEFAULT_ZONE_NPC))
        except (TypeError, ValueError):
            npc_zone = DEFAULT_ZONE_NPC
        npc_zone = max(ZONE_MIN, min(ZONE_MAX, npc_zone))
        c = {
            "id": _new_id("cbt"),
            "name": self._nummeriere((a.get("name") or "Gegner").strip() or "Gegner"),
            "kind": "npc",
            "isWildCard": is_wc,
            "talents": [t for t in a.get("talents", []) if t in TALENTS],
            "gluck": edges["gluck"],
            "grosses_gluck": edges["grosses_gluck"],
            "bennies": self._starting_bennies(edges) if is_wc else 0,
            "characterId": None,
            "playerId": None,
            "anon": bool(a.get("anon", False)),   # verdeckt? (Spieler sehen Tarnnamen)
            "card": None,
            "held": False,
            "done": False,
            "revealed": False,
            "zone": npc_zone,
            "ran": False,
            "moved": False,
            "benched": False,
            "ally": bool(a.get("ally", False)),
            "note": "",
            # Bild gleich beim Anlegen: wurde es erst NACH dem Aufruf auf
            # combatants[-1] gesetzt, bekam bei "Anzahl 3" nur der letzte
            # Gegner ein Portraet.
            "image": a.get("image") or None,
            "status": default_status(),
            "createdAt": now_ms(),
            **_kampfwerte(a),
        }
        self.combatants.append(c)

    def _do_npc_verstaerkung(self, a: dict) -> None:
        """Noch einer (oder mehrere) wie diese Figur: Verstärkung mitten im
        Kampf per Rechtsklick, ohne erst die Bibliothek aufzuklappen und die
        Vorlage zu suchen. Übernimmt Werte, Bild, Zone und „verdeckt"; Wunden
        und Karte bleiben natürlich beim Original. Nur für Gegner/Verbündete
        des SL (Spielerfiguren haben einen Bogen und gehören jemandem)."""
        c = self._combatant(a.get("id"))
        if not c or c.get("kind") != "npc":
            return
        self._do_add_npc({
            "name": self._grundname(c.get("name", "")) or "Gegner",
            "isWildCard": c.get("isWildCard", False),
            "talents": c.get("talents", []),
            "gluck": c.get("gluck", False),
            "grosses_gluck": c.get("grosses_gluck", False),
            "zone": c.get("zone", DEFAULT_ZONE_NPC),
            "anon": c.get("anon", False),
            "ally": c.get("ally", False),
            "image": c.get("image"),
            "count": a.get("count", 1),
            **_kampfwerte(c),
        })

    def _do_edit_combatant(self, a: dict) -> None:
        c = self._combatant(a.get("id"))
        if not c:
            return
        if "name" in a:
            c["name"] = (a["name"] or c["name"]).strip() or c["name"]
        if "isWildCard" in a:
            c["isWildCard"] = bool(a["isWildCard"])
            self._wunden_einpassen(c)
        for feld in ("parade", "robustheit", "panzer"):
            if feld in a:
                c[feld] = _kampfwert(a[feld])
        if "spielwerte" in a:
            spick = _spielwerte(a["spielwerte"])
            if spick:
                c["spielwerte"] = spick
            else:
                c.pop("spielwerte", None)
        if "talents" in a:
            c["talents"] = [t for t in a["talents"] if t in TALENTS]
        if "gluck" in a:
            c["gluck"] = bool(a["gluck"])
        if "grosses_gluck" in a:
            c["grosses_gluck"] = bool(a["grosses_gluck"])
        if "note" in a:
            c["note"] = str(a.get("note") or "")[:500]

    def _do_set_note(self, a: dict) -> None:
        """SL-Kurznotiz an einer Figur (z. B. „flieht bei 2 Wunden")."""
        c = self._combatant(a.get("id"))
        if c is not None:
            c["note"] = str(a.get("note") or "")[:500]

    def _do_move_zone(self, a: dict) -> None:
        """Verschiebt eine Figur zwischen den Kampfzonen. ``dir`` = -1 (näher) /
        +1 (weiter); ``run`` erlaubt bis zu zwei Zonen und markiert „Gerannt".
        ``byPlayer`` = vom Spieler ausgelöst -> max. EINE Bewegung pro Runde
        (`moved`). Der SL (ohne ``byPlayer``) bewegt frei und beliebig oft."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        by_player = bool(a.get("byPlayer"))
        if by_player and c.get("moved"):
            return   # Spieler hat sich diesen Zug schon bewegt
        if by_player and not _kann_laufen(c):
            return
        try:
            direction = 1 if int(a.get("dir", 0)) > 0 else -1 if int(a.get("dir", 0)) < 0 else 0
        except (TypeError, ValueError):
            direction = 0
        if direction == 0:
            return
        run = bool(a.get("run"))
        step = 2 if run else 1
        cur = int(c.get("zone", DEFAULT_ZONE))
        new = max(ZONE_MIN, min(ZONE_MAX, cur + direction * step))
        if new == cur:
            return
        c["zone"] = new
        if run:
            c["ran"] = True
        if by_player:
            c["moved"] = True   # Bewegungs-Budget dieser Runde verbraucht

    # --- Gruppen -------------------------------------------------------------
    # "Die drei Orks" als eine Einheit: einmal ziehen, alle ruecken nach.

    def _gruppe(self, gid) -> Optional[dict]:
        return next((g for g in self.groups if g["id"] == gid), None)

    def _mitglieder(self, gid) -> list[dict]:
        return [c for c in self.combatants if c.get("groupId") == gid]

    def _do_group_create(self, a: dict) -> None:
        """Neue Gruppe, optional gleich mit Mitgliedern."""
        gid = _new_id("grp")
        self.groups.append({
            "id": gid,
            "name": (a.get("name") or f"Gruppe {len(self.groups) + 1}").strip()[:40],
        })
        for cid in a.get("ids") or []:
            c = self._combatant(cid)
            if c:
                c["groupId"] = gid

    def _do_group_assign(self, a: dict) -> None:
        """Figur in eine Gruppe stecken (oder mit group=None herausnehmen)."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        gid = a.get("group")
        c["groupId"] = gid if gid and self._gruppe(gid) else None

    def _do_group_assign_many(self, a: dict) -> None:
        """Die ganze Strg-Auswahl auf einmal in eine Gruppe stecken (oder mit
        group=None herausnehmen) - als EINE Aktion, damit Rückgängig auch alles
        auf einmal zurückholt."""
        gid = a.get("group")
        gid = gid if gid and self._gruppe(gid) else None
        for cid in a.get("ids") or []:
            c = self._combatant(cid)
            if c:
                c["groupId"] = gid

    def _do_group_rename(self, a: dict) -> None:
        g = self._gruppe(a.get("group"))
        if g and (a.get("name") or "").strip():
            g["name"] = a["name"].strip()[:40]

    def _do_group_delete(self, a: dict) -> None:
        """Gruppe aufloesen - die Figuren selbst bleiben im Kampf."""
        gid = a.get("group")
        self.groups = [g for g in self.groups if g["id"] != gid]
        for c in self._mitglieder(gid):
            c["groupId"] = None

    def _do_group_move(self, a: dict) -> None:
        """Ganze Gruppe in eine Zone setzen (absolut, wie _do_set_zone).
        Pausierte und ausgeschiedene Figuren bleiben, wo sie sind."""
        try:
            z = max(ZONE_MIN, min(ZONE_MAX, int(a.get("zone"))))
        except (TypeError, ValueError):
            return
        for c in self._mitglieder(a.get("group")):
            # "out" steckt im Status-Objekt, nicht direkt an der Figur - stand
            # hier falsch, ausgeschaltete Gegner sind mitgewandert.
            if not (c.get("status") or {}).get("out") and not c.get("benched"):
                c["zone"] = z

    def _do_set_zone_many(self, a: dict) -> None:
        """Mehrere ausgewaehlte Figuren auf einmal umsetzen (Strg-Auswahl im
        Zonen-Board). Als EINE Aktion, damit ein Rueckgaengig auch alles
        zurueckholt - und nicht Figur fuer Figur."""
        try:
            z = max(ZONE_MIN, min(ZONE_MAX, int(a.get("zone"))))
        except (TypeError, ValueError):
            return
        for cid in a.get("ids") or []:
            c = self._combatant(cid)
            # "out" steckt im Status-Objekt, nicht direkt an der Figur.
            if c and not (c.get("status") or {}).get("out") and not c.get("benched"):
                c["zone"] = z

    def _do_set_zone(self, a: dict) -> None:
        """SL setzt den Standort einer Figur direkt (absolut, ohne Budget) –
        für die Aufstellung. Nur SL (Spieler-Whitelist enthält es nicht)."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        try:
            z = int(a.get("zone"))
        except (TypeError, ValueError):
            return
        c["zone"] = max(ZONE_MIN, min(ZONE_MAX, z))

    def _do_set_image(self, a: dict) -> None:
        """Setzt (oder entfernt) das Char-Bild einer Figur. Nur lokale Uploads."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        url = a.get("url") or None
        if url and not str(url).startswith("/uploads/"):
            return
        c["image"] = url
        # Falls die Figur auf einem Roster-Charakter basiert: Bild dort merken,
        # damit es beim nächsten Beitritt automatisch wieder da ist.
        cid = c.get("characterId")
        if cid:
            for r in self.roster:
                if r.get("id") == cid:
                    r["image"] = url
                    self.save_roster()
                    break

    def bild_vom_spieler(self, cid: Optional[str], url) -> None:
        """Ein Spieler setzt das Bild SEINER Figur. Wie Bogen und Talente kein
        Spielzug: kein Rückgängig-Schritt (das ↶ des SL drehte sonst zuerst
        das Bild eines Spielers zurück statt seiner eigenen letzten Aktion),
        und frühere Stände bekommen es mit (siehe _in_verlauf)."""
        c = self._combatant(cid)
        if not c:
            return
        vorher = c.get("image")
        self._do_set_image({"id": cid, "url": url})
        if c.get("image") == vorher:
            return
        char = next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        if char is not None:
            self._in_verlauf(char, {"image": c.get("image")})
        self.save_session()

    def _do_bench(self, a: dict) -> None:
        """Nimmt eine Figur aus dem Kampf (pausiert – erhält keine Karten) oder
        wieder rein. ``on`` = True -> pausiert. Bleibt in der Liste."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        on = bool(a.get("on", True))
        c["benched"] = on
        if on:
            self._karte_ablegen(c)
            c["card"] = None
            c["draw"] = None
            # Mit der Karte ist auch das Abwarten weg. Sonst stand nach
            # „zurückholen" eine Figur ohne Karte im Abwarten, das Handy bot
            # „Jetzt eingreifen!" an und sie bekam mitten in der Runde einen
            # Zug ohne Karte (Nachtlauf 10.12.2026, Zufalls-Abläufe).
            c["held"] = False
            # War die pausierte Figur gerade dran, zum nächsten weiterrücken.
            if self.active_id == c["id"]:
                self._advance_active()
                self.phase = "gate"
                self.timer_ends_at = None
        self._resort()

    def _do_set_status(self, a: dict) -> None:
        c = self._combatant(a.get("id"))
        if not c:
            return
        # Ändert der SL von Hand etwas, gilt ein offenes Wegstecken-Angebot
        # nicht mehr - es rechnete vom Stand vor dem Treffer aus und drehte
        # seine Korrektur zurück. apply_hit setzt es danach neu.
        c.pop("wegstecken", None)
        st = c.setdefault("status", default_status())
        if "shaken" in a:
            st["shaken"] = bool(a["shaken"])
        if "wounds" in a:
            try:
                w = int(a["wounds"])
            except (TypeError, ValueError):
                w = st.get("wounds", 0)
            # Obergrenze je Typ: Wild Cards vertragen 3 Wunden, Statisten je
            # nach Einstellung (Regelbuch: keine).
            # Eine Wunde darueber -> ausgeschaltet (sofern Auto-K.O. an ist).
            max_w = max_wounds(c, self.statisten_ko)
            if self.auto_incap and w > max_w:
                st["wounds"] = max_w
                st["out"] = True
            else:
                st["wounds"] = max(0, min(max_w, w))
        if "out" in a:
            st["out"] = bool(a["out"])
        for cond in CONDITIONS:
            if cond in a:
                self._zustand_setzen(c, cond, bool(a[cond]))
        if st.get("out"):
            # Ausgeschaltet = Abwarten vorbei (SWADE). Sonst stand am Handy
            # weiter „Jetzt eingreifen!" und die Figur kam am Boden noch dran.
            c["held"] = False

    def _wunden_einpassen(self, c: dict) -> None:
        """Wunden an die Obergrenze anpassen, nachdem sie sich geändert hat
        (Wild Card -> Statist, Statisten-K.O. strenger gestellt). Sonst stand
        ein umgestellter Boss mit 3 Wunden als Statist da, der bei der 3.
        längst raus wäre - nicht K.O., und der nächste Treffer rechnete von
        einem Stand aus, den es nicht geben kann (Nachtlauf 3, 13.12.2026).
        Gleiche Regel wie set_status: drüber = raus (bei Auto-K.O.)."""
        st = c.get("status")
        if not isinstance(st, dict):
            return
        max_w = max_wounds(c, self.statisten_ko)
        if (st.get("wounds") or 0) > max_w:
            st["wounds"] = max_w
            if self.auto_incap:
                st["out"] = True
                c["held"] = False

    def _zustand_setzen(self, c: dict, cond: str, an: bool) -> None:
        """Zusatz-Zustand setzen. Abgelenkt/Verwundbar bekommen ein Ablauf-Ziel
        in „Zügen der Figur": Ende des NÄCHSTEN Zugs. Läuft ihr Zug gerade,
        zählt er nicht als nächster (sonst wäre ein im eigenen Zug erlittenes
        „Verwundbar" schon am Ende desselben Zugs weg). Nochmal setzen
        verlängert - wie am Tisch: ein neuer Test frischt es auf."""
        st = c.setdefault("status", default_status())
        st[cond] = an
        bis = st.get("bis") if isinstance(st.get("bis"), dict) else {}
        if cond in ZUSTAND_BIS_ZUGENDE:
            if an:
                laeuft = (self.phase == "running" and self.active_id
                          and c in self.kartengruppe(self._combatant(self.active_id)))
                bis[cond] = int(c.get("zuege") or 0) + (2 if laeuft else 1)
            else:
                bis.pop(cond, None)
        st["bis"] = bis

    def _kampfzustaende_weg(self, c: dict) -> None:
        """Kampf vorbei: Zustände, die nur in Zügen leben, sind weg. Verwundbar/
        Abgelenkt enden „am Ende des nächsten Zugs" - nach dem Kampf kommt keiner
        mehr, also standen sie samt Betäubt, Am Boden und Angeschlagen bis in den
        nächsten Kampf (auch nach 🌙 Abend beenden): am nächsten Abend hielt die
        Uhr beim ersten Zug für eine Probe aus dem alten Kampf an (Nachtlauf 1,
        14.12.2026). Wunden, K.O. und Verletzungen bleiben."""
        st = c.get("status")
        if not isinstance(st, dict):
            return
        st["shaken"] = False
        for cond in CONDITIONS:
            st[cond] = False
        st["bis"] = {}
        c["zuege"] = 0

    def _zustaende_ablaufen(self, c: dict) -> None:
        """Ein Zug der Figur ist zu Ende: Zähler hoch, fällige Zustände weg."""
        c["zuege"] = int(c.get("zuege") or 0) + 1
        st = c.get("status") or {}
        bis = st.get("bis") if isinstance(st.get("bis"), dict) else {}
        for cond, ziel in list(bis.items()):
            if not isinstance(ziel, int) or ziel <= c["zuege"]:
                st[cond] = False
                bis.pop(cond, None)

    def _do_betaeubt_probe(self, a: dict) -> None:
        """Betäubt: Konstitutions-Probe zu Beginn des eigenen Zugs (SWADE).
        Geschafft: nicht mehr betäubt, aber verwundbar bis zum Ende des
        nächsten Zugs. Nicht geschafft: bleibt betäubt und kann nichts tun -
        der Zug ist damit vorbei (ein Tipp statt Probe + „Zug beenden")."""
        c = self._combatant(a.get("id"))
        if not c or c["id"] != self.active_id:
            return
        st = c.get("status") or {}
        if not st.get("stunned") or st.get("out"):
            return
        if a.get("geschafft"):
            self._zustand_setzen(c, "stunned", False)
            self._zustand_setzen(c, "vulnerable", True)
        else:
            self._zug_fertig()

    def _do_apply_hit(self, a: dict) -> None:
        """Ein Treffer nach Savage-Worlds-Logik in EINEM Klick:
        Erfolg: nicht angeschlagen -> Angeschlagen; schon angeschlagen -> +1 Wunde.
        Mit Steigerungen (``steigerungen`` = 1..4): je Steigerung eine Wunde, und
        angeschlagen ist die Figur dann auch (SWADE: „Angeschlagen plus eine Wunde
        pro Steigerung"). Statisten bei der 1. (einstellbar), Wild Cards bei der
        4. Wunde automatisch K.O., falls Auto-K.O. an - siehe max_wounds."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        st = c.setdefault("status", default_status())
        if st.get("out"):
            return
        try:
            steigerungen = max(0, min(4, int(a.get("steigerungen") or 0)))
        except (TypeError, ValueError):
            steigerungen = 0
        vorher_w, vorher_s = st.get("wounds", 0), st.get("shaken", False)
        vorher_out = bool(st.get("out"))
        if steigerungen:
            st["shaken"] = True
            self._do_set_status({"id": c["id"], "wounds": st.get("wounds", 0) + steigerungen})
        elif not st.get("shaken"):
            st["shaken"] = True
        else:
            self._do_set_status({"id": c["id"], "wounds": st.get("wounds", 0) + 1})
        self._treffer_melden(c, vorher_w, vorher_s, a.get("vonId"))
        # Wunden aus DIESEM Treffer (auch die über dem Maximum, die zum K.O.
        # führten) - nur die lassen sich wegstecken, Angeschlagen allein nicht.
        wunden = steigerungen or (1 if vorher_s else 0)
        self._wegstecken_anbieten(c, wunden, vorher_w, vorher_s, vorher_out)

    def _benny_vorrat(self, c: dict) -> int:
        """Gegner-Wild-Cards zahlen aus dem Pool des SL, alle anderen selbst."""
        if c.get("kind") == "npc" and not c.get("ally"):
            return self.sl_bennies
        return int(c.get("bennies", 0) or 0)

    def _wegstecken_anbieten(self, c: dict, wunden: int, vorher_w: int, vorher_s: bool, vorher_out: bool) -> None:
        """SWADE „Wunden wegstecken" (Werktags-Vorschlag A, Kalle 09.12.2026):
        gleich nach dem Treffer darf eine Wild Card einen Benny ausgeben und
        Konstitution würfeln - Erfolg und jede Steigerung nehmen eine Wunde
        dieses Treffers weg, alle weg = auch nicht angeschlagen. Bis dahin
        stand das nur im Regel-Spickzettel; am Tisch fragte jeder den SL, der
        dann von Hand Wunden zurückdrehte. Hier merkt sich die Figur nur den
        Stand VOR dem Treffer - das Handy fragt, der Spieler tippt das Ergebnis.
        Gegner- und Verbündeten-Wild-Cards dürfen es genauso (Kalle, 29.12.2026:
        „immer nach den Regeln"); dort fragt die Leiste des SL."""
        c.pop("wegstecken", None)
        if (wunden <= 0 or not c.get("isWildCard")
                or (c.get("kind") == "player" and not c.get("playerId"))
                or not self.funktion("bennies") or not self.funktion("wunden")
                or self._benny_vorrat(c) <= 0):
            return
        st = c.get("status") or {}
        # Stand NACH dem Treffer dazu: _do_wegstecken rechnet vom Stand davor
        # aus. Hat sich seitdem etwas geändert (SL heilt alle, Heiler, Kampf
        # vorbei), gilt das Angebot nicht mehr - sonst bekam ein frisch
        # Geheilter beim späten Tipp auf „Wegstecken" Wunden zurück (Nachttest
        # 10.12.2026).
        # "nr": jedes Angebot eigen - das Handy merkt sich daran, worauf
        # „✦ Wegstecken" getippt wurde (zwei gleiche Treffer sähen sonst gleich aus).
        c["wegstecken"] = {"wunden": wunden, "w": vorher_w, "s": vorher_s, "out": vorher_out,
                           "nach": _wunden_stand(st), "nr": uuid.uuid4().hex[:8]}

    def _wegstecken_pruefen(self) -> None:
        """Offene Wegstecken-Fragen abräumen, deren Treffer überholt ist:
        geheilt (einzeln, alle, Heilrunde), Angeschlagen vorbei. Sonst stand
        die Frage weiter am Handy, und ein später Tipp kostete einen Benny
        oder drehte die Heilung zurück (Nachttest 10.12.2026)."""
        for c in self.combatants:
            angebot = c.get("wegstecken")
            if (isinstance(angebot, dict) and "nach" in angebot
                    and angebot["nach"] != _wunden_stand(c.get("status") or {})):
                c.pop("wegstecken", None)

    def _do_wegstecken(self, a: dict) -> None:
        """Antwort des Spielers aufs Wegstecken-Angebot: ``nein`` = lieber nicht
        (Angebot weg), sonst ``weg`` = wie viele Wunden die Konstitutions-Probe
        aufhebt (0 = Benny weg, Probe daneben). Gilt sofort - wie Erholen und
        Benny ausgeben; der SL sieht eine Einblendung."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        angebot = c.pop("wegstecken", None)
        if not isinstance(angebot, dict) or a.get("nein"):
            return
        if "nach" in angebot and angebot["nach"] != _wunden_stand(c.get("status") or {}):
            return
        if self._benny_vorrat(c) <= 0:
            return
        try:
            weg = int(a.get("weg") or 0)
        except (TypeError, ValueError):
            return
        wunden = int(angebot.get("wunden") or 0)
        weg = max(0, min(wunden, weg))
        if c.get("kind") == "npc" and not c.get("ally"):
            self.sl_bennies -= 1
        else:
            self._do_benny_adjust({"id": c["id"], "delta": -1})
        name = c.get("name", "?")
        if weg:
            st = c.setdefault("status", default_status())
            rest = wunden - weg
            # Vom Stand VOR dem Treffer aus neu rechnen: lag die Figur durch
            # den Treffer am Boden (über dem Maximum), steht sie wieder auf.
            st["out"] = bool(angebot.get("out"))
            st["shaken"] = True if rest else bool(angebot.get("s"))
            self._do_set_status({"id": c["id"], "wounds": int(angebot.get("w") or 0) + rest})
            c.pop("wegstecken", None)
        text = (f"{name} steckt {weg} Wunde{'n' if weg > 1 else ''} weg" if weg
                else f"{name} gibt einen Benny aus – Wegstecken misslungen")
        self.effekt_meldungen.append({"id": _new_id("em"), "icon": "🪙", "text": text})
        self.effekt_meldungen = self.effekt_meldungen[-10:]
        pid = c.get("playerId")
        if pid:
            st = c.get("status") or {}
            w = st.get("wounds", 0)
            unter = ("Keine Wunde" if not w else f"Jetzt {w} Wunde{'n' if w > 1 else ''}") + \
                    (" · angeschlagen" if st.get("shaken") else " · nicht angeschlagen")
            self._do_message({"target": pid, "sender": "kampf", "art": "weggesteckt",
                              "text": (f"🪙 Weggesteckt – {weg} Wunde{'n' if weg > 1 else ''} weg" if weg
                                       else "🪙 Nicht weggesteckt") + "\n" + unter})

    def _treffer_melden(self, c: dict, vorher_w: int, vorher_s: bool, von_id=None) -> None:
        """Der Getroffene erfährt es an seinem Handy (Kalle, 30.10.2026): bis
        dahin trug der SL Angeschlagen/Wunden still ein, und der Spieler merkte
        es erst, wenn er zufällig auf seinen Zustand sah - am Tisch fragte dann
        jeder „Wie viel hab ich abgekriegt?". Zeile 1 = was passiert ist,
        Zeile 2 = was es jetzt heißt (Abzug auf Proben)."""
        pid = c.get("playerId")
        if c.get("kind") != "player" or not pid:
            return
        st = c.get("status") or {}
        w = st.get("wounds", 0)
        neu = w - vorher_w
        # Wer getroffen hat: ausdrücklich mitgegeben (Spieler-Angriff), sonst
        # der Aktive - der SL trägt Treffer fast immer im Zug des Angreifers ein.
        von = self._combatant(von_id or self.active_id)
        # Ohne ausdrückliche Angabe nur einen GEGNER als Angreifer nennen: trug
        # der SL im Zug von Mira einen Treffer bei Korgo ein (Erstschlag eines
        # Piraten, Explosion …), stand an Korgos Handy „Mira trifft dich".
        if von and not von_id and not (von.get("kind") == "npc" and not von.get("ally")):
            von = None
        wer = ""
        if von and von["id"] != c["id"]:
            wer = self._tarnname(von) if von.get("anon") else von.get("name", "")
        kopf = f"{wer} trifft dich" if wer else "Getroffen"
        abzug = f" · −{min(w, 3)} auf Proben" if w else ""
        if st.get("out"):
            text = f"☠ {kopf} – du bist außer Gefecht"
            unter = f"{w} Wunden" if w else ""
        elif neu > 0:
            text = f"🩸 {kopf} – {neu} Wunde{'n' if neu > 1 else ''}"
            unter = f"Jetzt {w} Wunde{'n' if w > 1 else ''}{abzug}"
            if not vorher_s:
                unter += " · angeschlagen"
        elif st.get("shaken") and not vorher_s:
            text = f"😵 {kopf} – du bist angeschlagen"
            unter = "Dein nächster Zug beginnt mit Erholen"
        else:
            return
        self._do_message({"target": pid, "sender": "kampf", "art": "getroffen",
                          "text": f"{text}\n{unter}" if unter else text})

    def _do_apply_heal(self, a: dict) -> None:
        """Heilung in EINEM Klick – Gegenstück zu ``apply_hit``: erst wieder wach,
        dann Wunden abbauen, zuletzt „Angeschlagen" aufheben."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        st = c.setdefault("status", default_status())
        art = "geheilt"
        if st.get("out"):
            st["out"] = False
            text = "🩹 Du bist wieder bei Bewusstsein"
            art = "geweckt"   # Handy: „WIEDER AUF DEN BEINEN" statt kleiner Meldung
        elif st.get("wounds", 0) > 0:
            st["wounds"] = max(0, st.get("wounds", 0) - 1)
            w = st["wounds"]
            text = "🩹 Geheilt – eine Wunde weniger"
            text += f"\nNoch {w} Wunde{'n' if w > 1 else ''} · −{min(w, 3)} auf Proben" if w else "\nKeine Wunden mehr"
        elif st.get("shaken"):
            st["shaken"] = False
            text = "🩹 Du bist nicht mehr angeschlagen"
        else:
            return
        # Gegenstück zur Treffer-Meldung: auch das Gute soll ankommen.
        if c.get("kind") == "player" and c.get("playerId"):
            self._do_message({"target": c["playerId"], "sender": "kampf", "art": art, "text": text})

    def _do_heal_players(self, a: dict) -> None:
        """Kampfende: alle Spieler-Figuren auf einmal ganz heil - wach, keine
        Wunden, nicht angeschlagen (Kalle, 30.10.2026: sonst tippte der SL nach
        jedem Kampf jeden einzeln mehrmals an). Auch pausierte; Verbündete und
        Gegner bleiben, wie sie sind. Jeder Geheilte bekommt eine Meldung."""
        for c in self.combatants:
            if c.get("kind") != "player":
                continue
            st = c.setdefault("status", default_status())
            if not (st.get("out") or st.get("wounds", 0) or st.get("shaken")):
                continue
            art = "geweckt" if st.get("out") else "geheilt"
            st["out"] = False
            st["wounds"] = 0
            st["shaken"] = False
            if c.get("playerId"):
                self._do_message({"target": c["playerId"], "sender": "kampf", "art": art,
                                  "text": "🩹 Der Spielleiter heilt euch\nKeine Wunden mehr – du bist wieder fit"})

    # 🩹 Heilen-Runde ------------------------------------------------------------
    # Nach dem Kampf (Kalle, 25.11.2026, aus Varianten A gewählt): eine Karte je
    # verletztem Spieler. Regeln nach SWADE: Heilen nur in der Goldenen Stunde,
    # jeder Heiler EINMAL pro Patient, Erfolg −1 Wunde, Steigerung −2, ein K.O.
    # wird zuerst aufgeweckt. Wer außer Gefecht ist, würfelt Konstitution: danach
    # kommt die Verletzungstabelle, und das Ergebnis der Probe sagt, wie lange
    # sie bleibt. Später alle 5 Tage Rast: Konstitution, Patzer = +1 Wunde.
    # Gewürfelt wird am Tisch mit echten Würfeln - nur die Verletzungstabelle
    # würfelt die App (der Moment soll für alle gleich ablaufen).

    def _heil_eintrag(self, cid) -> Optional[dict]:
        hr = self.heilrunde
        return hr["e"].get(cid) if hr and cid in hr.get("e", {}) else None

    def _heil_log(self, e: dict, text: str) -> None:
        e.setdefault("log", []).append(text)
        del e["log"][:-6]

    def _verletzung_meldung(self, c: dict, text: str) -> None:
        if c.get("kind") == "player" and c.get("playerId"):
            self._do_message({"target": c["playerId"], "sender": "kampf", "art": "geheilt", "text": text})

    def _wunden_text(self, st: dict) -> str:
        w = st.get("wounds", 0)
        if st.get("out"):
            return "Noch außer Gefecht"
        return f"Noch {w} Wunde{'n' if w > 1 else ''} · −{min(w, 3)} auf Proben" if w else "Keine Wunden mehr"

    def _verletzungen_setzen(self, c: dict, liste: list) -> None:
        """Verletzungen an Figur UND Charakter: sie sollen den Abend überstehen
        (Neustart, Neu-Beitritt) - wie der Charakterbogen."""
        c["verletzungen"] = liste
        char = next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        if char is not None:
            char["verletzungen"] = copy.deepcopy(liste)
            self.save_roster()

    def _verletzungen_pruefen(self) -> bool:
        """„Bis alle Wunden heil": sind alle Wunden weg (und die Figur wach),
        verschwindet die Verletzung von selbst - egal auf welchem Weg geheilt
        wurde (Heilen-Runde, 🩹 Heilung, Alle heilen, ⋯-Feld)."""
        geaendert = False
        for c in self.combatants:
            liste = c.get("verletzungen") or []
            st = c.get("status") or {}
            if not liste or st.get("wounds", 0) or st.get("out"):
                continue
            bleibt = [v for v in liste if v.get("dauer") != "wunden"]
            if len(bleibt) != len(liste):
                weg = [v for v in liste if v.get("dauer") == "wunden"]
                self._verletzungen_setzen(c, bleibt)
                for v in weg:
                    self._verletzung_meldung(c, f"✨ {v.get('ort')} ist verheilt")
                geaendert = True
        return geaendert

    def _blutet_pruefen(self) -> None:
        """„Verblutet" gilt nur, solange die Figur außer Gefecht ist. Wurde sie
        auf einem anderen Weg wach (🩹 Heilung, Alle heilen, ⋯-Feld, Rast),
        stand die rote Zeile weiter auf der Karte der Heilen-Runde - auch bei
        einer Figur ganz ohne Wunden (Nachtlauf 2, 14.12.2026)."""
        for cid, e in ((self.heilrunde or {}).get("e") or {}).items():
            if e.get("blutet") and not ((self._combatant(cid) or {}).get("status") or {}).get("out"):
                e["blutet"] = False

    def _do_heilrunde_start(self, a: dict) -> None:
        ids = [c["id"] for c in self.combatants if c.get("kind") == "player" and not c.get("benched")
               and ((c.get("status") or {}).get("out") or (c.get("status") or {}).get("wounds", 0))]
        # Der Kampf ist vorbei: „Angeschlagen" hat keine Bedeutung mehr.
        for c in self.combatants:
            if c.get("kind") == "player":
                c.setdefault("status", default_status())["shaken"] = False
        if not ids:
            return
        # warKo: wer zu Beginn außer Gefecht war, schuldet die K.O.-Probe auch
        # dann noch, wenn ihn vorher jemand aufweckt. Vorher verschwand die
        # Probe samt Verletzungswurf, sobald zuerst geheilt wurde - beide
        # Schritte stehen ja gleichzeitig auf der Karte (Tiefenprüfung 26.11.2026).
        self.heilrunde = {"goldene": True, "rast": 0, "ids": ids,
                          "e": {cid: {"heiler": [], "ko": None, "verl": False, "blutet": False,
                                      "warKo": bool((self._combatant(cid) or {}).get("status", {}).get("out")),
                                      "rastErg": None, "log": []} for cid in ids}}

    def _do_heilrunde_ende(self, a: dict) -> None:
        self.heilrunde = None

    def _do_heilrunde_goldene(self, a: dict) -> None:
        if self.heilrunde:
            self.heilrunde["goldene"] = not self.heilrunde.get("goldene")

    def _do_heil_ko(self, a: dict) -> None:
        """Konstitution-Probe für den Außer-Gefecht (am Tisch gewürfelt)."""
        c = self._combatant(a.get("id"))
        e = self._heil_eintrag(a.get("id"))
        erg = a.get("erg")
        if not c or not e or e.get("ko") or erg not in ("patzer", "nein", "ja", "steig"):
            return
        e["ko"] = erg
        if erg == "nein" and (c.get("status") or {}).get("out"):
            e["blutet"] = True   # SWADE: Fehlschlag = verblutet, bis jemand heilt
        self._heil_log(e, {"patzer": "☠ Patzer bei der Konstitution", "nein": "Konstitution nicht geschafft",
                           "ja": "Konstitution geschafft", "steig": "Konstitution mit Steigerung"}[erg])

    def _do_heil_verletzung(self, a: dict) -> None:
        """Verletzungstabelle (2W6, bei Bauch/Kopf noch ein W6) - würfelt die App."""
        c = self._combatant(a.get("id"))
        e = self._heil_eintrag(a.get("id"))
        if not c or not e or e.get("verl") or e.get("ko") not in ("nein", "ja", "steig"):
            return
        dauer = {"nein": "immer", "ja": "wunden", "steig": "24h"}[e["ko"]]
        eigen = _verletzung_text(a.get("text"))
        if eigen:
            # Die Tabelle ist nur ein Vorschlag (Kalle, 26.11.2026): der SL
            # trägt die Verletzung auch selbst ein, dann würfelt die App nicht.
            v = {"id": _new_id("verl"), "ort": eigen, "folge": "", "dauer": dauer,
                 "wurf": None, "zusatz": None, "seit": now_ms()}
        else:
            import random
            w = [random.randint(1, 6), random.randint(1, 6)]
            zusatz = random.randint(1, 6)
            ort, folge = verletzung_aus(w[0] + w[1], zusatz, random.choice(("linker", "rechter")))
            v = {"id": _new_id("verl"), "ort": ort, "folge": folge, "dauer": dauer,
                 "wurf": w, "zusatz": zusatz if w[0] + w[1] in (5, 6, 7, 8, 9, 11, 12) else None,
                 "seit": now_ms()}
        ort, folge = v["ort"], v["folge"]
        e["verl"] = True
        e["verletzung"] = v
        self._verletzungen_setzen(c, list(c.get("verletzungen") or []) + [v])
        self._heil_log(e, f"🦴 {ort}")
        self._verletzung_meldung(c, f"🦴 Verletzung: {ort}\n{folge + ' · ' if folge else ''}{VERLETZUNG_DAUER[dauer]}")

    def _do_heil_wurf(self, a: dict) -> None:
        """Heilen-Probe eines Heilers (Goldene Stunde, je Heiler einmal)."""
        c = self._combatant(a.get("id"))
        h = self._combatant(a.get("heiler"))
        e = self._heil_eintrag(a.get("id"))
        erg = a.get("erg")
        # Wie die Karte: kein Selbst-Heilen, kein K.O. oder Pausierter als
        # Heiler (die Leitung nahm vorher alles an, was die Karte gar nicht
        # anbietet - Zufalls-Ablauf Nachtlauf 2, 14.12.2026).
        if (not c or not h or not e or not self.heilrunde.get("goldene") or h["id"] == c["id"]
                or h.get("kind") != "player" or h.get("benched") or (h.get("status") or {}).get("out")
                or h["id"] in e["heiler"] or erg not in ("nein", "1", "2")):
            return
        e["heiler"].append(h["id"])
        st = c.setdefault("status", default_status())
        if erg == "nein":
            self._heil_log(e, f"{h['name']}: nicht geschafft")
            return
        e["blutet"] = False
        if st.get("out"):
            st["out"] = False
            text = f"🩹 {h['name']} hat dich geweckt\n{self._wunden_text(st)}"
            self._heil_log(e, f"✓ {h['name']} hat dich geweckt")
            if c.get("kind") == "player" and c.get("playerId"):
                self._do_message({"target": c["playerId"], "sender": "kampf", "art": "geweckt", "text": text})
            return
        else:
            st["wounds"] = max(0, st.get("wounds", 0) - int(erg))
            text = f"🩹 {h['name']} hat dich geheilt\n{self._wunden_text(st)}"
            self._heil_log(e, f"✓ {h['name']} hat geheilt")
        self._verletzung_meldung(c, text)

    def _do_heil_rast(self, a: dict) -> None:
        """🌙 5 Tage Rast: Goldene Stunde vorbei, neue Konstitution-Runde, und
        Verletzungen „24 Stunden" sind sicher weg."""
        hr = self.heilrunde
        if not hr:
            return
        hr["goldene"] = False
        hr["rast"] = int(hr.get("rast", 0)) + 1
        for cid, e in hr["e"].items():
            e["rastErg"] = None
            c = self._combatant(cid)
            if c and any(v.get("dauer") == "24h" for v in c.get("verletzungen") or []):
                self._verletzungen_setzen(c, [v for v in c["verletzungen"] if v.get("dauer") != "24h"])
                self._verletzung_meldung(c, "✨ Deine Verletzung ist verheilt")

    def _do_heil_rast_wurf(self, a: dict) -> None:
        """Natürliche Heilung (Konstitution): Steigerung zwei Stufen, Erfolg
        eine (Wunde oder K.O.), Patzer eine Wunde mehr."""
        c = self._combatant(a.get("id"))
        e = self._heil_eintrag(a.get("id"))
        erg = a.get("erg")
        if not c or not e or not self.heilrunde.get("rast") or e.get("rastErg") or erg not in ("patzer", "nein", "1", "2"):
            return
        e["rastErg"] = erg
        st = c.setdefault("status", default_status())
        if erg == "patzer":
            if st.get("wounds", 0) >= max_wounds(c, self.statisten_ko):
                st["out"] = True
            else:
                st["wounds"] = st.get("wounds", 0) + 1
            self._heil_log(e, "Rast: Patzer, +1 Wunde")
            self._verletzung_meldung(c, f"🌙 Rast: schlechter geworden\n{self._wunden_text(st)}")
            return
        if erg == "nein":
            self._heil_log(e, "Rast: keine Besserung")
            return
        for _ in range(int(erg)):
            if st.get("out"):
                st["out"] = False
            elif st.get("wounds", 0):
                st["wounds"] -= 1
        self._heil_log(e, "✓ Rast hat geholfen")
        self._verletzung_meldung(c, f"🌙 Die Rast tut gut\n{self._wunden_text(st)}")

    def _do_verletzung_text(self, a: dict) -> None:
        """SL schreibt eine Verletzung um (Tabelle = nur Vorschlag, Kalle
        26.11.2026): eigener Text statt Ort + Folge aus der Tabelle."""
        c = self._combatant(a.get("id"))
        text = _verletzung_text(a.get("text"))
        if not c or not text:
            return
        liste = copy.deepcopy(c.get("verletzungen") or [])
        v = next((x for x in liste if x.get("id") == a.get("vid")), None)
        if v is None:
            return
        v["ort"], v["folge"] = text, ""
        self._verletzungen_setzen(c, liste)
        e = self._heil_eintrag(c["id"])
        if e and (e.get("verletzung") or {}).get("id") == v["id"]:
            e["verletzung"] = copy.deepcopy(v)
            self._heil_log(e, f"🦴 {text}")
        self._verletzung_meldung(c, f"🦴 Verletzung: {text}\n{VERLETZUNG_DAUER.get(v.get('dauer'), '')}")

    def _do_verletzung_weg(self, a: dict) -> None:
        """SL nimmt eine Verletzung von Hand weg (z. B. Wunderheilung)."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        liste = c.get("verletzungen") or []
        bleibt = [v for v in liste if v.get("id") != a.get("vid")]
        if len(bleibt) != len(liste):
            self._verletzungen_setzen(c, bleibt)

    def _do_recover(self, a: dict) -> None:
        """Erholung von „Angeschlagen": entweder frei (bestandene Probe am Tisch -
        Willenskraft oder Konstitution) oder per Benny (Wild Card gibt einen aus)."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        st = c.setdefault("status", default_status())
        if not st.get("shaken"):
            return
        if a.get("benny"):
            # Nur Wild Cards haben Bennies. Gegner-Wild-Cards zahlen aus dem
            # Pool des SL (Stefan), Spieler und Verbündete aus ihrem eigenen.
            if not c.get("isWildCard"):
                return
            if c.get("kind") == "npc" and not c.get("ally"):
                if self.sl_bennies <= 0:
                    return
                self.sl_bennies -= 1
            else:
                if int(c.get("bennies", 0) or 0) <= 0:
                    return
                # Über benny_adjust, damit die Hausregel „ausgegebene Bennies
                # gehen an den SL" auch beim Erholen greift - vorher zählte sie
                # nur Münze und Wegstecken, der häufigste Benny des Abends
                # (Erholen) verschwand still (Nachtlauf 13.12.2026).
                self._do_benny_adjust({"id": c["id"], "delta": -1})
        st["shaken"] = False

    def _do_remove_combatant(self, a: dict) -> None:
        rid = a.get("id")
        c = self._combatant(rid)
        if c:
            self._karte_ablegen(c)
        # Ist es ein Spieler, auch seinen Spieler-Eintrag entfernen (Kick).
        pid = c.get("playerId") if c else None
        # Wird der aktive Akteur entfernt, zum nächsten weiterrücken.
        if self.active_id == rid:
            self._advance_active()
            self.phase = "gate"
            self.timer_ends_at = None
        # Offene Anfragen dieses Teilnehmers verwerfen.
        self.requests = [r for r in self.requests if r.get("combatantId") != rid]
        self.combatants = [x for x in self.combatants if x["id"] != rid]
        if pid:
            self.players = [p for p in self.players if p["id"] != pid]

    def _do_clear_defeated(self, a: dict) -> None:
        """Entfernt alle ausgeschalteten GEGNER auf einmal – keine Verbündeten,
        keine Spieler (die bleiben, auch wenn K.O.)."""
        def is_defeated_enemy(c):
            return (c.get("kind") == "npc" and not c.get("ally")
                    and (c.get("status") or {}).get("out"))
        vids = {c["id"] for c in self.combatants if is_defeated_enemy(c)}
        if not vids:
            return
        for c in self.combatants:
            if c["id"] in vids:
                self._karte_ablegen(c)
        # War der aktive Akteur dabei, zum nächsten verbleibenden weiterrücken.
        if self.active_id in vids:
            # Die Ausgeschalteten sind K.O. - _advance_active ueberspringt sie.
            self._advance_active()
            self.phase = "gate"
            self.timer_ends_at = None
        self.requests = [r for r in self.requests if r.get("combatantId") not in vids]
        self.combatants = [x for x in self.combatants if x["id"] not in vids]

    def _do_unbench_all(self, a: dict) -> None:
        """Alle pausierten Figuren auf einmal zurück in den Kampf – das
        Gegenstück zu „Kampf abräumen", sonst müsste der SL jeden einzeln holen."""
        for c in self.combatants:
            c["benched"] = False
        self._resort()

    def _do_clear_all(self, a: dict) -> None:
        """Kampf komplett abräumen: Gegner und Verbündete verschwinden, Spieler
        werden nur pausiert. Sie bleiben verbunden, behalten ihren Charakter und
        stehen nicht mehr auf dem Zonen-Board; der SL holt sie mit „Wieder rein"
        zurück, ohne dass jemand neu beitreten muss. Danach ist alles wie nach
        „Zurücksetzen" (Runde 0, frisches Deck)."""
        self.combatants = [c for c in self.combatants if c.get("kind") == "player"]
        for c in self.combatants:
            c["benched"] = True
            c["groupId"] = None
        self.groups = []
        self._do_reset(a)   # sammelt die Karten ein, Runde/Phase/Anfragen auf null

    def _do_end_combat(self, a: dict) -> None:
        """🏁 Kampf beenden (Kalle, 11.11.2026): Gegner und Verbündete weg, der
        Tisch steht wieder da wie zu Beginn des Abends - Spieler NICHT pausiert,
        zurück in ihrer Startzone, Runde 0. Nach „Kampf abräumen" (pausiert)
        stand an jedem Handy „Du bist gerade nicht im Kampf" samt grauer Liste,
        und der SL musste noch „Alle wieder rein" drücken, bis es ruhig aussah.
        Wer vorher schon pausiert war (Spieler fehlt heute), bleibt es. Wunden
        und Bennies bleiben."""
        self.combatants = [c for c in self.combatants if c.get("kind") == "player"]
        for c in self.combatants:
            c["groupId"] = None
            c["zone"] = DEFAULT_ZONE_PLAYER
            self._kampfzustaende_weg(c)
        self.groups = []
        self._do_reset(a)   # sammelt die Karten ein, Runde/Phase/Anfragen auf null
        self._resort()

    # Karten austeilen --------------------------------------------------------

    def _deal(self, new_round: bool) -> None:
        # Ausgeschaltete GEGNER sind raus aus dem Kampf: keine Karte, weg aus
        # Liste und Board (Stefan). Bis zum Austeilen bleiben sie stehen - so
        # sieht man sie fallen und kann einen Fehlklick noch heilen/rückgängig
        # machen. Verbündete und Spieler bleiben wie gehabt.
        self._do_clear_defeated({})
        # Wer bei einer NEUEN Runde noch abwartet, bleibt im Abwarten und
        # bekommt keine neue Karte (SWADE; Kalle 26.11.2026: „V3 ist gut").
        # Vorher war das Abwarten beim Austeilen still weg. Nicht bei einer
        # Gruppenkarten-Kopie - die Karte liegt beim Ersten der Gruppe.
        halten = {c["id"] for c in self.combatants
                  if new_round and self.round > 0 and c.get("held") and c.get("card")
                  and not c.get("karteGeteilt") and not c.get("benched")
                  and not (c.get("status") or {}).get("out")}
        self._collect_cards(halten)
        # Selbstheilung: Waren mehr Figuren im Kampf als Karten, hat der
        # DeckManager ein zweites Deck angebrochen - danach lag jede Karte doppelt
        # im Stapel, auch wenn die Horde längst weg war. Nach dem Einsammeln
        # müssen es genau 54 verschiedene sein (mit den gehaltenen), sonst frisch mischen.
        gehalten = [c["card"] for c in self.combatants if c["id"] in halten]
        ids = [k.get("id") for k in self.deck + self.discard + gehalten]
        if len(ids) != 54 or len(set(ids)) != 54:
            frei = {k["id"] for k in gehalten}
            self.deck = engine.shuffle([k for k in engine.full_deck() if k["id"] not in frei])
            self.discard = []
        # Regelkonform: wurde letzte Runde ein Joker gezogen, jetzt komplett mischen.
        if self.reshuffle_next:
            self.deck = engine.shuffle(self.deck + self.discard)
            self.discard = []
            self.reshuffle_next = False
        dm = engine.DeckManager(self.deck, self.discard)
        gruppen: dict = {}      # Gruppenkarte: (Seite, Basisname) -> Karte des Ersten
        for c in self.combatants:
            if c.get("benched"):
                # Pausierte Figuren erhalten keine Karte (nehmen nicht am Kampf teil).
                c["card"] = None
                c["draw"] = None
                continue
            if c["id"] in halten:
                c["draw"] = None
                c["ran"] = False
                c["moved"] = False
                continue
            schluessel = self._gruppenschluessel(c)
            if schluessel and schluessel in gruppen:
                # Savage Worlds: gleiche Statisten handeln gemeinsam auf EINER Karte.
                c["card"] = dict(gruppen[schluessel])
                c["draw"] = None
                c["karteGeteilt"] = True
                c["revealed"] = True
                c["ran"] = False
                c["moved"] = False
                continue
            kept, seq = engine.deal_one_combatant(dm, c.get("talents", []))
            if schluessel:
                gruppen[schluessel] = kept
            c["card"] = kept
            c["jokerLohnOffen"] = engine.is_joker(kept)
            # Ziehsequenz für die schrittweise Aufdeck-Animation (nur bei Talent).
            c["draw"] = seq if len(seq) > 1 else None
            c["drawTalente"] = self._zieh_talente(c, seq)
            # Aufdeck-Status: NPCs sofort offen, Spieler verdeckt bis zum Antippen.
            c["revealed"] = (c.get("kind") == "npc")
            c["ran"] = False   # „Gerannt"-Markierung gilt nur bis zur nächsten Runde
            c["moved"] = False  # Bewegungs-Budget: 1 Zug = 1 Spieler-Bewegung
        # Wegstecken geht nur gleich nach dem Treffer - mit der neuen Runde ist
        # die Frage vorbei.
        for c in self.combatants:
            c.pop("wegstecken", None)
        self.deck = dm.deck
        self.discard = dm.discard
        self.joker_active = dm.joker_drawn
        if dm.joker_drawn:
            self.joker_flash += 1
            self.reshuffle_next = True
        if self.round == 0:
            # Eindeutig über Abende hinweg (Sekunden-Zeitstempel statt 1, 2, 3):
            # das Handy merkt sich die zuletzt gesehene Nummer. Nach „Neu"
            # statt „Fortsetzen" fing der Zähler wieder bei 1 an - wer letztes
            # Mal drei Kämpfe hatte, sprang beim dritten Kampf heute nicht mehr
            # auf ⚔ Kampf (Tiefenprüfung 26.11.2026).
            self.kampf_nr = max(self.kampf_nr + 1, now_ms() // 1000)
        if new_round:
            # Erst ab der ZWEITEN Runde zählt runter: vor dem ersten Austeilen
            # gesetzt („Schiff bricht · 3", der ⏳ steht schon da, sobald
            # Gegner am Tisch sind), stand der Countdown in Runde 1 sonst
            # schon auf 2 - eine Runde gestohlen. Effekte genauso
            # (Tiefenprüfung 26.11.2026).
            if self.round > 0:
                self._effekte_runterzaehlen()
                if self.countdown and self.countdown["runden"] > 0:
                    self.countdown["runden"] -= 1
            self.round += 1
        elif self.round == 0:
            self.round = 1
        self._resort()
        # Zug-Ablauf zurücksetzen: erster Akteur, aber im Freigabe-Gate.
        # Wer weiter abwartet, ist nicht von selbst dran (er greift ein).
        # Kann keiner dran sein (alle abwartend/K.O.), steht die Erste MIT
        # Karte im Gate. Nicht stumpf combatants[0]: waren alle pausiert, stand
        # ein Pausierter ohne Karte da - nach „Alle zurück" + Freigeben hatte
        # er einen Zug ohne Karte (Nachtlauf 3, 12.12.2026, Gruppen-Zufall).
        self.active_id = self._naechster_ab(0) or next(
            (c["id"] for c in self.combatants if c.get("card") and not c.get("benched")), None)
        self.phase = "gate"
        self.timer_ends_at = None

    # Charakterbogen (Spickzettel) ---------------------------------------------
    # Die Spieler tragen ihre Werte selbst ein (Stefan: „nur die Spieler").
    # Gespeichert am Roster-Charakter, damit er Neustart und Neu-Beitreten
    # übersteht; die Figur trägt eine Kopie zum Anzeigen.

    def bogen_setzen(self, cid: Optional[str], roh) -> None:
        c = self._combatant(cid)
        if not c or not isinstance(roh, dict):
            return
        bogen = _bogen_sauber(roh)
        c["bogen"] = bogen
        char = next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        if char is not None:
            char["bogen"] = bogen
            self.save_roster()
        self.save_session()

    def steckbrief_setzen(self, cid: Optional[str], roh) -> None:
        """Steckbrief hängt nur am Roster-Charakter (übersteht Neustart und
        Neu-Beitritt); die Handys finden ihn über ``characterId`` der Figur."""
        c = self._combatant(cid)
        char = next((r for r in self.roster if c and r.get("id") == c.get("characterId")), None)
        if char is None:
            return
        char["steckbrief"] = _steckbrief_sauber(roh)
        self.save_roster()

    # Eigene Notizen (Spieler, am Handy) ---------------------------------------
    # NSC-Namen, Hinweise, Beute: hängen am Charakter (bleiben bis zum nächsten
    # Abend, reisen in der Sicherung mit) und gehen nur an das eigene Handy.

    def notizen_setzen(self, cid: Optional[str], eintraege) -> bool:
        """Ganze Liste der Notiz-Einträge setzen (das Handy schickt nach jeder
        Änderung alles - es sind nur ein paar Zeilen, und so kann nichts
        auseinanderlaufen). Ein Text (Handy mit 1.5.34/35) wird zeilenweise übernommen."""
        c = self._combatant(cid)
        if not c or not isinstance(eintraege, (str, list)):
            return False
        char = next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        if char is None:
            return False
        liste = _notizen_liste(eintraege)
        # Passt nicht alles hinein: ablehnen statt still kürzen - sonst fielen
        # die ältesten Einträge hinten weg (Rechte-Prüfung 20.11.2026). Das
        # Handy meldet „voll" schon vorher; das hier fängt alte Handys ab.
        if isinstance(eintraege, list):
            gueltig = sum(1 for i, e in enumerate(eintraege[:MAX_NOTIZ_EINTRAEGE * 2]) if _notiz_eintrag(e, i))
            if len(liste) < gueltig:
                return False
        if char.get("notizen") == liste:
            return False
        char["notizen"] = liste
        self.save_roster()
        return True

    def karte_sl(self, a: dict) -> None:
        """🗺 SL ändert die Himmelskarte. „neu" legt zuerst eine 👥 Orte-Notiz
        an (der SL ist keine Figur, gruppen_notiz geht für ihn nicht) und
        reist dann hin – „Weiterreisen nach …" an einen Ort, den es noch nicht
        gibt, ist ein Schritt, nicht zwei."""
        if a.get("op") == "neu":
            name = " ".join(str(a.get("name") or "").split())[:80] if isinstance(a.get("name"), str) else ""
            if not name:
                return
            vorhanden = next((e for e in self.gruppen_notizen if e.get("thema") == "Orte"
                              and e["text"].split("\n")[0].strip().lower() == name.lower()), None)
            if vorhanden is None:
                if len(self.gruppen_notizen) >= MAX_NOTIZ_EINTRAEGE:
                    return
                if sum(_notiz_groesse(x) for x in self.gruppen_notizen) + len(name) + 200 > MAX_NOTIZEN:
                    return
                vorhanden = {"id": _new_id("ort"), "text": name, "thema": "Orte", "erledigt": False,
                             "von": "Spielleiter", "ts": now_ms(), "geaendert": now_ms()}
                self.gruppen_notizen.insert(0, vorhanden)
                self.save_gruppen_notizen()
            a = {"op": "reisen", "id": vorhanden["id"]}
        ids = {e["id"] for e in self.gruppen_notizen if e.get("thema") == "Orte"}
        neu = karte.aendern(self.karte, a, lambda nid: nid in ids)
        if neu is not None:
            self.karte = neu
            self.save_karte()

    def notizen_fuer(self, player_id: Optional[str]) -> list:
        if not player_id:
            return []
        c = next((x for x in self.combatants if x.get("playerId") == player_id), None)
        char = c and next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        return _notizen_liste((char or {}).get("notizen")) if char else []

    def gruppen_notiz(self, cid: Optional[str], a: dict) -> bool:
        """👥 Gruppen-Notiz ändern. Einzelne Schritte statt ganzer Liste: hier
        schreiben mehrere Handys gleichzeitig, eine ganze Liste vom einen
        hätte den frischen Eintrag des anderen überschrieben."""
        c = self._combatant(cid)
        if not c or not isinstance(a, dict):
            return False
        op = a.get("op")
        liste = self.gruppen_notizen
        if op == "neu":
            e = _notiz_eintrag(a.get("eintrag"), len(liste))
            if not e or len(liste) >= MAX_NOTIZ_EINTRAEGE or any(x["id"] == e["id"] for x in liste):
                return False
            if sum(_notiz_groesse(x) for x in liste) + _notiz_groesse(e) > MAX_NOTIZEN:
                return False
            # Schreiber setzt der SERVER: vorher galt, was das Handy schickte,
            # und jeder konnte eine Notiz als „Korgo" anlegen (Rechte-Prüfung
            # 20.11.2026). Rückgängig nach Löschen bringt den alten Schreiber
            # zurück - aber nur den, den der Server sich beim Löschen gemerkt hat.
            alt = self._geloeschte_gruppen_notizen.pop(e["id"], None)
            for feld in ("von", "vonId", "ts"):
                e.pop(feld, None)
            if alt is not None:
                e.update(alt)
            else:
                e["von"], e["vonId"] = c.get("name", "")[:60], c.get("characterId") or c["id"]
            e.setdefault("ts", now_ms())
            e.setdefault("geaendert", e["ts"])
            pos = a.get("index")
            pos = pos if isinstance(pos, int) and 0 <= pos <= len(liste) else 0
            liste.insert(pos, e)
        else:
            i = next((k for k, x in enumerate(liste) if x["id"] == a.get("id")), None)
            if i is None:
                return False
            if op == "loeschen":
                weg = liste.pop(i)
                merk = self._geloeschte_gruppen_notizen
                merk[weg["id"]] = {k: weg[k] for k in ("von", "vonId", "ts") if k in weg}
                while len(merk) > 30:
                    merk.pop(next(iter(merk)))
            elif op == "aendern":
                neu = dict(liste[i])
                for feld in ("text", "thema", "erledigt", "felder"):
                    if feld in a:
                        neu[feld] = a[feld]
                neu = _notiz_eintrag(neu, i)
                if not neu or neu == liste[i]:
                    return False
                # Länger geworden und passt nicht mehr: ablehnen wie bei „neu".
                if sum(_notiz_groesse(x) for x in liste) - _notiz_groesse(liste[i]) + _notiz_groesse(neu) > MAX_NOTIZEN:
                    return False
                # Abhaken ist keine Änderung am Inhalt (sonst rutschte ein
                # erledigter Eintrag in „Zuletzt geändert" nach oben).
                if any(neu.get(k) != liste[i].get(k) for k in ("text", "thema", "felder")):
                    neu["geaendert"] = now_ms()
                liste[i] = neu
            else:
                return False
        self.save_gruppen_notizen()
        return True

    # Geld (Börse je Charakter + 👥 Gruppenkasse) -----------------------------
    # Hängt wie die Notizen am Charakter (reist in der Sicherung mit, kein
    # Undo-Ziel). Rechenregeln und Verlauf: geld.py.

    @staticmethod
    def _geld_von(char: Optional[dict]) -> dict:
        char = char or {}
        st, vl = geld.stand(char.get("geld")), geld.verlauf(char.get("geldVerlauf"))
        return {"stand": st, "verlauf": vl,
                "steine": geld.steine(char.get("faterSteine"), st["fater"], vl, char.get("name", ""))}

    def _char_von_figur(self, cid: Optional[str]) -> Optional[dict]:
        c = self._combatant(cid) if cid else None
        return c and next((r for r in self.roster if r.get("id") == c.get("characterId")), None)

    def geld_fuer(self, player_id: Optional[str]) -> Optional[dict]:
        if not player_id:
            return None
        c = next((x for x in self.combatants if x.get("playerId") == player_id), None)
        char = c and next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        return self._geld_von(char) if char else None

    def _boerse(self, char: dict) -> tuple[dict, list]:
        """Stand + Verlauf eines Charakters zum Ändern (bereinigt, am Charakter)."""
        char["geld"] = geld.stand(char.get("geld"))
        char["geldVerlauf"] = geld.verlauf(char.get("geldVerlauf"))
        return char["geld"], char["geldVerlauf"]

    def _steine(self, char: Optional[dict]) -> list:
        """Fater-Steine eines Charakters bzw. (None) der Gruppenkasse zum
        Ändern - auf den Stand gebracht (siehe geld.steine)."""
        if char is None:
            k = self.gruppenkasse
            k["steine"] = geld.steine(k.get("steine"), k["stand"]["fater"], k["verlauf"], geld.KASSE_NAME)
            return k["steine"]
        # _boerse NICHT erneut aufrufen: es legt neue Objekte an, und die
        # Aufrufer buchen gerade auf den alten (die Buchung wäre still weg).
        if not isinstance(char.get("geld"), dict) or not isinstance(char.get("geldVerlauf"), list):
            self._boerse(char)
        st, vl = geld.stand(char["geld"]), char["geldVerlauf"]
        char["faterSteine"] = geld.steine(char.get("faterSteine"), st["fater"], vl, char.get("name", ""))
        return char["faterSteine"]

    def geld_spieler(self, cid: Optional[str], a: dict) -> bool:
        """Handy bucht in der eigenen Börse bzw. mit der Gruppenkasse.

        was: bezahlen (eigene Börse), einlegen | herausnehmen (eigene Börse ↔
        Kasse), kasse_bezahlen (direkt aus der Kasse), wechseln (eine Stufe
        in eine andere, in der Börse oder mit konto="gruppe" in der Kasse).
        Spieler bewegen nur Geld, das schon da ist - neues Geld kommt allein
        vom SL (geld_sl). Früher gab es hier „einstecken" (Börse +n aus dem
        Nichts); Kalle 20.11.2026: „Spieler können sich selber Geld geben -
        macht keinen Sinn." Ein altes Handy, das es noch schickt, bucht nichts.
        Alles oder nichts: geht eine Seite ins Minus, passiert gar nichts."""
        char = self._char_von_figur(cid)
        if char is not None and isinstance(a, dict) and a.get("was") == "wechseln":
            # Auf Wunsch wechseln (Kalle 28.11.2026) - in der eigenen Börse
            # oder in der Kasse (die gehört allen, wie Herausnehmen).
            if a.get("konto") == "gruppe":
                if not geld.wechseln(self.gruppenkasse["stand"], self.gruppenkasse["verlauf"], a,
                                     char.get("name", ""), char.get("id", "")):
                    return False
                self.save_gruppenkasse()
                return True
            st, vl = self._boerse(char)
            if not geld.wechseln(st, vl, a, char.get("name", ""), char.get("id", "")):
                return False
            self.save_roster()
            return True
        p = geld.posten(a) if isinstance(a, dict) else None
        if char is None or p is None:
            return False
        art, n = p
        was, text = a.get("was"), geld.wofuer(a)
        name, cid_char = char.get("name", ""), char.get("id", "")
        kasse_s, kasse_v = self.gruppenkasse["stand"], self.gruppenkasse["verlauf"]
        eigen_s, eigen_v = self._boerse(char)
        # Fater: welche Steine? Das Handy schickt die IDs des angetippten
        # Steins mit (Vitrine); ohne Wahl gehen die zuletzt dazugekommenen.
        fater, wahl = art == "fater", a.get("steine")
        if fater:
            eigen_st, kasse_st = self._steine(char), self._steine(None)
            quelle = kasse_st if was in ("herausnehmen", "kasse_bezahlen") else eigen_st
            if not geld.steine_da(quelle, wahl):
                return False   # angetippter Stein ist schon weg: lieber nichts als ein anderer
        if was == "bezahlen":
            if not geld.geht(eigen_s, art, -n):
                return False
            geld.buchen(eigen_s, eigen_v, art, -n, name, text, cid_char)
            if fater:
                geld.steine_nehmen(eigen_st, n, wahl)
            self.save_roster()
            return True
        if was in ("einlegen", "herausnehmen"):
            d = n if was == "herausnehmen" else -n
            if not (geld.geht(eigen_s, art, d) and geld.geht(kasse_s, art, -d)):
                return False
            geld.buchen(eigen_s, eigen_v, art, d, name,
                        text or ("Aus der Gruppenkasse" if d > 0 else "In die Gruppenkasse"), cid_char)
            geld.buchen(kasse_s, kasse_v, art, -d, name,
                        text or ("Herausgenommen" if d > 0 else "Eingelegt"), cid_char)
            if fater and d > 0:
                geld.steine_ablegen(eigen_st, geld.steine_nehmen(kasse_st, n, wahl), name)
            elif fater:
                geld.steine_ablegen(kasse_st, geld.steine_nehmen(eigen_st, n, wahl), geld.KASSE_NAME)
            self.save_roster()
            self.save_gruppenkasse()
            return True
        if was == "kasse_bezahlen":
            if not geld.geht(kasse_s, art, -n):
                return False
            geld.buchen(kasse_s, kasse_v, art, -n, name, text, cid_char)
            if fater:
                geld.steine_nehmen(kasse_st, n, wahl)
            self.save_gruppenkasse()
            return True
        return False

    def geld_sl(self, a: dict) -> bool:
        """SL gibt oder nimmt - einem, mehreren („an jeden") oder der Kasse.
        ziele: Liste aus Charakter-IDs und/oder "gruppe". Beim Nehmen alles
        oder nichts: hat einer zu wenig, bleibt bei allen alles, wie es war."""
        p = geld.posten(a) if isinstance(a, dict) else None
        ziele = a.get("ziele") if isinstance(a, dict) else None
        if p is None or not isinstance(ziele, list) or not ziele or a.get("was") not in ("geben", "nehmen"):
            return False
        art, n = p
        d = n if a["was"] == "geben" else -n
        konten, halter = [], []
        for z in dict.fromkeys(ziele):
            if z == "gruppe":
                konten.append((self.gruppenkasse["stand"], self.gruppenkasse["verlauf"]))
                halter.append(None)
                continue
            char = next((r for r in self.roster if isinstance(r, dict) and r.get("id") == z), None)
            if char is None:
                return False
            konten.append(self._boerse(char))
            halter.append(char)
        if not all(geld.geht(st, art, d) for st, _ in konten):
            return False
        text = geld.wofuer(a) or ("Vom Spielleiter" if d > 0 else "Vom Spielleiter abgezogen")
        for (st, vl), wer in zip(konten, halter):
            # Fater: Steine VOR der Buchung holen - sonst würden sie aus der
            # neuen Verlaufszeile „nachgeholt" und dann doppelt angelegt.
            liste = self._steine(wer) if art == "fater" else None
            geld.buchen(st, vl, art, d, "Spielleiter", text, "sl")
            if liste is None:
                continue
            bei = geld.KASSE_NAME if wer is None else wer.get("name", "")
            if d > 0:
                for _ in range(d):
                    liste.append(geld.neuer_stein(text, "Spielleiter", bei, geld.naechster_ton(liste)))
            else:
                geld.steine_nehmen(liste, -d, a.get("steine"))
        self.save_roster()
        if "gruppe" in ziele:
            self.save_gruppenkasse()
        return True

    def namen_fuer_notizen(self, fuer_spieler: bool) -> list[str]:
        """Namen für die Vorschläge beim Tippen einer Notiz: die Charaktere der
        Runde und die Namen/Orte aus den (freigegebenen) Protokollen. NICHT aus
        Gegner-Vorlagen oder Spickzettel - das verriete den Spielern, was der
        SL vorbereitet hat."""
        from . import namen as N
        erg = [r.get("name") for r in self.roster if isinstance(r, dict)]
        for p in self.protokolle[:N.PROTOKOLLE_FUER_NAMEN * 2]:
            if isinstance(p, dict) and (p.get("freigegeben") or not fuer_spieler):
                erg += N.fachwoerter(p.get("text") or "")
        gesehen, aus = set(), []
        for n in erg:
            if isinstance(n, str) and n.strip() and n.strip().lower() not in gesehen:
                gesehen.add(n.strip().lower())
                aus.append(n.strip())
        return aus[:500]

    def figur_rueckseite_setzen(self, cid: Optional[str], wert) -> None:
        """Rückseite für die Karten EINER Figur (Standard/Profil/eigenes Bild).
        Wird am Charakter gemerkt, damit sie beim nächsten Abend wieder da ist.
        Den Joker verrät das nicht: alle Karten dieser Figur sehen hinten gleich aus."""
        c = self._combatant(cid)
        if not c:
            return
        c["rueckseite"] = _figur_rueckseite(wert)
        char = next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        if char is not None:
            char["rueckseite"] = c["rueckseite"]
            self.save_roster()
        self.save_session()

    def talente_setzen(self, cid: Optional[str], talente, gluck, grosses_gluck) -> None:
        c = self._combatant(cid)
        if not c or not isinstance(talente, list):
            return
        # Nur Texte: ein Handy mit kaputtem Stand schickte sonst z. B. ein
        # Objekt in der Liste, dict.fromkeys warf „unhashable" - die Talente
        # blieben still ungespeichert (Nachttest 04.12.2026, Müll-Eingaben).
        sauber = [t for t in dict.fromkeys(x for x in talente if isinstance(x, str)) if t in TALENTS]
        # Kühler Kopf und Sehr Kühler Kopf schließen sich aus - das stärkere gilt.
        if "sehr_kuehler_kopf" in sauber and "kuehler_kopf" in sauber:
            sauber.remove("kuehler_kopf")
        werte = {"talents": sauber, "gluck": bool(gluck), "grosses_gluck": bool(grosses_gluck)}
        c.update(werte)
        char = next((r for r in self.roster if r.get("id") == c.get("characterId")), None)
        if char is not None:
            char.update(werte)
            self._in_verlauf(char, werte)
            self.save_roster()
        self.save_session()

    # Dauer-Effekte ------------------------------------------------------------
    # „Betäubt, noch 2 Runden", „Schutz, 5 Runden": hängen an der Figur
    # (c["effekte"]) und zählen bei jeder NEUEN Runde eins runter. Läuft einer
    # aus, verschwindet er und der SL bekommt eine Meldung - vorher musste er
    # sich das alles selbst merken. runden = 0 heißt „ohne Ablauf".

    def _do_effect_add(self, a: dict) -> None:
        c = self._combatant(a.get("id"))
        name = (a.get("name") or "").strip()[:40]
        if not c or not name:
            return
        try:
            runden = max(0, min(99, int(a.get("runden") or 0)))
        except (TypeError, ValueError):
            runden = 0
        c.setdefault("effekte", []).append({"id": _new_id("eff"), "name": name, "runden": runden})

    def _do_effect_remove(self, a: dict) -> None:
        c = self._combatant(a.get("id"))
        if c:
            c["effekte"] = [e for e in c.get("effekte", []) if e.get("id") != a.get("effekt")]

    def _do_effect_adjust(self, a: dict) -> None:
        """Restdauer von Hand nachstellen (+/-1), z. B. wenn eine Macht verlängert wird."""
        c = self._combatant(a.get("id"))
        if not c:
            return
        for e in c.get("effekte", []):
            if e.get("id") == a.get("effekt") and e.get("runden", 0) > 0:
                e["runden"] = max(1, min(99, e["runden"] + (1 if int(a.get("delta", 1)) > 0 else -1)))

    def _effekte_runterzaehlen(self) -> None:
        for c in self.combatants:
            bleiben = []
            for e in c.get("effekte", []):
                if e.get("runden", 0) > 0:
                    e["runden"] -= 1
                    if e["runden"] <= 0:
                        self.effekt_meldungen.append({
                            "id": _new_id("em"),
                            "text": f"{e['name']} bei {c['name']} ist abgelaufen",
                        })
                        continue
                bleiben.append(e)
            c["effekte"] = bleiben
        self.effekt_meldungen = self.effekt_meldungen[-10:]

    def _do_deal_current(self, a: dict) -> None:
        self._deal(new_round=False)

    def _do_new_round(self, a: dict) -> None:
        # Neue Kampfrunde = die Heilen-Runde ist vorbei. Sonst blieb ihr Panel
        # an Stelle des Kampfs stehen, und der SL sah den neuen Kampf nicht
        # (Nachtlauf 13.12.2026).
        self.heilrunde = None
        self._deal(new_round=True)

    @staticmethod
    def _zieh_talente(c: dict, seq: list) -> Optional[list]:
        """Talente, mit denen gezogen wurde - für die Schilder der Aufdeck-
        Animation („Kühler Kopf: schwächere fliegt"). Das Handy las sie aus den
        AKTUELLEN Talenten: wer nach dem Austeilen noch umstellte (Zögerlich
        raus), sah auf einem verworfenen Ass „Schnell – 5 oder weniger"
        (Nachtlauf 2, 20.12.2026)."""
        if len(seq) < 2:
            return None
        return [t for t in c.get("talents", []) if t in engine.TALENT_DRAW]

    def _do_redraw(self, a: dict) -> None:
        c = self._combatant(a.get("id"))
        # Pausierte Figuren bekommen keine Karten (siehe _do_bench). Sonst lag
        # nach „🔄 Neu ziehen" im Menü einer pausierten Figur eine Karte bei
        # ihr fest, die bis zur nächsten Runde im Stapel fehlte (Nachtlauf
        # 19.12.2026).
        if not c or c.get("benched"):
            return
        self._karte_ablegen(c)          # eigene Karte -> gehört nicht mehr zur Gruppe
        dm = engine.DeckManager(self.deck, self.discard)
        kept, seq = engine.deal_one_combatant(dm, c.get("talents", []))
        c["card"] = kept
        c["jokerLohnOffen"] = engine.is_joker(kept)
        c["draw"] = seq if len(seq) > 1 else None
        c["drawTalente"] = self._zieh_talente(c, seq)
        c["held"] = False
        c["revealed"] = (c.get("kind") == "npc")   # neu gezogen -> Spieler deckt neu auf
        self.deck = dm.deck
        self.discard = dm.discard
        if dm.joker_drawn:
            self.joker_active = True
            self.joker_flash += 1
            self.reshuffle_next = True
        self._resort()

    # ⏳ Countdown -------------------------------------------------------------

    def _do_countdown_setzen(self, a: dict) -> None:
        cd = _countdown_sauber({"text": a.get("text"), "runden": a.get("runden")})
        if cd and cd["runden"] >= 1:
            self.countdown = cd

    def _do_countdown_stellen(self, a: dict) -> None:
        """+/-1 von Hand (Spieler haben Zeit gewonnen / verloren)."""
        if not self.countdown:
            return
        try:
            d = int(a.get("delta", 0))
        except (TypeError, ValueError):
            return
        self.countdown["runden"] = max(0, min(COUNTDOWN_MAX, self.countdown["runden"] + d))

    def _do_countdown_weg(self, a: dict) -> None:
        self.countdown = None

    def _do_reshuffle(self, a: dict) -> None:
        self.deck = engine.shuffle(self.deck + self.discard)
        self.discard = []

    def _do_reset(self, a: dict) -> None:
        self._collect_cards()
        self.deck = engine.shuffle(engine.full_deck())
        self.discard = []
        self.round = 0
        self.phase = "idle"
        self.active_id = None
        self.timer_ends_at = None
        self.joker_active = False
        self.reshuffle_next = False
        self.requests = []   # Anfragen aus dem alten Kampf verwerfen
        # Wegstecken geht nur gleich nach dem Treffer - nach dem Kampf stand
        # die Frage sonst weiter am Handy (Nachttest 10.12.2026).
        for c in self.combatants:
            c.pop("wegstecken", None)
            # Effekte mit Rundenzahl („Schutz, 3 Runden") leben nur im Kampf.
            # Sie standen sonst nach 🏁 Kampf beenden weiter am Spieler und
            # liefen im nächsten Kampf (auch am nächsten Abend) noch volle
            # 3 Runden (Nachtlauf 3, 14.12.2026). Ohne Ablauf (0) bleibt.
            if isinstance(c.get("effekte"), list):
                c["effekte"] = [e for e in c["effekte"]
                                if isinstance(e, dict) and not e.get("runden")]
        # Runden gibt es nur im Kampf - ein Countdown aus dem alten Kampf
        # liefe sonst im nächsten weiter („Schiff bricht" im Wirtshaus).
        self.countdown = None

    # Zug-/Timer-Steuerung ----------------------------------------------------

    def _do_set_timer(self, a: dict) -> None:
        try:
            self.timer_seconds = max(1, min(600, int(a.get("seconds", TIMER_STANDARD))))
        except (TypeError, ValueError):
            pass
        if self.phase == "running" and self.timer_ends_at is not None:
            self.timer_ends_at = self._uhr_ab_jetzt()
        self.save_settings()   # letzter Wert bleibt Default

    def _do_release(self, a: dict) -> None:
        """SL gibt den nächsten Zug frei: Timer des aktuellen Akteurs startet."""
        if not self.combatants:
            return
        if self.active_id is None:
            # Runde durch: nicht wieder beim Ersten (laengst fertigen) anfangen.
            self.active_id = self._naechster_ab(0)
            if self.active_id is None:
                return
        self.phase = "running"
        # Wegstecken geht nur gleich nach dem Treffer: beginnt der eigene Zug,
        # ist die Frage vorbei - sonst stand sie vor Erholen/Angreifen/Zug
        # beenden, und wer sie überging, kam mit seinem Zug nicht weiter.
        aktiv = self._combatant(self.active_id)
        if aktiv:
            aktiv.pop("wegstecken", None)
        self._zug_uhr_starten()

    def _uhr_ab_jetzt(self) -> Optional[int]:
        """Ende der Zug-Uhr ab jetzt - oder keine Uhr, wenn der SL den Timer
        ausgeschaltet hat (dann endet der Zug nur per ✓/Weiter)."""
        if not self.funktionen.get("timer", True):
            return None
        return now_ms() + self.timer_seconds * 1000

    def _zug_uhr_starten(self) -> None:
        """Zug läuft los: Uhr ab jetzt - außer der Aktive ist angeschlagen und
        muss erst die Erholungs-Probe würfeln. Dann wartet die Uhr, bis sie
        entschieden ist (_probe_pruefen)."""
        c = self._combatant(self.active_id) if self.active_id else None
        if c and self._probe_offen(c):
            self.probe_wartet_id = c["id"]
            self.timer_ends_at = None
        else:
            self.probe_wartet_id = None
            self.timer_ends_at = self._uhr_ab_jetzt()

    def _probe_pruefen(self) -> None:
        """Nach jeder Aktion: ist die Probe des Aktiven entschieden (nicht mehr
        angeschlagen - egal ob per Probe, Benny oder SL-Menü - oder verpatzt),
        startet seine Uhr. Ein anderer Zug räumt beide Merker ab."""
        if self.probe_verpatzt_id and self.probe_verpatzt_id != self.active_id:
            self.probe_verpatzt_id = None
        pid = self.probe_wartet_id
        if pid is None:
            return
        if self.phase != "running" or self.active_id != pid:
            self.probe_wartet_id = None
            return
        if not self._probe_offen(self._combatant(pid)):
            self.probe_wartet_id = None
            self.timer_ends_at = self._uhr_ab_jetzt()

    def _probe_offen(self, c: Optional[dict]) -> bool:
        """Muss der Aktive erst würfeln, bevor seine Uhr läuft? Angeschlagen
        (Erholung, solange nicht verpatzt) oder Betäubt (Konstitution)."""
        st = (c or {}).get("status") or {}
        if not c or st.get("out"):
            return False
        wackelt = self.funktion("wunden") and st.get("shaken") and self.probe_verpatzt_id != c["id"]
        betaeubt = self.conditions_enabled and st.get("stunned")
        return bool(wackelt or betaeubt)

    def _do_probe_verpatzt(self, a: dict) -> None:
        """Erholungs-Probe verpatzt: bleibt angeschlagen (darf sich nur noch
        bewegen), aber die Uhr läuft jetzt. Vorher beendete „Nicht geschafft"
        gleich den Zug."""
        c = self._combatant(a.get("id"))
        if c and c["id"] == self.active_id and (c.get("status") or {}).get("shaken"):
            self.probe_verpatzt_id = c["id"]

    def funktion(self, name: str) -> bool:
        return self.funktionen.get(name, True)

    def _timer_anhalten(self, cid) -> None:
        """Der Aktive handelt (greift an, erholt sich): Uhr anhalten, damit er in
        Ruhe würfeln kann (Stefan: 6 s waren dafür zu hart). Der Zug endet dann
        mit „Zug beenden", über den SL oder nach dem Angriff."""
        if cid and cid == self.active_id and self.phase == "running":
            self.timer_ends_at = None

    def _weiter_nach_zug(self) -> None:
        """Nach einem beendeten Zug: normal wartet die Runde auf die Freigabe
        durch den SL. Ist die Auto-Freigabe an, laeuft der naechste Zug sofort
        los - spart bei vielen Gegnern einen Klick pro Figur."""
        self._advance_active()
        if self.auto_release and self.active_id:
            self.phase = "running"
            self._zug_uhr_starten()
        else:
            self.phase = "gate"
            self.timer_ends_at = None

    def _zug_fertig(self) -> None:
        """Aktueller Zug ist durch. Bei einer Gruppenkarte ist es der Zug der
        GANZEN Gruppe - alle fertig, weiter geht es nach dem letzten von ihnen."""
        cur = self._combatant(self.active_id) if self.active_id else None
        if cur:
            gruppe = self.kartengruppe(cur)
            for x in gruppe:
                x["done"] = True
                # Nach dem eigenen Zug liegt die Karte offen - auch wenn der
                # Spieler nie getippt hat (SL hat durchgedrückt, Uhr lief ab).
                # Sonst blieb sie für alle verdeckt, und ein Joker zahlte nie
                # seinen Joker-Lohn (Nachtlauf 1, 15.12.2026).
                if x.get("card"):
                    x["revealed"] = True
                self._zustaende_ablaufen(x)
            self.active_id = gruppe[-1]["id"]
        self._weiter_nach_zug()

    def _do_confirm_turn(self, a: dict) -> None:
        """Aktueller Akteur (oder SL) bestätigt den Zug -> Freigabe-Gate."""
        self._zug_fertig()

    def _do_timeout(self, a: dict) -> None:
        """Timer ausgelaufen: Zug endet."""
        self._zug_fertig()

    def benutzte_bilder(self) -> set[str]:
        """Alle Bild-Dateinamen, die irgendwo noch gebraucht werden."""
        benutzt: set[str] = set()
        quellen = (self.roster, self.bestiary, self.allies, self.combatants)
        for liste in quellen:
            for eintrag in liste:
                for feld in ("image", "rueckseite"):     # eigene Rückseite zählt auch
                    url = eintrag.get(feld)
                    if isinstance(url, str) and url.startswith("/uploads/"):
                        benutzt.add(url.rsplit("/", 1)[-1])
                # Foto vom Papierbogen - sonst räumte „Alte Bilder aufräumen"
                # es weg, weil es an keiner Figur als Bild hängt.
                foto = (eintrag.get("bogen") or {}).get("foto") if isinstance(eintrag.get("bogen"), dict) else None
                if isinstance(foto, str) and foto.startswith("/uploads/"):
                    benutzt.add(foto.rsplit("/", 1)[-1])
        for begegnung in self.encounters:
            for g in begegnung.get("members") or []:
                url = g.get("image")
                if isinstance(url, str) and url.startswith("/uploads/"):
                    benutzt.add(url.rsplit("/", 1)[-1])
        if isinstance(self.rueckseite_bild, str) and self.rueckseite_bild.startswith("/uploads/"):
            benutzt.add(self.rueckseite_bild.rsplit("/", 1)[-1])   # sonst „aufgeräumt"
        if schiff.bild_gueltig(self.schiff.get("bild")):
            benutzt.add(self.schiff["bild"].rsplit("/", 1)[-1])     # Bild von Unser Schiff
        if isinstance(self.tv_image, dict):
            # Der Eintrag heisst "imageUrl" (siehe _do_message) - unter "url"
            # stand nie etwas, dadurch galt ein Bild, das GERADE auf dem TV
            # liegt, als verwaist und wurde beim Aufraeumen geloescht.
            url = self.tv_image.get("imageUrl") or self.tv_image.get("url")
            if isinstance(url, str) and url.startswith("/uploads/"):
                benutzt.add(url.rsplit("/", 1)[-1])
        # Bilder in SL-Nachrichten: stehen im Verlauf am Handy. Aufräumen ließ
        # dort sonst ein kaputtes Bild zurück (Extra-Prüfung 09.12.2026).
        for m in self.messages:
            url = m.get("imageUrl") if isinstance(m, dict) else None
            if isinstance(url, str) and url.startswith("/uploads/"):
                benutzt.add(url.rsplit("/", 1)[-1])
        return benutzt

    def verwaiste_bilder(self) -> list:
        """Hochgeladene Bilder, auf die nichts mehr zeigt. Sie sammeln sich
        sonst endlos an - jedes ersetzte Portraet bleibt liegen."""
        if not UPLOAD_DIR.is_dir():
            return []
        benutzt = self.benutzte_bilder()
        return sorted(p for p in UPLOAD_DIR.iterdir()
                      if p.is_file() and p.name not in benutzt)

    def bilder_aufraeumen(self) -> dict:
        """Verwaiste Bilder loeschen. Gibt Anzahl und freigewordenen Platz zurueck."""
        weg, bytes_frei = 0, 0
        for p in self.verwaiste_bilder():
            try:
                groesse = p.stat().st_size
                p.unlink()
                weg += 1
                bytes_frei += groesse
            except OSError:
                pass          # gesperrt/in Benutzung - beim naechsten Mal
        return {"geloescht": weg, "bytes": bytes_frei}

    def _do_set_auto_release(self, a: dict) -> None:
        """SL: naechsten Zug automatisch freigeben statt jedes Mal zu klicken."""
        self.auto_release = bool(a.get("on", False))
        self.save_settings()

    def _kann_dran_sein(self, c: dict) -> bool:
        """Darf diese Figur den naechsten Zug bekommen? Pausierte, K.O.,
        schon fertige und abwartende Figuren nicht - und ohne Karte (mitten in
        der Runde dazugekommen) auch nicht. Vorher ging der Zug stumpf an den
        naechsten in der Liste: nach einem Eingreifen bekam ein schon fertiger
        Gegner einen zweiten Zug, ein K.O. oder Pausierter war „dran", und am
        Rundenende teilte die Leertaste nicht aus, weil noch jemand aktiv war.
        Die Anzeige „danach: …" (naechsterAkteur in app.js) prueft dasselbe."""
        if c.get("benched") or c.get("done") or c.get("held"):
            return False
        if (c.get("status") or {}).get("out"):
            return False
        return bool(c.get("card")) or self.round == 0

    def _naechster_ab(self, start: int) -> Optional[str]:
        return next((c["id"] for c in self.combatants[start:] if self._kann_dran_sein(c)), None)

    def _advance_active(self) -> None:
        self.probe_verpatzt_id = None
        order = [c["id"] for c in self.combatants]
        start = order.index(self.active_id) + 1 if self.active_id in order else 0
        self.active_id = self._naechster_ab(start)

    def _do_set_active(self, a: dict) -> None:
        """SL springt manuell zu einem Akteur (z. B. Korrektur)."""
        if self._combatant(a.get("id")):
            self.active_id = a.get("id")
            self.phase = "gate"
            self.timer_ends_at = None

    # Abwarten (nur Joker-Halter) --------------------------------------------

    def _do_hold(self, a: dict) -> None:
        """Aktion aufsparen. In Savage Worlds darf das JEDE Figur (nicht nur
        Joker-Halter) – sie greift dann spaeter ein."""
        c = self._combatant(a.get("id"))
        # K.O. steht im Status, nicht an der Figur (c["out"] gab es nie).
        if c and c.get("card") and not (c.get("status") or {}).get("out"):
            c["held"] = True
            if self.active_id == c["id"]:
                self.phase = "gate"
                self.timer_ends_at = None
                self._advance_active()

    def _do_intervene(self, a: dict) -> None:
        """Ein abwartender Joker-Halter greift ein: wird sofort aktiver Akteur."""
        c = self._combatant(a.get("id"))
        # Nur wer noch mitkämpft: ein K.O. oder pausierter Abwartender bekam
        # vorher per „Jetzt eingreifen!" (Knopf blieb am Handy) einen Zug -
        # ohne Karte bzw. am Boden (Nachtlauf 2, 11.12.2026).
        if (c and c.get("held") and c.get("card") and not c.get("benched")
                and not (c.get("status") or {}).get("out") and self.round > 0):
            c["held"] = False
            c["done"] = False
            self.active_id = c["id"]
            self.phase = "running"
            self._zug_uhr_starten()

    # Nachrichten -------------------------------------------------------------

    def _do_message(self, a: dict) -> None:
        target = a.get("target", "all")   # "all" | playerId | "beamer" | [playerId, …]
        # Flüstern an mehrere: Liste von Spielern. Eine Liste mit nur einem
        # Eintrag wird zur normalen Einzel-Nachricht (einheitlich im Verlauf).
        if isinstance(target, list):
            target = list(dict.fromkeys(t for t in target if isinstance(t, str) and t))
            if not target:
                return
            if len(target) == 1:
                target = target[0]
        text = (a.get("text") or "").strip()
        image_url = a.get("imageUrl")
        # Bennies gleich mitschicken („Gut gespielt! +1 Benny"). An „alle" bekommt
        # jede Wild Card eines verbundenen Spielers welche, sonst nur der Empfänger.
        try:
            bennies = max(0, min(10, int(a.get("bennies") or 0)))
        except (TypeError, ValueError):
            bennies = 0
        if bennies and target != "beamer":
            empfaenger = [c for c in self.combatants
                          if c.get("kind") == "player" and c.get("isWildCard") and c.get("playerId")
                          and _nachricht_an(target, c.get("playerId"))]
            for c in empfaenger:
                c["bennies"] = max(0, int(c.get("bennies", 0))) + bennies
            if empfaenger:
                zeile = f"🪙 +{bennies} {'Benny' if bennies == 1 else 'Bennies'}"
                text = f"{text}\n{zeile}" if text else zeile
        if not text and not image_url:
            return
        # Ziel Beamer/TV: Bild großflächig auf dem TV anzeigen (kein Chat-Eintrag).
        if target == "beamer":
            self.tv_image = {"imageUrl": image_url, "text": text, "ts": now_ms()}
            return
        msg = {
            "id": _new_id("msg"),
            "target": target,
            "sender": a.get("sender", "gm"),   # "gm" | "mimi" | "kampf"
            "text": text,
            "imageUrl": image_url,
            "ts": now_ms(),
        }
        # Treffer/Heilung am eigenen Handy anders einfärben als Angriffsergebnisse.
        if a.get("art") in ("getroffen", "geheilt", "weggesteckt", "geweckt"):
            msg["art"] = a["art"]
        self.messages.append(msg)
        self.messages = _nachrichten_kuerzen(self.messages)

    def _do_resolve_attack(self, a: dict) -> None:
        """SL entscheidet über einen gemeldeten Angriff eines Spielers:
        ``ergebnis`` = "daneben" | "kein_schaden" | "treffer" (mit ``steigerungen``).
        Der Treffer wird eingetragen, der ANGREIFER bekommt nur das Ergebnis als
        kurze Meldung (keine Werte des Ziels), auf Wunsch endet sein Zug gleich mit."""
        req = next((r for r in self.requests if r["id"] == a.get("id") and r.get("kind") == "attack"), None)
        if not req:
            return
        self.requests = [r for r in self.requests if r["id"] != req["id"]]
        angreifer = self._combatant(req.get("combatantId"))
        ziel = self._combatant((req.get("detail") or {}).get("targetId"))
        ergebnis = a.get("ergebnis")
        # Verdeckte Gegner: auch in der Ergebnis-Meldung nur der Tarnname -
        # Nachrichten gehen an alle Handys, der echte Name soll dort nicht landen.
        name = (self._tarnname(ziel) if ziel.get("anon") else ziel.get("name", "?")) if ziel else "das Ziel"
        andere = ""   # Meldung für die übrigen Spieler, nur bei echter Wirkung
        wer = angreifer.get("name", "?") if angreifer else "Jemand"
        if ergebnis == "treffer" and ziel and not (ziel.get("status") or {}).get("out"):
            st = ziel.setdefault("status", default_status())
            vorher_w, vorher_s = st.get("wounds", 0), st.get("shaken", False)
            self._do_apply_hit({"id": ziel["id"], "steigerungen": a.get("steigerungen"),
                                "vonId": angreifer["id"] if angreifer else None})
            st = ziel["status"]
            neue_w = st.get("wounds", 0) - vorher_w
            if st.get("out"):
                text = f"⚔ Treffer! {name} ist ausgeschaltet ☠"
                andere = f"☠ {wer} schaltet {name} aus"
            elif neue_w > 0:
                wunden = f"{neue_w} Wunde{'n' if neue_w > 1 else ''}"
                text = f"⚔ Treffer! {name} erleidet {wunden}"
                andere = f"⚔ {wer} trifft – {name} erleidet {wunden}"
            elif st.get("shaken") and not vorher_s:
                text = f"⚔ Treffer! {name} ist angeschlagen"
                andere = f"⚔ {wer} trifft – {name} ist angeschlagen"
            else:
                text = f"⚔ Treffer auf {name}"
                andere = f"⚔ {wer} trifft {name}"
        elif ergebnis == "treffer" and ziel:
            # Ziel lag schon am Boden (zwei Angriffe auf denselben Gegner, der
            # erste schaltete ihn aus). Vorher kam hier „Daneben" - obwohl der
            # SL „Treffer" gedrückt hatte (Nachtlauf 2, 12.12.2026).
            text = f"⚔ Treffer – {name} liegt schon am Boden"
        elif ergebnis == "kein_schaden":
            text = f"🛡 Getroffen – aber {name} steckt es weg"
        else:
            text = f"⚔ Daneben – {name} wurde nicht getroffen"
        # Die anderen am Tisch sollen Treffer und KOs auch mitbekommen (Kalle,
        # 15.10.2026) - bis dahin erfuhr nur der Angreifer davon. Daneben/
        # „steckt es weg" bleibt beim Angreifer, das wäre am Tisch nur Rauschen.
        # Eigene Liste statt "all": der Angreifer hat seine Meldung schon.
        if andere:
            # Auch der Getroffene nicht - Spieler gegen Spieler: der hat seine
            # eigene Treffer-Meldung schon (_treffer_melden).
            schon = {(angreifer or {}).get("playerId"), (ziel or {}).get("playerId")}
            uebrige = [p["id"] for p in self.players if p["id"] not in schon]
            if uebrige:
                self._do_message({"target": uebrige, "sender": "kampf", "text": andere})
        if angreifer and angreifer.get("playerId"):
            self._do_message({"target": angreifer["playerId"], "sender": "kampf", "text": text})
        if a.get("zugEnde") and angreifer and self.active_id == angreifer["id"]:
            self._zug_fertig()

    def _do_clear_messages(self, a: dict) -> None:
        self.messages = []

    def _do_clear_tv_image(self, a: dict) -> None:
        self.tv_image = None

    # Spieler-Anfragen (Spieler ändern nichts selbst, sondern fragen an) -------

    @staticmethod
    def _anfrage_sauber(a: dict) -> Optional[dict]:
        """Anfrage vom Handy prüfen - sie kommt ungefiltert vom Spieler und
        reist danach in JEDEM Update an alle Geräte. Vorher ging jede Länge
        durch (500 000 Zeichen Beschriftung im Test), und ein ``detail``, das
        kein Objekt war, ließ sich beim SL nur noch ablehnen, nie annehmen
        (Durchleuchtung 10.11.2026). None = keine gültige Anfrage."""
        kind = a.get("kind")
        if kind not in ANFRAGE_ARTEN:
            return None
        roh = a.get("detail")
        if roh is None:
            roh = {}
        if not isinstance(roh, dict) or len(roh) > 12:
            return None
        detail = {}
        for k, v in roh.items():
            if not isinstance(k, str) or len(k) > 30:
                return None
            if isinstance(v, str):
                v = v[:200]
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                # Zahlen (Benny ±, Wunden ±) nur in Tisch-Größe.
                if v != v or abs(v) > 99:
                    return None
            elif not (v is None or isinstance(v, bool)):
                return None
            detail[k] = v
        label = a.get("label")
        label = " ".join(label.split())[:120] if isinstance(label, str) else ""
        return {**a, "kind": kind, "detail": detail, "label": label}

    def _do_request(self, a: dict) -> None:
        cid = a.get("combatantId")
        c = self._combatant(cid)
        if not c:
            return
        a = self._anfrage_sauber(a)
        if a is None:
            return
        # Nicht endlos sammeln (ein Handy, das in Schleife anfragt).
        if len(self.requests) >= MAX_ANFRAGEN:
            return
        kind = a.get("kind")
        detail = a.get("detail") or {}
        erholen = kind == "recover" or (kind == "status" and detail == {"shaken": False})
        # Drei Schalter, getrennt: Angreifen hat einen eigenen (Stefan will ihn
        # ausprobieren, ohne das ganze Anfragen-System einzuschalten); Erholen
        # ist keine Anfrage mehr und geht immer; der Rest nur mit Anfragen an.
        # Benny ausgeben gilt ebenfalls SOFORT (Kalle, 11.11.2026): die eigenen
        # Bennies gehören dem Spieler, der SL musste bisher jedes Mal ✓ drücken,
        # während der Spieler mit dem Würfeln wartete. Er sieht nur eine
        # Einblendung. Geht auch, wenn die übrigen Anfragen abgeschaltet sind.
        if kind == "benny":
            try:
                delta = int(detail.get("delta", -1))
            except (TypeError, ValueError):
                return
            if delta != -1 or not self.funktion("bennies") or not c.get("isWildCard"):
                return
            if int(c.get("bennies", 0) or 0) <= 0:
                return
            self._do_benny_adjust({"id": cid, "delta": -1})
            rest = int(c.get("bennies", 0) or 0)
            self.effekt_meldungen.append({
                "id": _new_id("em"), "icon": "🪙",
                "text": f"{c.get('name', '?')} gibt einen Benny aus (noch {rest})",
            })
            self.effekt_meldungen = self.effekt_meldungen[-10:]
            return
        if kind == "attack":
            if not self.spieler_angriff or not self.funktion("angriff"):
                return
        elif not erholen and not self.requests_enabled:
            return                      # Anfragen sind abgeschaltet
        # Erholen (Probe geschafft oder Benny) gilt SOFORT - der SL muss nichts
        # bestätigen, bekommt aber eine kurze Einblendung (Stefan). Vorher lag
        # es als Anfrage beim SL, und der Spieler hing so lange angeschlagen fest.
        if erholen:
            if not (c.get("status") or {}).get("shaken"):
                return
            mit_benny = kind == "recover" and bool(detail.get("benny"))
            self._do_recover({"id": cid, "benny": mit_benny})
            if (c.get("status") or {}).get("shaken"):
                return                  # Benny fehlte - nichts passiert
            # Die Uhr startet jetzt (_probe_pruefen) - die Probe ist gewürfelt.
            self.effekt_meldungen.append({
                "id": _new_id("em"), "icon": "🪙" if mit_benny else "✓",
                "text": f"{c.get('name', '?')} gibt einen Benny aus und ist erholt" if mit_benny
                        else f"{c.get('name', '?')} hat sich erholt (Probe geschafft)",
            })
            self.effekt_meldungen = self.effekt_meldungen[-10:]
            return
        if kind == "attack":
            self._timer_anhalten(cid)
        # Doppelte gleiche Anfrage vermeiden.
        for r in self.requests:
            if r["combatantId"] == cid and r["kind"] == a.get("kind") and r.get("detail") == a.get("detail"):
                return
        self.requests.append({
            "id": _new_id("req"),
            "combatantId": cid,
            "name": c.get("name", "?"),
            "playerName": c.get("playerName", ""),
            "kind": a.get("kind", ""),
            "detail": a.get("detail") or {},
            "label": (a.get("label") or "").strip(),
            "ts": now_ms(),
        })

    def _do_resolve_request(self, a: dict) -> None:
        req = next((r for r in self.requests if r["id"] == a.get("id")), None)
        if not req:
            return
        # Alte Sitzung mit kaputter Anfrage: nie am Annehmen hängen bleiben.
        if not isinstance(req.get("detail"), dict):
            req["detail"] = {}
        if a.get("apply"):
            cid = req["combatantId"]
            if req["kind"] == "benny":
                self._do_benny_adjust({"id": cid, "delta": req["detail"].get("delta", -1)})
            elif req["kind"] == "recover":
                self._do_recover({"id": cid, "benny": (req.get("detail") or {}).get("benny")})
            elif req["kind"] == "status":
                d = dict(req["detail"])
                if "woundsDelta" in d:
                    c = self._combatant(cid)
                    cur = (c.get("status") or {}).get("wounds", 0) if c else 0
                    lim = max_wounds(c, self.statisten_ko) if c else 3
                    try:
                        delta = int(d.pop("woundsDelta"))
                    except (TypeError, ValueError):
                        delta = 0
                    d = {"wounds": max(0, min(lim + 1, cur + delta))}
                # Kennung zuletzt: ein selbst gebautes ``detail`` mit „id“
                # traf sonst beim Annehmen eine FREMDE Figur (Spieler fragt
                # „Erholen“ an, der SL nimmt an, ein Gegner fällt um).
                self._do_set_status({**d, "id": cid})
        self.requests = [r for r in self.requests if r["id"] != a.get("id")]

    def _do_toggle_sound(self, a: dict) -> None:
        self.sound_enabled = not self.sound_enabled
        self.save_settings()

    # Bennies ----------------------------------------------------------------

    def _do_set_benny_start(self, a: dict) -> None:
        try:
            self.benny_start = max(0, min(20, int(a.get("value", 1))))
        except (TypeError, ValueError):
            pass
        self.save_settings()   # letzter Wert bleibt Default

    def _do_set_kampfhilfe(self, a: dict) -> None:
        """Optionale Kampfhilfen an/aus (Schaden rechnen, Gruppenkarte). Gilt
        dauerhaft wie die übrigen Einstellungen. (Spieler geben keinen Schaden
        mehr ein - Stefan: das sagen sie am Tisch an.)"""
        feld = {"schadenRechnen": "schaden_rechnen", "gruppenKarte": "gruppen_karte",
                "spielerAngriff": "spieler_angriff"}.get(a.get("name"))
        if feld:
            setattr(self, feld, bool(a.get("on")))
            if feld == "spieler_angriff" and not self.spieler_angriff:
                self.requests = [r for r in self.requests if r.get("kind") != "attack"]
            self.save_settings()

    def _do_set_funktionen(self, a: dict) -> None:
        """Teile der App an/aus (🎛 „Was nutzen wir heute?"). ``werte`` ist ein
        Teil-Satz {name: bool}; Zusatz-Zustände und Anfragen laufen über ihre
        alten Felder. Treffer ohne Wunden ergibt keinen Sinn (ein Treffer IST
        angeschlagen/Wunde) - darum ziehen sich die beiden gegenseitig mit."""
        werte = a.get("werte")
        if not isinstance(werte, dict):
            return
        for k, v in werte.items():
            if k in FUNKTIONEN:
                self.funktionen[k] = bool(v)
        if "zustaende" in werte:
            self.conditions_enabled = bool(werte["zustaende"])
        if "anfragen" in werte:
            self._do_set_requests_enabled({"on": bool(werte["anfragen"])})
        if "angriff" in werte and werte["angriff"]:
            self.funktionen["wunden"] = True
        elif "wunden" in werte and not werte["wunden"]:
            self.funktionen["angriff"] = False
        if not self.funktionen["angriff"]:
            self.requests = [r for r in self.requests if r.get("kind") != "attack"]
        if not self.funktionen["timer"] and self.phase == "running":
            self.timer_ends_at = None
        # Wegstecken kostet einen Benny und dreht Wunden zurück: schaltet der
        # SL eins davon ab, gilt ein offenes Angebot nicht mehr. Sonst stand
        # „1 Wunde – wegstecken?" weiter groß am Handy, obwohl Wunden
        # ausgeblendet waren, und kam beim Wiedereinschalten Runden später
        # zurück (Nachtlauf 1, 17.12.2026).
        if not (self.funktionen["wunden"] and self.funktionen["bennies"]):
            for c in self.combatants:
                c.pop("wegstecken", None)
        self.save_settings()

    def _do_set_rueckseite(self, a: dict) -> None:
        """Eigenes Bild für die Kartenrückseite (für ALLE Karten gleich - darf den
        Joker nicht verraten). None = die grüne Standard-Rückseite."""
        url = a.get("url")
        self.rueckseite_bild = url if _rueckseite_gueltig(url) else None
        self.save_settings()

    def _do_set_requests_enabled(self, a: dict) -> None:
        """Anfragen der Spieler ganz abschalten (dann sehen sie den Knopf nicht)."""
        self.requests_enabled = bool(a.get("on", True))
        if not self.requests_enabled:
            # offene Anfragen wegräumen - Angriffe haben ihren eigenen Schalter
            self.requests = [r for r in self.requests if r.get("kind") == "attack"]
        self.save_settings()

    def _do_set_anon(self, a: dict) -> None:
        """SL deckt einen einzelnen Gegner auf oder verdeckt ihn wieder."""
        c = self._combatant(a.get("id"))
        if c and c.get("kind") == "npc" and not c.get("ally"):
            c["anon"] = bool(a.get("on", False))

    def _do_set_conditions_enabled(self, a: dict) -> None:
        """Zusatz-Zustaende (Verwundbar/Abgelenkt/Am Boden/Betaeubt) ein- oder
        ausblenden. Gesetzte Flags bleiben erhalten, sind nur unsichtbar."""
        self.conditions_enabled = bool(a.get("on", True))
        self.save_settings()

    def _do_set_statisten_ko(self, a: dict) -> None:
        """Bei welcher Wunde sind Statisten raus? (1 = Regelbuch, 2/3 = Hausregel)"""
        try:
            self.statisten_ko = max(1, min(3, int(a.get("value", 1))))
        except (TypeError, ValueError):
            return
        for c in self.combatants:
            self._wunden_einpassen(c)
        self.save_settings()

    def _do_set_auto_incap(self, a: dict) -> None:
        self.auto_incap = bool(a.get("on", True))
        self.save_settings()

    def _do_set_benny_to_gm(self, a: dict) -> None:
        self.benny_to_gm = bool(a.get("on", True))
        self.save_settings()

    def _do_benny_adjust(self, a: dict) -> None:
        c = self._combatant(a.get("id"))
        if not c or not c.get("isWildCard"):
            return
        try:
            delta = int(a.get("delta", 0))
        except (TypeError, ValueError):
            return
        before = max(0, int(c.get("bennies", 0)))
        c["bennies"] = max(0, before + delta)
        # Hausregel (optional): ein von einem SPIELER ausgegebener Benny wandert in
        # den SL-Pool. Nur echte Ausgaben zählen (nicht wenn schon bei 0).
        if self.benny_to_gm and delta < 0 and c.get("kind") == "player":
            self.sl_bennies += before - c["bennies"]

    def _do_benny_refresh(self, a: dict) -> None:
        """Setzt alle Wild Cards auf ihren Startwert (+ Glück-Boni) – auch die
        gemerkten Stände der Charaktere, die gerade nicht im Kampf sind."""
        for c in self.combatants:
            if c.get("isWildCard"):
                c["bennies"] = self._starting_bennies(c)
        for r in self.roster:
            if r.get("isWildCard", True):
                r["bennies"] = self._starting_bennies(r)

    def _bennies_merken(self) -> bool:
        """Benny-Stand jeder Spielerfigur an ihren Charakter zurückschreiben.
        Vorher hingen Bennies nur an der Kampf-Figur: wurde sie entfernt oder
        trat der Spieler neu bei, stand er wieder auf dem Startwert. Liefert
        True, wenn sich etwas geändert hat (dann Roster speichern)."""
        geaendert = False
        for c in self.combatants:
            if not (c.get("characterId") and c.get("isWildCard")):
                continue
            char = next((r for r in self.roster if r.get("id") == c["characterId"]), None)
            if char is not None and char.get("bennies") != c.get("bennies", 0):
                char["bennies"] = c.get("bennies", 0)
                geaendert = True
        return geaendert

    def _do_sl_benny_adjust(self, a: dict) -> None:
        try:
            delta = int(a.get("delta", 0))
        except (TypeError, ValueError):
            return
        self.sl_bennies = max(0, self.sl_bennies + delta)

    # Spielerverwaltung (nicht persistenzkritisch, aber gespeichert) ----------

    def set_player_connected(self, player_id: str, connected: bool) -> None:
        for p in self.players:
            if p["id"] == player_id:
                p["connected"] = connected
        if not connected and self._offline_aufdecken():
            self._joker_lohn_pruefen()
            self.save_session()

    def _offline_aufdecken(self) -> bool:
        """Ist eine Spielerfigur dran, deren Handy nicht verbunden ist, deckt
        der Server ihre Karte auf. Sonst blieb sie den ganzen Zug (und danach)
        verdeckt - Akku leer, WLAN weg oder SL-gesteuert ohne Handy: niemand
        konnte tippen. Mit Handy deckt der Spieler weiter selbst auf (Kalle)."""
        c = self._combatant(self.active_id) if self.active_id else None
        if not c or not c.get("card") or c.get("revealed") or c.get("kind") == "npc":
            return False
        p = next((p for p in self.players if p["id"] == c.get("playerId")), None)
        if p and p.get("connected"):
            return False
        # Gleich nach „Fortsetzen" sind ALLE Handys noch getrennt - sie melden
        # sich erst in den nächsten Sekunden zurück. Die erste SL-Aktion deckte
        # sonst die Karte dessen auf, der gerade dran war (und zahlte einen
        # verdeckten Joker-Lohn aus), obwohl sein Handy gleich wieder da war
        # (Nachtlauf 3, 18.12.2026; fiel in CI auf dem langsamen Windows auf).
        if p and time.monotonic() - getattr(self, "_fortgesetzt_um", -1e9) < FORTSETZEN_GNADE:
            return False
        c["revealed"] = True
        return True

    def _ist_ko(self, cid) -> bool:
        c = self._combatant(cid) if cid else None
        return bool(c and (c.get("status") or {}).get("out"))

    def _ko_im_zug(self, war_dran, war_ko: bool) -> None:
        """Fällt die Figur, die gerade dran ist (Treffer, SL stellt Wunden),
        ist ihr Zug vorbei. Sonst stand am Handy unter „Ausgeschaltet" weiter
        „Du bist dran!" mit laufender Uhr, ⚔ Angreifen und Abwarten - und der
        SL musste den Zug einer K.O.-Figur von Hand beenden (Nachtlauf 1,
        16.12.2026). Nur beim Wechsel auf K.O. und nur ohne Gruppenkarte: bei
        Statisten auf einer Karte handeln die anderen weiter."""
        if war_ko or not war_dran or self.active_id != war_dran:
            return
        if self.phase not in ("running", "gate") or not self._ist_ko(war_dran):
            return
        c = self._combatant(war_dran)
        if len(self.kartengruppe(c)) > 1:
            return
        self._zug_fertig()

    def _ko_aufdecken(self) -> None:
        """Ausgeschaltete Spielerfiguren bekommen weiter eine Karte, kommen aber
        nie dran, und seit 2.0.72 hat ihr Handy keinen „Karte aufdecken“-Knopf
        mehr. Ihre Karte blieb so die ganze Runde verdeckt - und ein Joker
        zahlte nie seinen Joker-Lohn (Nachtlauf 1, 16.12.2026). Also legt der
        Server sie offen hin: es gibt nichts zu verbergen."""
        for c in self.combatants:
            if (c.get("card") and not c.get("revealed")
                    and (c.get("status") or {}).get("out")):
                c["revealed"] = True

    def charakter_aktiv_belegt(self, character_id, ausser_player_id=None) -> Optional[str]:
        """Wird dieser Charakter gerade von einem VERBUNDENEN Geraet gespielt?

        Uebernehmen ist genau dann richtig, wenn der alte Spieler weg ist
        (Verbindung verloren, Speicher geleert, rausgeflogen). Sitzt er noch
        aktiv dran, waere es ein Diebstahl - er faende sich ohne Vorwarnung
        wieder auf der Beitrittsseite. Rueckgabe: Name der Figur oder None."""
        c = next((x for x in self.combatants if x.get("characterId") == character_id), None)
        if not c or not c.get("playerId") or c["playerId"] == ausser_player_id:
            return None
        p = next((p for p in self.players if p["id"] == c["playerId"]), None)
        return c.get("name") if (p and p.get("connected")) else None

    def charakter_anlegen(self, name: str) -> Optional[dict]:
        """Ein Spieler legt sich beim Beitritt selbst einen Charakter an, statt
        auf den SL zu warten. Gibt es den Namen schon, wird dieser Charakter
        genommen (Tippfehler-Dubletten wie „Tessa"/„tessa" sollen nicht
        entstehen); der SL kann jederzeit nachbearbeiten."""
        name = (name or "").strip()[:40]
        if not name:
            return None
        vorhanden = next((r for r in self.roster
                          if (r.get("name") or "").strip().lower() == name.lower()), None)
        if vorhanden:
            return vorhanden
        char = {"id": _new_id("char"), "name": name, "isWildCard": True,
                "talents": [], "gluck": False, "grosses_gluck": False, "image": None}
        self.roster.append(char)
        self._in_verlauf(char)
        self.save_roster()
        return char

    def register_player(self, name: str, character_id: Optional[str],
                        existing_player_id: Optional[str]) -> Optional[dict]:
        """Spieler anmelden. Rueckgabe None = Charakter unbekannt oder fehlt (der
        Aufrufer meldet das dem Handy, statt einen Spieler ohne Figur anzulegen)."""
        # Ohne Charakter kein Beitritt mehr. Frueher wurde daraus ein „Gast", der
        # als volle Figur in Reihenfolge und Zonen mitspielte (Kalle, 14.10.2026:
        # „Gast macht ja überall mit??"). Nur wer schon eine Figur hat (z. B. ein
        # Gast aus einer alten Sitzung), kommt so wieder rein.
        if not character_id and not self.hat_eigene_figur(existing_player_id):
            return None
        # Unbekannter Charakter: typischerweise eine ID aus einer FRUEHEREN Runde,
        # die noch im Handy-Speicher lag. Frueher entstand daraus still ein
        # Spieler OHNE Figur - das Handy sah keine eigene Figur, zeigte wieder
        # die Beitrittsseite, und jeder weitere Versuch lief ins Leere.
        if character_id and not any(r.get("id") == character_id for r in self.roster) \
                and not any(c.get("characterId") == character_id for c in self.combatants):
            return None

        # Rejoin: bekannte Spieler-ID wiederverwenden.
        player = next((p for p in self.players if p["id"] == existing_player_id), None) \
            if existing_player_id else None
        if player:
            player["connected"] = True
            player["name"] = name or player["name"]
            eigene = [c for c in self.combatants if c.get("playerId") == player["id"]]
            for c in eigene:                       # Spielernamen auch am Teilnehmer
                c["playerName"] = name or c.get("playerName", "")
            if eigene:
                return player
            # Bekannter Spieler OHNE Figur: jetzt eine zuordnen. Frueher kam hier
            # direkt ein "return" - die frisch gewaehlte Figur wurde ignoriert.
            player["characterId"] = character_id
            player_id = player["id"]
        else:
            # Das Handy bringt seine alte ID mit (z. B. nach einem Server-Neustart,
            # bevor der SL „Fortsetzen" geklickt hat) -> behalten. Dann passt es
            # nach dem Fortsetzen sofort wieder zu seiner gespeicherten Figur,
            # statt mit einer neuen ID vor der Beitrittsseite zu stehen.
            player_id = existing_player_id or _new_id("plr")
            player = {"id": player_id, "name": name, "connected": True,
                      "characterId": character_id}
            self.players.append(player)

        if character_id:
            # Steht die Figur schon im Kampf? Dann UEBERNEHMEN statt ein zweites
            # Mal anlegen. Passiert, wenn jemand rausgeflogen ist oder die
            # gespeicherte Spieler-ID verloren hat (neuer Tab, Speicher geleert)
            # und denselben Charakter erneut waehlt.
            vorhanden = next((c for c in self.combatants
                              if c.get("characterId") == character_id), None)
            if vorhanden:
                alte_id = vorhanden.get("playerId")
                vorhanden["playerId"] = player_id
                vorhanden["playerName"] = name
                # Verwaisten Spielereintrag der alten Sitzung aufraeumen - aber
                # nur, wenn dort niemand mehr dranhaengt (sonst haette man die
                # Figur jemandem weggenommen, der noch verbunden ist).
                if alte_id and alte_id != player_id:
                    self.players = [pl for pl in self.players
                                    if pl["id"] != alte_id or pl.get("connected")]
            else:
                char = next((r for r in self.roster if r["id"] == character_id), None)
                if char:
                    self.add_combatant_from_character(char, player_id, player_name=name)
        return player

    # --- Geräte-Schlüssel -------------------------------------------------------
    # Die Spieler-ID allein reichte zum Wiederbeitreten - und jedes Handy kennt
    # die IDs ALLER Spieler (stehen im Zustand an jeder Figur). Wer im Browser
    # die eigene ID gegen die eines anderen tauschte, übernahm dessen Figur
    # mitten im Spiel und bekam sein Geflüstertes und seine privaten Notizen
    # (Prüfung 05.11.2026). Jetzt bekommt jedes Gerät beim Beitritt zusätzlich
    # einen geheimen Schlüssel, der nie an andere Geräte geht.

    def _gespeicherter_spieler(self, player_id: str) -> Optional[dict]:
        """Spielereintrag aus der Sitzung, die noch auf „Fortsetzen" wartet."""
        if not self.resume_available:
            return None
        gespeichert = _read_json(SESSION_FILE)
        spieler = gespeichert.get("players") if isinstance(gespeichert, dict) else None
        return next((p for p in spieler or [] if isinstance(p, dict) and p.get("id") == player_id), None)

    def schluessel_passt(self, player_id: Optional[str], schluessel) -> bool:
        """Darf ein Gerät mit dieser Spieler-ID weitermachen? Einträge ohne
        Schlüssel (Handys von vor 2.0.2) passen zu jedem - sie bekommen beim
        Beitritt einen und sind ab dann geschützt."""
        if not player_id:
            return True
        p = next((x for x in self.players if x.get("id") == player_id), None) \
            or self._gespeicherter_spieler(player_id)
        erwartet = p.get("schluessel") if p else None
        if not erwartet:
            return True
        return isinstance(schluessel, str) and secrets.compare_digest(erwartet, schluessel)

    def schluessel_fuer(self, player: dict, mitgebracht=None) -> str:
        """Schlüssel des Spielers (legt ihn an, falls er noch keinen hat). Bringt
        das Handy einen gültigen mit (Beitritt vor „Fortsetzen"), bleibt der."""
        if not player.get("schluessel"):
            ok = isinstance(mitgebracht, str) and 16 <= len(mitgebracht) <= 100
            player["schluessel"] = mitgebracht if ok else secrets.token_urlsafe(24)
        return player["schluessel"]

    def hat_eigene_figur(self, player_id: Optional[str]) -> bool:
        """Steht schon eine Figur dieses Geraets im Kampf? Dann darf es auch ohne
        Charakter-ID wieder beitreten (es bekommt seine Figur zurueck)."""
        return bool(player_id) and any(c.get("playerId") == player_id for c in self.combatants)
