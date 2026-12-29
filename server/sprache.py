"""Spracherkennung für die Spielabend-Aufnahme: live mitschreiben und danach
genau transkribieren - beides in der App, lokal und ohne Konto.

Vorgeschichte: Erst lief das über noScribe (fremdes Programm, 3 GB), dann über
einen eigenen „Transkribierer" als Extra-Download (1.5.25). Kalle wollte ihn
„mit drin haben, auch wenn ich aktualisiere" - darum steckt er jetzt hier, und
die Modelle liegen in ``data/modelle``: das Aktualisieren tauscht nur die
Programmdateien, ``data`` bleibt (aktualisieren.py, BEHALTEN).

Alles über sherpa-onnx (ONNX auf der CPU, kein PyTorch, keine Grafikkarte):
- Silero-VAD: wo überhaupt gesprochen wird (live und danach).
- pyannote-Segmentierung + TitaNet-Stimmabdruck: wer spricht wann. pyannote
  selbst verlangt ein Hugging-Face-Konto mit Lizenz-Klick - die ONNX-Fassungen
  liegen frei auf GitHub (k2-fsa/sherpa-onnx).
- Parakeet TDT 0.6B v3 (NVIDIA, 25 Sprachen inkl. Deutsch): der Text. Whisper
  „turbo" war vorher drin, rechnet aber jedes Stück auf 30 s aufgefüllt: live
  so langsam wie der Ton selbst, danach Faktor ~0,8 (ThinkPad 3–5 h für einen
  Abend). Parakeet brauchte im Test ein Siebtel und verhörte sich nicht öfter;
  dazu Wort-Zeitstempel, mit denen live ein Aufruf je Stück reicht.

Ton kommt aus der laufenden App-Aufnahme (webm/Opus, PyAV dekodiert): kein
zweiter Zugriff aufs Mikro, und live und danach hören exakt dasselbe.

Feinschliff 31.10.2026 (Kalle: „will dass es echt richtig gut ist"), gemessen
an einem nachgebauten Tisch (4 Piper-Stimmen, verschieden weit weg, Hall,
50-Hz-Brummen, Rauschen; Wortfehler vorher 39 %):
- Hochpass 100 Hz (Brummen, Tischklopfen, Trittschall) - half (−5 Punkte).
  Rauschunterdrückung (ffmpeg afftdn) machte es doppelt so schlecht,
  Lautstärke angleichen (speechnorm/dynaudnorm) ebenfalls schlechter - beides
  bewusst NICHT drin.
- Danach nicht mehr nur das, was die Sprechertrennung findet: die verlor am
  Tisch ein Fünftel der Sprache (leise Leute am Tischende). Jetzt findet die
  VAD die Sprache (100 %), die Sprechertrennung sagt nur noch, wer es war.
- Eigennamen aus der App (server/namen.py), englischer Unsinn aus Rauschen
  fliegt raus, Personenzahl aus der App.

Runde 2 (Kalle: „soll wirklich top sein", darf bis 4 GB): Danach hören zwei
Erkenner zu. Canary 180M (fest auf Deutsch, kann nicht ins Englische
rutschen) liefert den Text, Parakeet die Wort-Zeiten (für die Sprecher) und
die Wörter, die Canary nach einem Sprecherwechsel verschluckt. Tisch-Test
21,5 % -> 15,3 %, sauber 14,1 % -> 10,2 %. Kostet etwa doppelte Rechenzeit.
Whisper large-v3 (wie in noScribe) lief 9x langsamer als Echtzeit - raus.

Die schweren Pakete (sherpa_onnx, numpy, av) werden erst bei Gebrauch geladen:
der Server startet auch ohne sie, und die Spieler-Handys merken nichts davon.
"""

from __future__ import annotations

import json
import os
import re
import tarfile
import threading
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from . import canary_gross
from . import connex as connex_mod
from . import richtung as richtung_mod

SR = 16000                      # alle Modelle wollen 16 kHz mono
HOCHPASS_HZ = 100               # 60 Hz ließ das Brummen drin, 120 Hz brachte nichts mehr
MAX_STUECK_S = 28.0             # danach: so lang höchstens am Stück erkennen
LUECKE_ZUSAMMEN_S = 1.0         # gleicher Sprecher, Pause darunter -> ein Beitrag
# Stille um jedes Stück: ohne sie verschluckte die Erkennung im Test das letzte
# Wort jedes Beitrags („… der im Nebel" statt „… der im Nebel schwebt").
STILLE_VORNE_S, STILLE_HINTEN_S = 0.2, 1.0
# Live:
LIVE_STUECK_MAX_S = 12.0        # länger -> Text kommt zu spät
RUECKSTAU_MAX_S = 60.0          # so viel Sprache darf warten, sonst überspringen
# Gleiche Stimme, wenn Kosinus-Ähnlichkeit darüber. Im Test (3 Stimmen, 2
# männlich) lag dieselbe Person bei 0,57–0,91, verschiedene bei höchstens 0,29.
STIMME_GLEICH = 0.5
MAX_LEUTE_UNBEKANNT = 8
MIN_NEUE_STIMME_S = 1.0         # aus Fetzen keinen neuen Sprecher anlegen

_GH = "https://github.com/k2-fsa/sherpa-onnx/releases/download"
# Name -> (Download-URL, Datei/Ordner im Modellordner, ungefähre MB). Alles
# öffentlich auf GitHub, kein Konto. Archive werden entpackt.
MODELLE = {
    "vad": (f"{_GH}/asr-models/silero_vad.onnx", "silero_vad.onnx", 2),
    "segmentierung": (f"{_GH}/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2",
                      "sherpa-onnx-pyannote-segmentation-3-0", 6),
    # TitaNet trennte im Test als einziges alle drei Stimmen; WeSpeaker und
    # 3D-Speaker legten die beiden Männer zusammen.
    "stimme": (f"{_GH}/speaker-recongition-models/nemo_en_titanet_small.onnx",
               "nemo_en_titanet_small.onnx", 40),
    # Für den Durchgang danach. Erst (15.11.2026) ERes2Net large, gewählt an
    # nachgebauten Runden. Am ersten echten Abend mit Vorstellungsrunde
    # (27.11.2026, 3 h, SL + 5, viel Reinreden) wurden 10 Modelle verglichen:
    # frei sortiert trennten nur ERes2Net- und CAM++-VoxCeleb alle sechs, als
    # Paar (Abdrücke aneinandergehängt) am stabilsten - auch im zweiten Teil
    # 6 von 6, ERes2Net large und TitaNet fanden dort 2–3. Für feste Plätze
    # war ERes2Net-VoxCeleb allein am besten (88 % gegen 67 % mit TitaNet
    # klein). Beide zusammen sind halb so groß wie ERes2Net large und rund
    # 4x schneller. Nur danach, und nur wenn das Mikro keine Richtung liefert.
    "stimme_genau": (f"{_GH}/speaker-recongition-models/3dspeaker_speech_eres2net_sv_en_voxceleb_16k.onnx",
                     "3dspeaker_speech_eres2net_sv_en_voxceleb_16k.onnx", 26),
    "stimme_genau2": (f"{_GH}/speaker-recongition-models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx",
                      "3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx", 29),
    "text": (f"{_GH}/asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2",
             "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8", 490),
    # Canary für den Durchgang danach: fest auf Deutsch eingestellt. Parakeet
    # wählt die Sprache selbst und rutschte am (nachgebauten) Tisch bei leisen
    # Leuten ins Englische; Canary hatte dort 18,6 % statt 27,7 % Wortfehler,
    # bei gleichem Tempo. Kein Wort-Zeitstempel - darum live weiter Parakeet.
    # Whisper large-v3 (1,8 GB) war 9x langsamer als Echtzeit: 36 h pro Abend.
    "genau": (f"{_GH}/asr-models/sherpa-onnx-nemo-canary-180m-flash-en-es-de-fr-int8.tar.bz2",
              "sherpa-onnx-nemo-canary-180m-flash-en-es-de-fr-int8", 200),
}
# Ohne diese läuft nichts. „genau" kam mit 1.5.28 dazu - wer schon
# eingerichtet hat, soll live nicht verlieren, bis er nachlädt.
PFLICHT = ("vad", "segmentierung", "stimme", "text")
# Abgelöst, wird beim nächsten Laden weggeräumt (111 MB, seit 28.11.2026 unbenutzt).
ALTE_MODELLE = ("3dspeaker_speech_eres2net_large_sv_zh-cn_3dspeaker_16k.onnx",)


def uhrzeit(s: float) -> str:
    s = max(0, int(s))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def _namen_korrektur(namen):
    from .namen import Namenskorrektur
    return Namenskorrektur(namen or [])


_PAKETE: Optional[bool] = None


def pakete_da() -> bool:
    """Steckt die Spracherkennung im Paket? (Entwickler-.venv ohne: nein.)
    Einmal prüfen und merken - der erste Import dauert eine halbe Sekunde."""
    global _PAKETE
    if _PAKETE is None:
        try:
            import av  # noqa: F401
            import numpy  # noqa: F401
            import sherpa_onnx  # noqa: F401
            _PAKETE = True
        except Exception:
            _PAKETE = False
    return _PAKETE


# --- Modelle ----------------------------------------------------------------------

def modelle_fehlen(ordner: Path) -> list[str]:
    return [n for n, (_, ziel, _) in MODELLE.items() if not (ordner / ziel).exists()]


def canary_da(ordner: Path) -> bool:
    return (ordner / MODELLE["genau"][1]).exists()


def genau_komplett(ordner: Path) -> bool:
    """Alles da, was der Durchgang danach für das beste Ergebnis braucht?"""
    return canary_da(ordner) and all((ordner / MODELLE[n][1]).exists() for n in ("stimme_genau", "stimme_genau2"))


def _laden(url: str, ziel: Path, fortschritt: Callable[[int], None], stopp: threading.Event) -> None:
    tmp = ziel.with_name(ziel.name + ".teil")
    with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
        while True:
            if stopp.is_set():
                raise InterruptedError
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
            fortschritt(len(block))
    tmp.replace(ziel)


def modelle_laden(ordner: Path, fortschritt: Callable[[int, int], None],
                  stopp: Optional[threading.Event] = None) -> None:
    """Fehlende Modelle holen. fortschritt(geladen_bytes, gesamt_bytes) - gesamt
    nur geschätzt (MB-Angaben oben), reicht für einen Balken."""
    stopp = stopp or threading.Event()
    ordner.mkdir(parents=True, exist_ok=True)
    fehlen = modelle_fehlen(ordner)
    gross = canary_gross.fehlt(ordner)
    gesamt = (sum(MODELLE[n][2] for n in fehlen) + (canary_gross.GROESSE_MB if gross else 0)) * 1024 * 1024
    stand = {"b": 0}

    def weiter(n: int) -> None:
        stand["b"] += n
        fortschritt(min(stand["b"], gesamt), gesamt)
    for name in fehlen:
        url, ziel_name, _ = MODELLE[name]
        ziel = ordner / ziel_name
        if url.endswith(".tar.bz2"):
            archiv = ordner / (ziel_name + ".tar.bz2")
            _laden(url, archiv, weiter, stopp)
            # Erst in einen Nebenordner entpacken, dann umbenennen: bricht es
            # mittendrin ab, gilt das Modell nicht als vorhanden.
            tmp = ordner / (ziel_name + ".auspacken")
            with tarfile.open(archiv, "r:bz2") as t:
                t.extractall(tmp, filter="data")
            (tmp / ziel_name).replace(ziel)
            tmp.rmdir()
            archiv.unlink()
        else:
            _laden(url, ziel, weiter, stopp)
    if gross:
        # Der große Canary ist ein Zusatz: Geht der Download schief (kein
        # Netz, Anbieter down), bleibt es beim kleinen - die Pflicht-Modelle
        # sind da, die Mitschrift läuft. Beim nächsten Start neuer Versuch.
        try:
            canary_gross.holen(ordner, _laden, weiter, stopp)
        except InterruptedError:
            raise
        except Exception:  # noqa: BLE001
            pass
    for alt in ALTE_MODELLE:
        try:
            (ordner / alt).unlink(missing_ok=True)
        except OSError:
            pass


# --- Ton ----------------------------------------------------------------------------

class Hochpass:
    """ffmpeg-Hochpass (über PyAV, kein scipy nötig) für Blöcke 16 kHz mono.
    Läuft am Stück weiter: live kommt Block für Block, der Filter merkt sich
    den Zustand dazwischen. In Python Sample für Sample wäre es für 4 h Ton
    viel zu langsam."""

    def __init__(self, hz: int = HOCHPASS_HZ) -> None:
        import av
        from fractions import Fraction
        self._av = av
        self._tb = Fraction(1, SR)
        g = av.filter.Graph()
        knoten = [g.add_abuffer(format="flt", sample_rate=SR, layout="mono", time_base=self._tb),
                  g.add("highpass", f"f={hz}"),
                  g.add("aformat", "sample_fmts=flt:channel_layouts=mono"),
                  g.add("abuffersink")]
        for a, b in zip(knoten, knoten[1:]):
            a.link_to(b)
        g.configure()
        self.g = g
        self.pts = 0

    def _abholen(self) -> list:
        aus = []
        while True:
            try:
                aus.append(self.g.pull().to_ndarray().reshape(-1))
            except (self._av.BlockingIOError, self._av.EOFError):
                return aus

    def durch(self, block):
        import numpy as np
        if not len(block):
            return np.zeros(0, dtype=np.float32)
        f = self._av.AudioFrame.from_ndarray(np.ascontiguousarray(block, dtype=np.float32).reshape(1, -1),
                                             format="flt", layout="mono")
        f.sample_rate, f.pts, f.time_base = SR, self.pts, self._tb
        self.pts += len(block)
        self.g.push(f)
        aus = self._abholen()
        return np.concatenate(aus).astype(np.float32) if aus else np.zeros(0, dtype=np.float32)

    def ende(self):
        import numpy as np
        try:
            self.g.push(None)
        except Exception:
            pass
        aus = self._abholen()
        return np.concatenate(aus).astype(np.float32) if aus else np.zeros(0, dtype=np.float32)


def hochpass(ton):
    """Ganze Aufnahme durch den Hochpass (sekundenweise, wie live)."""
    import numpy as np
    hp = Hochpass()
    teile = [hp.durch(ton[i:i + SR]) for i in range(0, len(ton), SR)] + [hp.ende()]
    return np.concatenate(teile).astype(np.float32) if teile else ton


def ton_laden(pfad, aufbereiten: bool = True):
    """Tondatei -> 16 kHz mono float32 (PyAV bringt ffmpeg mit). Eine Liste
    von Dateien (Teile eines Abends) wird hintereinander gelegt."""
    import av
    import numpy as np
    teile = []
    for p in (pfad if isinstance(pfad, (list, tuple)) else [pfad]):
        with av.open(str(p)) as c:
            res = av.AudioResampler(format="flt", layout="mono", rate=SR)
            for frame in c.decode(audio=0):
                for f in res.resample(frame):
                    teile.append(f.to_ndarray().reshape(-1))
            for f in res.resample(None):
                teile.append(f.to_ndarray().reshape(-1))
    if not teile:
        return np.zeros(0, dtype=np.float32)
    ton = np.concatenate(teile).astype(np.float32)
    return hochpass(ton) if aufbereiten else ton


class Mitlesen:
    """Liest die Tondatei, während der Browser noch Stücke anhängt (wie
    „tail -f"): am Dateiende wird gewartet statt aufgehört, bis die Aufnahme
    vorbei ist. Für PyAV ein ganz normales Datei-Objekt."""

    def __init__(self, pfad: Path, laeuft: Callable[[], bool], stopp: threading.Event) -> None:
        self.f = open(pfad, "rb")
        self.laeuft = laeuft
        self.stopp = stopp

    def read(self, n: int = -1) -> bytes:
        while True:
            b = self.f.read(n if n and n > 0 else 1 << 16)
            if b:
                return b
            if self.stopp.is_set() or not self.laeuft():
                return self.f.read(n if n and n > 0 else 1 << 16)
            time.sleep(0.3)

    def close(self) -> None:
        self.f.close()


def ton_mitlesen(pfad: Path, laeuft: Callable[[], bool], stopp: threading.Event, format: str = "webm"):
    """Blöcke (16 kHz mono float32) aus der wachsenden Aufnahme."""
    import av
    import numpy as np
    quelle = Mitlesen(pfad, laeuft, stopp)
    hp = Hochpass()
    try:
        with av.open(quelle, format=format, mode="r") as c:
            res = av.AudioResampler(format="flt", layout="mono", rate=SR)
            for frame in c.decode(audio=0):
                for f in res.resample(frame):
                    block = hp.durch(f.to_ndarray().reshape(-1).astype(np.float32))
                    if len(block):
                        yield block
                if stopp.is_set():
                    return
        rest = hp.ende()
        if len(rest):
            yield rest
    finally:
        quelle.close()


# --- Sprecher-Abschnitte (danach) --------------------------------------------------

@dataclass
class Abschnitt:
    start: float
    ende: float
    sprecher: int
    text: str = ""


def zusammenlegen(segmente: list[Abschnitt], luecke: float = LUECKE_ZUSAMMEN_S) -> list[Abschnitt]:
    """Aufeinanderfolgende Stücke desselben Sprechers mit kurzer Pause zu einem
    Beitrag verbinden - die Sprechertrennung liefert oft Halbsätze."""
    erg: list[Abschnitt] = []
    for s in sorted(segmente, key=lambda x: x.start):
        if erg and erg[-1].sprecher == s.sprecher and s.start - erg[-1].ende <= luecke:
            erg[-1].ende = max(erg[-1].ende, s.ende)
        else:
            erg.append(Abschnitt(s.start, s.ende, s.sprecher))
    return erg


def zerteilen(a: Abschnitt, max_s: float = MAX_STUECK_S) -> list[tuple[float, float]]:
    """Lange Beiträge (SL erzählt minutenlang) in handliche Stücke."""
    stuecke, t = [], a.start
    while t < a.ende:
        e = min(a.ende, t + max_s)
        # Kein Reststück unter 2 s: aus Fetzen wird gern Unsinn.
        if a.ende - e < 2.0:
            e = a.ende
        stuecke.append((t, e))
        t = e
    return stuecke


def sprecher_nummern(abschnitte: list[Abschnitt]) -> dict[int, int]:
    """S00 = wer am meisten redet (meist der SL), dann absteigend."""
    anteil: dict[int, float] = {}
    for a in abschnitte:
        anteil[a.sprecher] = anteil.get(a.sprecher, 0) + (a.ende - a.start)
    return {sp: i for i, sp in enumerate(sorted(anteil, key=lambda k: -anteil[k]))}


# Spracherkenner „hören" in Stille und Rauschen gern Abspann-Floskeln aus ihren
# Trainingsdaten. Die kommen am Spieltisch nie vor.
_FLOSKELN = ("untertitel", "vielen dank fürs zuschauen", "copyright", "amara.org", "swr ", "zdf")
# Parakeet erkennt die Sprache selbst und rutscht bei Rauschen, Lachen oder
# Stuhlrücken ins Englische („How do you", „I love it") - im Tisch-Test kam
# so ein Drittel der Zeilen. Am Tisch wird Deutsch geredet: Zeilen, die fast
# nur aus englischen Wörtern bestehen, fliegen raus. Wörter, die es auch im
# Deutschen gibt (so, in, was, hat, okay, Joker …), zählen nicht.
_ENGLISCH = set("""
the a an and or but you your i i'm i've it it's is are am be been was were to of that this these what
yeah yes no not oh so do does did don't have has had get got go going gonna gotta love like
just know think thing things find how why who where when can could would should will with my me
we they them their there here he she his her our us out up all one about really right well very
that that's what's there's i'll you're we're they're can't won't didn't isn't it'll let's now bye hey for from by if as at on
""".split()) - {"so", "in", "was", "hat", "man", "die", "will", "um", "also", "am", "an", "war", "here"}
_WORT = re.compile(r"[a-zäöüß']+")
_ENGLISCH_NORM = {"".join(c for c in w if c.isalnum()) for w in _ENGLISCH}


def englisch(t: str) -> bool:
    w = _WORT.findall(t.lower())
    if not w or any(c in t for c in "äöüßÄÖÜ"):
        return False
    return sum(x in _ENGLISCH for x in w) / len(w) >= 0.6


# Erkenner-Müll aus dem ersten echten Test (31.10., 1.5.28): Canary schrieb
# bei Klicken/Rascheln „T S F", bei Rauschen „1000000…" - seitenweise.
_BUCHSTABEN = re.compile(r"(?<!\w)(?:[A-Za-zÄÖÜäöü][.,]?\s+){1,}[A-Za-zÄÖÜäöü](?!\w)[.,]?")
_ZIFFERN = re.compile(r"\d{6,}")
# Auch ganze Wendungen: am echten Abend (27.11.2026) hängte sich der Erkenner
# bei Lärm in Schleifen auf - „so ein langer, so ein langer, …" 40-mal,
# „ich glaub, ich glaub, …" -, das stand seitenweise im Prompt.
_WIEDERHOLT = re.compile(r"\b(\w+(?:[\s,.]+\w+){1,4})(?:[\s,.]+\1\b){2,}|\b(\w+)(?:[\s,.]+\2\b){3,}", re.IGNORECASE)
_WORT_MIT_ZEICHEN = re.compile(r"\S+")


def _englisch_wort(w: str) -> bool:
    return _norm(w) in _ENGLISCH_NORM


def ohne_englisch(t: str) -> str:
    """Am Tisch wird nur Deutsch geredet (Kalle). Zwei oder mehr englische
    Wörter am Stück fliegen raus („Yeah, that's all I just"), ein einzelnes
    nur, wenn es allein steht („Yeah.") - „okay", „cool", „Joker" bleiben."""
    teile = _WORT_MIT_ZEICHEN.findall(t)
    eng = [_englisch_wort(w) for w in teile]
    raus = [False] * len(teile)
    i = 0
    while i < len(teile):
        if eng[i]:
            j = i
            while j < len(teile) and eng[j]:
                j += 1
            if j - i >= 2 or len(teile) == 1:
                raus[i:j] = [True] * (j - i)
            i = j
        else:
            i += 1
    return " ".join(w for w, r in zip(teile, raus) if not r)


def text_sauber(t: str) -> str:
    t = " ".join(t.split())
    if any(f in t.lower() for f in _FLOSKELN) or englisch(t):
        return ""
    t = _BUCHSTABEN.sub(" ", t)
    t = _ZIFFERN.sub(" ", t)
    for _ in range(3):   # nach dem Kürzen kann eine kürzere Schleife übrig sein
        t = _WIEDERHOLT.sub(lambda m: m.group(1) or m.group(2), t)
    vorher = len(t.split())
    t = ohne_englisch(t)
    t = re.sub(r"([,.])\1+", r"\1", " ".join(t.split()))
    # Englisch rausgeschnitten und kaum etwas übrig: war wohl alles Unsinn.
    if len(t.split()) < vorher and len(t.split()) < 3:
        return ""
    # Was übrig bleibt, muss nach Sprache aussehen: mindestens ein Wort mit
    # zwei Buchstaben, nicht nur Satzzeichen.
    if not re.search(r"[^\W\d_]{2,}", t) or englisch(t) or kurz_und_fremd(t):
        return ""
    # „Wechselt man sie??" - Canary und Satzzeichen-Modell setzen beide eins.
    return re.sub(r"([?!.,])\1+", r"\1", t)


# Kleine deutsche Wörter, an denen man eine kurze Zeile als Deutsch erkennt.
# Das große Wörterbuch taugt dafür nicht - es kennt auch „fun", „wrong",
# „clean" (Lehnwörter) und keine Zweibuchstaber wie „ja".
_DEUTSCH_KLEIN = set("""
ja ah äh eh oh na nee nein doch genau gut ich du er sie es wir ihr mir dir uns
der die das den dem des ein eine einen und oder aber nicht noch schon mal auch
ist bin bist sind war hat hab habe haben kann muss soll will wo was wer wie
hier da dann jetzt nur so ok okay mhm hm danke bitte gleich weiter los zu mit
""".split())


def kurz_und_fremd(t: str) -> bool:
    """Kurze Zeile mit Englisch und ohne ein deutsches Wort („It's fun.",
    „The wrong closed") - kam im Headset-Test aus Lachen und Babygeschrei.
    englisch() lässt sie durch, weil nur jedes zweite Wort englisch ist."""
    if any(c in t for c in "äöüßÄÖÜ"):
        return False
    w = [x for x in (_norm(y) for y in t.split()) if x]
    if not w or len(w) > 4:
        return False
    return any(x in _ENGLISCH_NORM for x in w) and not any(x in _DEUTSCH_KLEIN for x in w)


def transkript_text(abschnitte: list[Abschnitt]) -> str:
    nummer = sprecher_nummern(abschnitte)
    zeilen = [f"[{uhrzeit(a.start)}] S{nummer[a.sprecher]:02d}: {a.text}"
              for a in abschnitte if a.text]
    return "\n".join(zeilen) + "\n"


# --- Sprecher live wiedererkennen -----------------------------------------------------

class Stimmen:
    """Online-Zuordnung Stimmabdruck -> Sprechernummer. Je Sprecher ein
    Mittelwert der bisherigen Abdrücke (nach Dauer gewichtet)."""

    def __init__(self, max_personen: int = 0, gleich: float = STIMME_GLEICH) -> None:
        self.max_personen = max_personen
        self.gleich = gleich
        self.summen: list = []
        self.zuletzt = 0

    def zuordnen(self, abdruck, dauer: float) -> int:
        import numpy as np
        v = np.asarray(abdruck, dtype=np.float32)
        n = float(np.linalg.norm(v))
        if n == 0:
            return self.zuletzt
        v = v / n
        if self.summen:
            mitten = [s / (np.linalg.norm(s) or 1) for s in self.summen]
            aehnlich = [float(m @ v) for m in mitten]
            best = int(np.argmax(aehnlich))
            voll = self.max_personen and len(self.summen) >= self.max_personen
            if aehnlich[best] >= self.gleich or voll or dauer < MIN_NEUE_STIMME_S:
                # Kurze Fetzen bewegen den Mittelwert nicht (unsicherer Abdruck).
                if dauer >= MIN_NEUE_STIMME_S:
                    self.summen[best] = self.summen[best] + v * min(dauer, 10.0)
                self.zuletzt = best
                return best
        elif dauer < MIN_NEUE_STIMME_S:
            return 0
        self.summen.append(v * min(dauer, 10.0))
        self.zuletzt = len(self.summen) - 1
        return self.zuletzt


def sprecher_um(t: float, teile: list[tuple[float, float, int]]) -> int:
    """Wer redet zur Zeit t? Liegt t in keinem Teil (Atempause), der nächste."""
    for s, e, sp in teile:
        if s <= t <= e:
            return sp
    return min(teile, key=lambda x: min(abs(t - x[0]), abs(t - x[1])))[2]


def woerter_verteilen(tokens: list[str], zeiten: list[float],
                      teile: list[tuple[float, float, int]]) -> list[tuple[float, int, str]]:
    """Erkannte Silben (mit Startzeit) -> Zeilen je Sprecher. Ein Wort beginnt
    mit Leerzeichen und geht als Ganzes an den, der bei seinem Anfang redet -
    sonst zerschnitte ein Sprecherwechsel mitten ins Wort."""
    zeilen: list[list] = []          # [start, sprecher, text]
    for tok, t in zip(tokens, zeiten):
        if zeilen and not tok.startswith(" "):
            zeilen[-1][2] += tok      # Wortrest oder Satzzeichen
            continue
        sp = sprecher_um(t, teile)
        if zeilen and zeilen[-1][1] == sp:
            zeilen[-1][2] += tok
        else:
            zeilen.append([t, sp, tok])
    return [(s, sp, " ".join(text.split())) for s, sp, text in zeilen if text.strip()]


def rueckstau_kuerzen(warteschlange: list, max_s: float = RUECKSTAU_MAX_S) -> int:
    """Älteste wartende Stücke verwerfen, bis höchstens max_s Sprache wartet.
    Einträge: (start_s, ton). Gibt die Zahl verworfener Stücke zurück."""
    weg = 0
    while len(warteschlange) > 1 and sum(len(t) for _, t in warteschlange) / SR > max_s:
        warteschlange.pop(0)
        weg += 1
    return weg


# --- Modelle laden ---------------------------------------------------------------------

def _threads() -> int:
    # Einen Kern frei lassen: der Server muss nebenbei die Handys bedienen.
    return max(1, (os.cpu_count() or 4) - 1)


def _erkenner(ordner: Path, threads: int):
    import sherpa_onnx as so
    d = ordner / MODELLE["text"][1]
    return so.OfflineRecognizer.from_transducer(
        encoder=str(d / "encoder.int8.onnx"), decoder=str(d / "decoder.int8.onnx"),
        joiner=str(d / "joiner.int8.onnx"), tokens=str(d / "tokens.txt"),
        model_type="nemo_transducer", num_threads=threads)


def _canary(ordner: Path, threads: int):
    import sherpa_onnx as so
    d = ordner / MODELLE["genau"][1]
    return so.OfflineRecognizer.from_nemo_canary(
        encoder=str(d / "encoder.int8.onnx"), decoder=str(d / "decoder.int8.onnx"),
        tokens=str(d / "tokens.txt"), src_lang="de", tgt_lang="de", num_threads=threads)


_LEER_VOR_ZEICHEN = re.compile(r"\s+([.,;:!?])")


def satzzeichen(t: str) -> str:
    """Canary schreibt „Felsen , der" - Leerzeichen vor Satzzeichen weg."""
    return _LEER_VOR_ZEICHEN.sub(r"\1", t)


def _sprechertrennung(ordner: Path, threads: int, personen: int = 0):
    import sherpa_onnx as so
    cfg = so.OfflineSpeakerDiarizationConfig(
        segmentation=so.OfflineSpeakerSegmentationModelConfig(
            pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(ordner / MODELLE["segmentierung"][1] / "model.int8.onnx")),
            num_threads=threads),
        embedding=so.SpeakerEmbeddingExtractorConfig(
            model=str(ordner / MODELLE["stimme"][1]), num_threads=threads),
        # Personenzahl bekannt -> genau so viele Stimmen. Sonst Schwelle: höher
        # = weniger Sprecher; 0,7 traf im Test die richtige Zahl.
        clustering=so.FastClusteringConfig(num_clusters=personen if personen > 0 else -1, threshold=0.7),
        min_duration_on=0.3, min_duration_off=0.5)
    return so.OfflineSpeakerDiarization(cfg)


def _erkennen(asr, ton) -> tuple[str, list[str], list[float]]:
    import numpy as np
    vorne = np.zeros(int(STILLE_VORNE_S * SR), dtype=np.float32)
    hinten = np.zeros(int(STILLE_HINTEN_S * SR), dtype=np.float32)
    st = asr.create_stream()
    st.accept_waveform(SR, np.concatenate([vorne, ton, hinten]))
    asr.decode_stream(st)
    r = st.result
    return r.text.strip(), list(r.tokens), [x - STILLE_VORNE_S for x in r.timestamps]


# --- Danach: ganze Aufnahme ---------------------------------------------------------

def _vad(modelle: Path, max_s: float):
    import sherpa_onnx as so
    return so.VoiceActivityDetector(so.VadModelConfig(
        silero_vad=so.SileroVadModelConfig(model=str(modelle / MODELLE["vad"][1]), threshold=0.5,
                                           min_silence_duration=0.5, min_speech_duration=0.25,
                                           max_speech_duration=max_s),
        sample_rate=SR), buffer_size_in_seconds=120)


def sprache_finden(ton, modelle: Path, max_s: float = 20.0,
                   stopp: Optional[threading.Event] = None) -> list[tuple[float, float]]:
    """Wo wird gesprochen? [(start_s, ende_s)], jedes Stück ≤ max_s."""
    vad = _vad(modelle, max_s)
    stuecke: list[tuple[float, float]] = []

    def abholen() -> None:
        while not vad.empty():
            s = vad.front.start / SR
            stuecke.append((s, s + len(vad.front.samples) / SR))
            vad.pop()
    # Genau 512 Samples je Aufruf: mit größeren Brocken verschluckte die VAD
    # im Test die ersten 2 s und hielt die Höchstlänge nicht ein (35-s-Stücke).
    for n, i in enumerate(range(0, len(ton) // 512 * 512, 512)):
        vad.accept_waveform(ton[i:i + 512])
        abholen()
        if n % 2000 == 0 and stopp is not None and stopp.is_set():
            raise InterruptedError
    vad.flush()
    abholen()
    return stuecke


# --- Sprecher sortieren (seit 15.11.2026) ---------------------------------------------
#
# Kalle: „Hauptsache Sprecher werden gut erkannt", Modelle dürften 5 GB groß
# sein. Gemessen an 7 nachgebauten Runden (15 min, SL + 5 bzw. + 7, Hall,
# 20 % Reinreden, SL mit verstellter NSC-Stimme; Zahl = Redezeit beim
# richtigen Sprecher): Größere Modelle allein halfen NICHT (TitaNet groß,
# WeSpeaker, Reverb-Segmentierung: gleich oder schlechter). Der Engpass war
# das Sortieren: die Sprechertrennung von sherpa-onnx fasst erst ganze
# Segmente zusammen und fand in einer Runde mit fünf Männern nur 2 von 6
# Leuten - das Nachschärfen kann zusammengelegte Stimmen nicht mehr trennen.
# Jetzt werden die kurzen Fenster selbst sortiert (Spektral-Clustering: jedes
# Fenster kennt nur seine ähnlichsten Nachbarn, die Zahl der Gruppen ergibt
# sich aus der größten Lücke in den Eigenwerten):
#   bisher 65–90 % (Mittel 78) -> mit ERes2Net 84–93 % (Mittel 89).
# Hört das Mikro zusätzlich mit vier Kapseln mit (server/richtung.py), zählt
# der Sitzplatz mit: 98–99 % in allen 7 Runden, auch die NSC-Stimme bleibt
# beim SL. Dann reicht das kleine, schnelle TitaNet.
SORT_MAX_N = 800            # mehr Fenster -> Stichprobe (Eigenwerte kosten n³)
SORT_NACHBARN = (0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2)   # Anteil Nachbarn, bester gewinnt
SORT_MAX_GRUPPEN = 10
SORT_EINER = 0.25           # Fenster im Mittel so ähnlich -> darf eine Person sein
RICHT_SIGMA = 0.5           # so nah (in Streuungen) gilt als „gleiche Ecke"
RICHT_ANTEIL = 0.6          # Gewicht der Richtung beim Sortieren (Rest: Stimme)
RICHT_NACH = 0.5            # … und beim Nachschärfen, auf die Stimm-Ähnlichkeit drauf
# Zwei Gruppen vom selben Platz sind EINE Person (der SL mit verstellter
# NSC-Stimme - Kalle: „soll keine neue Person sein"). In den Test-Runden lagen
# SL und seine NSC-Stimme höchstens 0,24 auseinander, zwei verschiedene Leute
# mindestens 0,94 (acht am Tisch).
RICHT_GLEICHER_PLATZ = 0.45


def _kmeans(x, k: int, starts: int = 8, runden: int = 50):
    """Kleines k-Means (numpy, fester Zufall: gleiche Aufnahme -> gleiches
    Ergebnis). scikit-learn dafür mitzuliefern wären 100 MB im Paket."""
    import numpy as np
    rng = np.random.default_rng(0)
    best = None
    for _ in range(starts):
        c = [x[rng.integers(len(x))]]
        for _ in range(1, k):
            d = np.min([((x - z) ** 2).sum(1) for z in c], axis=0)
            c.append(x[rng.choice(len(x), p=d / d.sum())] if d.sum() > 0 else x[rng.integers(len(x))])
        c = np.array(c)
        for _ in range(runden):
            lab = ((x[:, None, :] - c[None]) ** 2).sum(2).argmin(1)
            n = np.array([x[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
            if np.allclose(n, c):
                break
            c = n
        kosten = float(((x - c[lab]) ** 2).sum())
        if best is None or kosten < best[0]:
            best = (kosten, lab)
    return best[1]


def _richt_naehe(f, mitten):
    """Wie nah liegt jedes Fenster (Richtungs-Merkmale f) an jeder Mitte? 1 =
    gleiche Ecke, gegen 0 = woanders."""
    import numpy as np
    d2 = ((f[:, None, :] - mitten[None]) ** 2).mean(2)
    return np.exp(-d2 / (2 * RICHT_SIGMA ** 2))


def sortieren(vektoren, richtung=None, max_gruppen: int = SORT_MAX_GRUPPEN):
    """Fenster -> Sprecher-Nummer je Fenster. vektoren: Stimmabdrücke (Länge 1).
    richtung: (merkmale, da) aus richtung.fuer_ton oder None."""
    import numpy as np
    v = np.asarray(vektoren, dtype=np.float64)
    n = len(v)
    if n < 8:
        return [0] * n
    f = None
    if richtung is not None:
        f = np.asarray(richtung[0], dtype=np.float64)
    idx = np.arange(n) if n <= SORT_MAX_N else np.linspace(0, n - 1, SORT_MAX_N).astype(int)
    vi = v[idx]
    a = np.clip(vi @ vi.T, 0, None)
    if f is not None:
        a = (1 - RICHT_ANTEIL) * a + RICHT_ANTEIL * _richt_naehe(f[idx], f[idx])
    np.fill_diagonal(a, 0)
    einer = float(np.clip(vi @ vi.T, 0, None).mean()) >= SORT_EINER
    kmax = min(max_gruppen, len(idx) - 2)
    best = None
    for p in SORT_NACHBARN:
        k = max(2, int(round(p * len(idx))))
        # Je Fenster nur die k ähnlichsten behalten: so reißen die Brücken
        # zwischen ähnlichen Stimmen ab, die ein Schwellwert stehen ließe.
        b = np.where(a >= np.partition(a, -k, axis=1)[:, -k][:, None], a, 0.0)
        b = (b + b.T) / 2
        # Normierte Laplace-Matrix (Ng/Jordan/Weiss): mit der einfachen fand
        # das Sortieren am echten Abend 27.11.2026 mit JEDEM Stimm-Modell nur
        # einen Sprecher - am Tisch (Reinreden, Lachen, Musik) gibt es keine
        # sauberen Gruppen, die größte Lücke lag immer zwischen der ersten und
        # zweiten Eigenzahl. Normiert zählt jedes Fenster gleich, egal wie
        # viele Nachbarn es hat.
        d = 1 / np.sqrt(b.sum(1) + 1e-9)
        w, u = np.linalg.eigh(np.eye(len(b)) - d[:, None] * b * d[None])
        luecken = np.diff(w[:kmax + 1])
        g = int(np.argmax(luecken)) + 1
        # „Alle eine Person" nur, wenn die Fenster sich auch wirklich ähneln -
        # sonst die nächstbeste Lücke. Am echten Abend: eine Person allein
        # im Mittel 0,31–0,48, alle zusammen 0,11–0,18.
        if g == 1 and not einer:
            g = int(np.argmax(luecken[1:])) + 2
        # Auto-Abstimmung nach Park u. a. 2020: kleiner Nachbar-Anteil bei
        # großer Lücke gewinnt - ein fester Anteil kippte je nach Runde.
        guete = p / (luecken.max() / (w[kmax] + 1e-9) + 1e-9)
        if best is None or guete < best[0]:
            best = (guete, g, u[:, :g])
    _, g, u = best
    u = u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-9)
    lab = np.zeros(len(idx), dtype=int) if g == 1 else _kmeans(u, g)
    if len(idx) == n and f is None:
        return [int(x) for x in lab]
    # Alle Fenster (auch die außerhalb der Stichprobe) zur ähnlichsten Gruppe.
    gruppen = [j for j in range(g) if (lab == j).any()]
    z = np.stack([vi[lab == j].mean(0) for j in gruppen])
    z /= np.linalg.norm(z, axis=1, keepdims=True) + 1e-9
    nah = v @ z.T
    if f is None:
        return [gruppen[int(i)] for i in nah.argmax(1)]
    nah = nah + _richt_naehe(f, np.stack([np.median(f[idx][lab == j], axis=0) for j in gruppen]))
    alle = np.array([gruppen[int(i)] for i in nah.argmax(1)])
    # Gleicher Platz -> gleiche Person: die kleinere Gruppe geht in der größeren auf.
    while True:
        da = sorted(set(alle.tolist()), key=lambda j: -int((alle == j).sum()))
        ecke = {j: np.median(f[alle == j], axis=0) for j in da}
        paar = next(((x, y) for i, x in enumerate(da) for y in da[i + 1:]
                     if float(np.sqrt(((ecke[x] - ecke[y]) ** 2).mean())) < RICHT_GLEICHER_PLATZ), None)
        if paar is None:
            return [int(x) for x in alle]
        alle[alle == paar[1]] = paar[0]


def _fenster_teile(fenster: list[tuple[float, float]], lab) -> list[tuple[float, float, int]]:
    """Fenster + Sprecher je Fenster -> teile (start, ende, sprecher). Fenster
    überlappen: die Grenze liegt mittig zwischen zwei Fenstermitten."""
    mitte = [(a + b) / 2 for a, b in fenster]
    erg: list[tuple[float, float, int]] = []
    for i, ((a, b), sp) in enumerate(zip(fenster, lab)):
        if i and fenster[i - 1][1] > a:
            a = (mitte[i - 1] + mitte[i]) / 2
        if i + 1 < len(fenster) and fenster[i + 1][0] < b:
            b = (mitte[i] + mitte[i + 1]) / 2
        if erg and erg[-1][2] == sp and a - erg[-1][1] < 0.05:
            erg[-1] = (erg[-1][0], b, sp)
        else:
            erg.append((a, b, int(sp)))
    return erg


# --- Sprecher nachschärfen ----------------------------------------------------------
#
# Erster Testabend 04.11.2026 (Kalle als Korgo + Spielleiter, schnelle
# Wechsel): die Sprechertrennung (pyannote + Clustering) legte Blöcke von
# 50 s einem Sprecher zu - kurze SL-Einwürfe („Du hast gewürfelt", „Nächste
# Runde") standen bei Korgo, und ein Rest-Sprecher S02 war in Wahrheit der SL.
# Je VAD-Stück einzeln abgehört trennte TitaNet die beiden Stimmen sauber
# (SL tief ~105 Hz, Korgo ~140 Hz). Darum hört danach ein zweiter Durchgang
# in kurzen Fenstern nach und gibt jedes Fenster der Stimme, der es am
# ähnlichsten ist (Start: was die Sprechertrennung sagt). Gemessen: Testabend
# 28/36 -> 36/36 Stücke richtig, nachgebauter Tisch mit 6 Stimmen und
# schnellen Wechseln 65–74 % -> 92–96 % der Redezeit beim richtigen Sprecher.
NACH_FENSTER_S, NACH_SCHRITT_S = 1.5, 0.5   # kürzer = unsichere Abdrücke
NACH_MIN_S = 3.0          # so viel Rede braucht eine Stimme, um sicher zu gelten
NACH_KLEIN_GLEICH = 0.4   # kleinere Stimme, die einer großen so ähnelt -> dieselbe


def nach_fenster(stuecke: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Fenster über die gefundene Sprache: je 1,5 s, alle 0,5 s; kurze Stücke
    als Ganzes, Fetzen unter 0,6 s gar nicht (Abdruck taugt nichts)."""
    erg = []
    for s, e in stuecke:
        if e - s < 0.6:
            continue
        if e - s <= NACH_FENSTER_S:
            erg.append((s, e))
            continue
        a = s
        while a + NACH_FENSTER_S <= e + 1e-6:
            erg.append((a, a + NACH_FENSTER_S))
            a += NACH_SCHRITT_S
        if erg[-1][1] < e - 0.1:            # Rest am Ende nicht verlieren
            erg.append((max(s, e - NACH_FENSTER_S), e))
    return erg


def nachschaerfen(fenster: list[tuple[float, float]], vektoren, teile: list[tuple[float, float, int]],
                  runden: int = 5, richtung=None) -> list[tuple[float, float, int]]:
    """fenster + je ein Stimmabdruck (Länge 1) -> neue teile (start, ende, sprecher).
    Wie k-Means, gestartet mit der Sprechertrennung: Mittel je Sprecher,
    jedes Fenster zum ähnlichsten, wiederholen. Sprecher unter NACH_MIN_S
    bleiben nur, wenn sie keiner großen Stimme ähneln (leise Spielerin mit
    drei Sätzen) - sonst gehen sie in ihr auf (S02 am Testabend)."""
    import numpy as np
    if not fenster or not teile:
        return teile
    v = np.asarray(vektoren, dtype=np.float32)
    # Richtung (vier Kapseln, server/richtung.py): der Sitzplatz zählt mit.
    f = np.asarray(richtung[0], dtype=np.float32) if richtung is not None else None

    def alt(a: float, b: float) -> Optional[int]:
        anteil: dict[int, float] = {}
        for x0, x1, sp in teile:
            q = min(b, x1) - max(a, x0)
            if q > 0:
                anteil[sp] = anteil.get(sp, 0.0) + q
        return max(anteil, key=anteil.get) if anteil else None
    lab = [alt(a, b) for a, b in fenster]
    if all(x is None for x in lab):
        return teile
    for _ in range(runden):
        zentren: dict[int, tuple] = {}
        for sp in {x for x in lab if x is not None}:
            m = v[[i for i, x in enumerate(lab) if x == sp]]
            z = m.mean(0)
            zentren[sp] = (z / (np.linalg.norm(z) or 1.0), len(m) * NACH_SCHRITT_S)
        gross = {sp: z for sp, (z, d) in zentren.items() if d >= NACH_MIN_S}
        for sp, (z, d) in zentren.items():
            if sp not in gross and d >= 2.0 and (
                    not gross or max(float(z @ g) for g in gross.values()) < NACH_KLEIN_GLEICH):
                gross[sp] = z
        if not gross:
            return teile
        namen = list(gross)
        m = np.stack([gross[k] for k in namen])
        nah = v @ m.T
        if f is not None:
            ecken = np.stack([np.median(f[[i for i, x in enumerate(lab) if x == k]], axis=0) for k in namen])
            nah = nah + RICHT_NACH * _richt_naehe(f, ecken)
        neu = [namen[int(i)] for i in np.argmax(nah, axis=1)]
        if neu == lab:
            break
        lab = neu
    # Einzelne Ausreißer zwischen zwei gleichen Nachbarn glätten (Husten,
    # Lachen dazwischen) - nur wenn die Fenster lückenlos aneinander liegen.
    for i in range(1, len(lab) - 1):
        if lab[i - 1] == lab[i + 1] != lab[i] and fenster[i + 1][0] - fenster[i - 1][1] < 0.1:
            lab[i] = lab[i - 1]
    return _fenster_teile(fenster, lab)


def fenster_abdruecke(ton, fenster: list[tuple[float, float]], modell: Path, threads: int = 1,
                      stopp: Optional[threading.Event] = None,
                      melden: Callable[[float], None] = lambda a: None) -> list:
    """Je Fenster ein Stimmabdruck (Länge 1)."""
    import numpy as np
    import sherpa_onnx as so
    ex = so.SpeakerEmbeddingExtractor(
        so.SpeakerEmbeddingExtractorConfig(model=str(modell), num_threads=threads))
    vektoren = []
    for i, (a, b) in enumerate(fenster):
        if i % 200 == 0:
            if stopp is not None and stopp.is_set():
                raise InterruptedError
            melden(i / len(fenster))
        st = ex.create_stream()
        st.accept_waveform(SR, ton[int(a * SR):int(b * SR)])
        st.input_finished()
        x = np.array(ex.compute(st), dtype=np.float32)
        vektoren.append(x / (np.linalg.norm(x) or 1.0))
    return vektoren


def paar_abdruecke(ton, fenster: list[tuple[float, float]], modelle_paar: list[Path], threads: int = 1,
                   stopp: Optional[threading.Event] = None,
                   melden: Callable[[float], None] = lambda a: None) -> list:
    """Zwei Stimm-Modelle je Fenster, Abdrücke aneinandergehängt (wieder Länge
    1): jedes Modell hört andere Unterschiede, zusammen trennten sie am echten
    Abend alle sechs - jedes allein nicht in beiden Teilen."""
    import numpy as np
    teile = []
    for k, m in enumerate(modelle_paar):
        teile.append(np.asarray(fenster_abdruecke(ton, fenster, m, threads, stopp,
                                                  lambda a, k=k: melden((k + a) / len(modelle_paar)))))
    v = np.concatenate(teile, axis=1) / np.sqrt(len(teile))
    return list(v)


def stimmen_nachhoeren(ton, stuecke: list[tuple[float, float]], teile: list[tuple[float, float, int]],
                       modelle: Path, threads: int = 1, stopp: Optional[threading.Event] = None,
                       melden: Callable[[float], None] = lambda a: None) -> list[tuple[float, float, int]]:
    """Abdrücke je Fenster rechnen und nachschärfen. Geht etwas schief, bleibt
    es bei der Sprechertrennung - lieber gröber als kein Transkript."""
    fenster = nach_fenster(stuecke)
    if not fenster:
        return teile
    vektoren = fenster_abdruecke(ton, fenster, modelle / MODELLE["stimme"][1], threads, stopp, melden)
    return nachschaerfen(fenster, vektoren, teile)


def sprecher_sortieren(ton, stuecke: list[tuple[float, float]], modelle: Path, threads: int = 1,
                       stopp: Optional[threading.Event] = None,
                       melden: Callable[[float], None] = lambda a: None,
                       richtung: Optional[Callable] = None) -> Optional[list[tuple[float, float, int]]]:
    """Der neue Weg (siehe „Sprecher sortieren"): Fenster abhören, sortieren,
    nachschärfen. richtung(fenster) liefert die Sitzplatz-Merkmale oder None.
    Rückgabe None: geht hier nicht (Modell fehlt, kaum Sprache) - dann der
    alte Weg über die Sprechertrennung."""
    fenster = nach_fenster(stuecke)
    if len(fenster) < 8:
        return None
    r = None
    if richtung is not None:
        try:
            r = richtung(fenster)
        except Exception:   # noqa: BLE001 - dann eben nur nach Stimme
            r = None
    # Mit Richtung reicht das kleine TitaNet (und war im Test sogar stabiler);
    # ohne sie das Paar ERes2Net + CAM++ (siehe MODELLE).
    if r is not None:
        modell = modelle / MODELLE["stimme"][1]
        if not modell.exists():
            return None
        vektoren = fenster_abdruecke(ton, fenster, modell, threads, stopp, melden)
    else:
        paar = [modelle / MODELLE[n][1] for n in ("stimme_genau", "stimme_genau2")]
        if not all(m.exists() for m in paar):
            return None
        vektoren = paar_abdruecke(ton, fenster, paar, threads, stopp, melden)
    lab = sortieren(vektoren, r)
    return nachschaerfen(fenster, vektoren, _fenster_teile(fenster, lab), richtung=r)


# --- Feste Plätze (Vorstellungsrunde, Kalle 23.11.2026) -------------------------------
#
# Kalle: „Die Sprach-Erkennung mag ich nicht, das sollten feste Plätze sein."
# Gewählt (Variante D): einmal vorstellen („🎙 Vorstellungsrunde"), danach gilt
# die Runde als fest. Statt frei zu sortieren (wie viele Leute? wer ist wer?)
# geht jedes Fenster an die ähnlichste der angemeldeten Stimmen - es gibt
# keine erfundenen Sprecher mehr, und die Namen stehen von Anfang an fest.
# Die gespeicherte Stimme ist von einem anderen Abend (anderer Platz, anderes
# Mikro, Erkältung): darum wird jede Stimme ein paar Runden an heute angepasst
# - die Zahl der Plätze bleibt dabei gleich.
FEST_RUNDEN = 4
FEST_HEUTE = 0.5         # Gewicht des heutigen Mittels gegen die gespeicherte Stimme
FEST_MIN_FENSTER = 6     # so viele Fenster braucht ein Platz, um sich anzupassen


def fest_zuordnen(vektoren, profile: list, richtung=None, runden: int = FEST_RUNDEN,
                  anker: Optional[list] = None) -> list[int]:
    """Fenster-Abdrücke (Länge 1) -> Platz-Nummer (Index in profile) je Fenster.
    profile: je Platz ein Stimmabdruck. richtung wie bei sortieren. anker: je
    Platz die Richtungs-Merkmale aus seinem Hallo (oder None)."""
    import numpy as np
    v = np.asarray(vektoren, dtype=np.float64)
    p = np.asarray(profile, dtype=np.float64)
    p = p / (np.linalg.norm(p, axis=1, keepdims=True) + 1e-9)
    f = np.asarray(richtung[0], dtype=np.float64) if richtung is not None else None
    # Hallo-Runde (Kalle 04.12.2026): wo jemand Hallo gesagt hat, sitzt er.
    # Diese Ecke zählt von Anfang an mit - vorher fand der Platz seine Ecke
    # erst über die Stimme, und zwei ähnliche Stimmen zogen sich gegenseitig
    # in die falsche.
    mit_anker = [j for j in range(len(p)) if f is not None and anker and j < len(anker) and anker[j] is not None]
    lab = v @ p.T
    if mit_anker:
        lab[:, mit_anker] += RICHT_NACH * _richt_naehe(f, np.stack([np.asarray(anker[j], dtype=np.float64)
                                                                   for j in mit_anker]))
    lab = np.argmax(lab, axis=1)
    for _ in range(runden):
        neu_mitten = p.copy()
        for j in range(len(p)):
            m = v[lab == j]
            if len(m) >= FEST_MIN_FENSTER:
                z = m.mean(0)
                z /= np.linalg.norm(z) + 1e-9
                x = (1 - FEST_HEUTE) * p[j] + FEST_HEUTE * z
                neu_mitten[j] = x / (np.linalg.norm(x) + 1e-9)
        nah = v @ neu_mitten.T
        if f is not None:
            # Sitzplatz zählt mit - nur für Plätze, die heute schon genug haben.
            da = [j for j in range(len(p)) if (lab == j).sum() >= FEST_MIN_FENSTER or j in mit_anker]

            def ecke(j):
                heute = np.median(f[lab == j], axis=0) if (lab == j).sum() >= FEST_MIN_FENSTER else None
                if j not in mit_anker:
                    return heute
                a = np.asarray(anker[j], dtype=np.float64)
                return a if heute is None else (a + heute) / 2
            if da:
                ecken = np.stack([ecke(j) for j in da])
                nah[:, da] = nah[:, da] + RICHT_NACH * _richt_naehe(f, ecken)
        neu = np.argmax(nah, axis=1)
        if (neu == lab).all():
            break
        lab = neu
    return [int(x) for x in lab]


def anmeldung_abdruck(fenster: list[tuple[float, float]], vektoren, ab: float, bis: float):
    """Die Vorstellung von heute (SL tippt den Namen, die Person redet):
    Mittel der Fenster in [ab, bis], ohne die unähnlichere Hälfte - redet
    jemand dazwischen („Lauter!"), zieht das den Abdruck nicht weg."""
    import numpy as np
    v = np.asarray(vektoren, dtype=np.float64)
    drin = [i for i, (a, b) in enumerate(fenster) if a >= ab - 0.5 and b <= bis + 0.5]
    if len(drin) < 3:
        return None
    m = v[drin]
    z = m.mean(0)
    z /= np.linalg.norm(z) + 1e-9
    aehnlich = m @ z
    m = m[aehnlich >= np.median(aehnlich)]
    z = m.mean(0)
    return z / (np.linalg.norm(z) + 1e-9)


def plaetze_sortieren(ton, stuecke: list[tuple[float, float]], modelle: Path, plaetze: dict,
                      anmeldungen: list, threads: int = 1, stopp: Optional[threading.Event] = None,
                      melden: Callable[[float], None] = lambda a: None,
                      richtung: Optional[Callable] = None) -> Optional[tuple[list, list[str]]]:
    """Feste Plätze statt freiem Sortieren. plaetze: {Name: gespeicherter
    Abdruck oder None}; anmeldungen: [(ab_s, bis_s, Name)] von heute. Jeder
    Platz braucht eins von beiden. Rückgabe (teile, namen) - Sprecher-Nummer
    in teile = Index in namen - oder None (dann frei wie bisher)."""
    if not plaetze:
        return None
    fenster = nach_fenster(stuecke)
    if len(fenster) < 8:
        return None
    # Hat sich heute jeder vorgestellt, braucht es keine gespeicherte Stimme -
    # dann ERes2Net (echter Abend 27.11.2026: 88 % gegen 67 % mit TitaNet).
    # Sonst das Modell der gespeicherten Stimmen (stimm_abdruecke, TitaNet).
    heute_alle = all(any(n == wer for _, _, n in anmeldungen) for wer in plaetze)
    genau = modelle / MODELLE["stimme_genau"][1]
    # Mit Sitzplatz-Erkennung bleibt es beim TitaNet (so in der Tisch-Simulation 98 %).
    modell = genau if heute_alle and richtung is None and genau.exists() else modelle / MODELLE["stimme"][1]
    if not modell.exists():
        return None
    r = None
    if richtung is not None:
        try:
            r = richtung(fenster)
        except Exception:   # noqa: BLE001 - dann eben nur nach Stimme
            r = None
    vektoren = fenster_abdruecke(ton, fenster, modell, threads, stopp, melden)
    if modell == genau:
        # Was in allen Fenstern steckt (Raum, Mikro, Musik), abziehen: am
        # echten Abend 27.11.2026 hob das Flix von 41 auf 74 % (gesamt 81 ->
        # 88 %). Nur hier - gespeicherte Stimmen kennen das heutige Mittel nicht.
        import numpy as np
        v = np.asarray(vektoren, dtype=np.float64)
        v = v - v.mean(0)
        vektoren = list(v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9))
    dim = len(vektoren[0])
    namen, profile = [], []
    for wer, alt in plaetze.items():
        heute = [anmeldung_abdruck(fenster, vektoren, ab, bis) for ab, bis, n in anmeldungen if n == wer]
        heute = [h for h in heute if h is not None]
        # Gleich lang heißt nicht gleiches Modell (ERes2Net und TitaNet: 192).
        alt = alt if alt is not None and len(alt) == dim and modell != genau else None
        if heute:
            import numpy as np
            h = np.mean(heute, axis=0)
            # Heute gehört (gleiches Mikro, gleicher Raum) zählt doppelt.
            x = h * 2 + (np.asarray(alt) if alt is not None else 0)
            profile.append(x / (np.linalg.norm(x) + 1e-9))
        elif alt is not None:
            profile.append(alt)
        else:
            return None       # jemand ohne Stimme -> nicht fest, sonst landet er bei anderen
        namen.append(wer)
    anker = None
    if r is not None:
        import numpy as np
        f, da = np.asarray(r[0]), np.asarray(r[1])
        anker = []
        for wer in namen:
            drin = [i for i, (a, b) in enumerate(fenster) if da[i] and any(
                n == wer and a >= ab - 0.5 and b <= bis + 0.5 for ab, bis, n in anmeldungen)]
            anker.append(np.median(f[drin], axis=0) if len(drin) >= 2 else None)
    lab = fest_zuordnen(vektoren, profile, r, anker=anker)
    # Einzelne Ausreißer zwischen zwei gleichen Nachbarn glätten (wie nachschaerfen).
    for i in range(1, len(lab) - 1):
        if lab[i - 1] == lab[i + 1] != lab[i] and fenster[i + 1][0] - fenster[i - 1][1] < 0.1:
            lab[i] = lab[i - 1]
    return _fenster_teile(fenster, lab), namen


def stueck_zuordnen(s: float, e: float, tokens: list[str], zeiten: list[float],
                    teile: list[tuple[float, float, int]]) -> list[Abschnitt]:
    """Erkannter Text eines VAD-Stücks [s, e] -> Abschnitte je Sprecher. teile:
    die Sprechertrennung über die ganze Aufnahme. Hat sie im Stück niemanden
    gefunden (leise Leute am Tischende), bekommt es der zeitlich nächste -
    lieber falscher Sprecher als verschluckter Text."""
    lokal = [(max(a, s) - s, min(b, e) - s, sp) for a, b, sp in teile if b > s and a < e]
    if not lokal:
        sp = sprecher_um((s + e) / 2, teile) if teile else 0
        lokal = [(0.0, e - s, sp)]
    gruppen = woerter_verteilen(tokens, zeiten, lokal)
    erg = []
    for i, (t, sp, text) in enumerate(gruppen):
        ende = s + gruppen[i + 1][0] if i + 1 < len(gruppen) else e
        erg.append(Abschnitt(s + max(0.0, t), max(s + max(0.0, t), ende), sp, text))
    return erg


def woerter_mit_zeit(tokens: list[str], zeiten: list[float]) -> list[tuple[float, str]]:
    """Parakeet-Silben -> [(startzeit, wort)]."""
    erg: list[list] = []
    for tok, t in zip(tokens, zeiten):
        if erg and not tok.startswith(" "):
            erg[-1][1] += tok
        else:
            erg.append([t, tok.strip()])
    return [(t, w) for t, w in erg if w]


def _norm(w: str) -> str:
    return "".join(c for c in w.lower() if c.isalnum())


MAX_NUR_CANARY = 2


def _sprachlich(t: str) -> bool:
    """Sieht nach echter (deutscher) Sprache aus: nach dem Aufräumen bleiben
    mindestens zwei richtige Wörter übrig."""
    rest = text_sauber(t)
    return len(re.findall(r"[^\W\d_]{2,}", rest)) >= 2


def verschmelzen(canary: str, para: list[tuple[float, str]], dauer: float,
                 korrektur=None) -> list[tuple[float, str]]:
    """Canary-Text (besser, aber ohne Zeiten, verschluckt gern das erste Wort
    nach einem Sprecherwechsel) mit Parakeet-Wörtern (mit Zeiten) zusammen:
    Wörter per Levenshtein aneinander ausrichten. Gleich/ersetzt -> Canarys
    Wort mit Parakeets Zeit; nur bei Parakeet -> Parakeets Wort rein (das
    verschluckte); nur bei Canary -> rein, Zeit vom Nachbarn. Mit korrektur
    (server/namen.py): Wird Parakeets Wort zu einem Namen, Canarys aber nicht,
    gewinnt Parakeet - es hörte Namen im Test öfter richtig („Korgo" statt
    „Korku")."""
    namen = {_norm(x) for x in korrektur.namen} if korrektur else set()

    def name(w: str) -> Optional[str]:
        k = korrektur.korrigieren(w)
        return k if _norm(k) in namen or _norm(k)[:-1] in namen else None

    cw = canary.split()
    if not para:
        # Parakeet hört nichts. Bei leiser Sprache von weiter weg hört Canary
        # trotzdem oft Richtiges (Kalles Headset-Test) - bei Rascheln aber
        # Müll („T S F"), den text_sauber erkennt.
        return [(0.0, w) for w in cw] if _sprachlich(canary) else []
    if not cw:
        return list(para)
    a, b = [_norm(w) for w in cw], [_norm(w) for _, w in para]
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    erg: list[tuple[Optional[float], str]] = []
    i, j = n, m
    while i or j:
        if i and j and d[i][j] == d[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            w = cw[i - 1]
            if a[i - 1] != b[j - 1] and namen and not name(w):
                pn = name(para[j - 1][1])
                if pn:
                    zeichen = w[len(w.rstrip(".,;:!?")):]     # Canarys Satzzeichen bleiben
                    w = pn.rstrip(".,;:!?") + zeichen
            erg.append((para[j - 1][0], w))
            i, j = i - 1, j - 1
        elif j and d[i][j] == d[i][j - 1] + 1:
            erg.append((para[j - 1][0], para[j - 1][1]))
            j -= 1
        else:
            erg.append((None, cw[i - 1]))
            i -= 1
    erg.reverse()
    # Wörter nur bei Canary: bleiben, wenn sie nach Sprache aussehen. Müll
    # („T S F", Ziffern) fliegt raus - nicht pauschal alles, sonst ging bei
    # leiser Sprache (Parakeet hört kaum etwas) das meiste verloren.
    lauf: list[int] = []
    weg: set[int] = set()
    for k, (t, _) in enumerate(erg + [(0.0, "")]):
        if t is None:
            lauf.append(k)
        else:
            if len(lauf) > MAX_NUR_CANARY and not _sprachlich(" ".join(erg[x][1] for x in lauf)):
                weg.update(lauf)
            lauf = []
    # Zeiten für Canary-Extrawörter: die des vorigen Worts (oder 0).
    aus, letzte = [], 0.0
    for k, (t, w) in enumerate(erg):
        if k in weg:
            continue
        letzte = t if t is not None else letzte
        aus.append((min(letzte, dauer), w))
    return aus


MIN_SPRECHER_S = 5.0        # wer insgesamt weniger redet, ist kein eigener Sprecher
MIN_SPRECHER_ANTEIL = 0.02


def kleine_sprecher_weg(abschnitte: list[Abschnitt], hoechstens: int = 0) -> list[Abschnitt]:
    """Sprecher mit kaum Redezeit dem zeitlich nächsten „echten" Sprecher
    geben. Im ersten echten Test (Gespräch, Leute unbekannt) kamen 34
    Sprecher heraus - meist Rascheln und Fetzen, je ein paar Sekunden.
    hoechstens: mehr Sprecher gibt es nicht - die mit der wenigsten Redezeit
    gehen auch an den nächsten. Kalle: SL + 5, selten 2 Gäste dazu, und der SL
    spricht NSCs mit verstellter Stimme - die soll keine neue Person sein."""
    dauer: dict[int, float] = {}
    for a in abschnitte:
        dauer[a.sprecher] = dauer.get(a.sprecher, 0.0) + (a.ende - a.start)
    gesamt = sum(dauer.values()) or 1.0
    gross = {sp for sp, d in dauer.items() if d >= max(MIN_SPRECHER_S, MIN_SPRECHER_ANTEIL * gesamt)}
    if hoechstens and len(gross) > hoechstens:
        gross = set(sorted(gross, key=lambda sp: dauer[sp], reverse=True)[:hoechstens])
    if not gross or len(gross) == len(dauer):
        return abschnitte
    echte = [a for a in abschnitte if a.sprecher in gross]
    for a in abschnitte:
        if a.sprecher not in gross:
            mitte = (a.start + a.ende) / 2
            a.sprecher = min(echte, key=lambda x: min(abs(mitte - x.start), abs(mitte - x.ende))).sprecher
    return abschnitte


def beitraege(abschnitte: list[Abschnitt], luecke: float = LUECKE_ZUSAMMEN_S) -> list[Abschnitt]:
    """Wie zusammenlegen(), aber mit Text: gleicher Sprecher, kurze Pause ->
    ein Beitrag."""
    erg: list[Abschnitt] = []
    for a in sorted(abschnitte, key=lambda x: x.start):
        if not a.text:
            continue
        if erg and erg[-1].sprecher == a.sprecher and a.start - erg[-1].ende <= luecke:
            erg[-1].ende = max(erg[-1].ende, a.ende)
            erg[-1].text = f"{erg[-1].text} {a.text}"
        else:
            erg.append(Abschnitt(a.start, a.ende, a.sprecher, a.text))
    return erg


class ZweitErkenner:
    """Canary für den Durchgang danach: bevorzugt der große (canary_gross),
    sonst der kleine (sherpa). Geht beim großen etwas schief - Laden oder ein
    Stück -, wechselt er für den Rest der Aufnahme auf den kleinen: lieber
    etwas gröberer Text als keiner. `name` sagt, wer gerade arbeitet."""

    def __init__(self, modelle: Path, threads: int, gross: bool = True) -> None:
        self.modelle, self.threads = modelle, threads
        self.gross = canary_gross.laden(modelle, threads) if gross else None
        self.klein = None
        if self.gross is None and canary_da(modelle):
            self.klein = _canary(modelle, threads)

    @property
    def name(self) -> str:
        return "gross" if self.gross else ("klein" if self.klein else "")

    def __bool__(self) -> bool:
        return bool(self.gross or self.klein)

    def text(self, seg) -> str:
        if self.gross is not None:
            try:
                return satzzeichen(self.gross.erkennen(seg))
            except Exception:  # noqa: BLE001 - Rückfall, nie die Aufnahme verlieren
                self.gross = None
                if canary_da(self.modelle):
                    self.klein = _canary(self.modelle, self.threads)
        if self.klein is not None:
            return satzzeichen(_erkennen(self.klein, seg)[0])
        return ""


def erkennen_parallel(ton, stuecke: list[tuple[float, float]], modelle: Path, threads: int,
                      stopp: threading.Event, gross: bool = True):
    """Beide Erkenner GLEICHZEITIG statt nacheinander: Parakeet läuft vorn,
    Canary arbeitet die Stücke ab, in denen Parakeet Sprache gehört hat.
    Gemessen (4 Kerne, 3,5 min Tischprobe): nacheinander mit je 3 Threads
    74 s, gleichzeitig mit je 2 Threads 54 s - die Modelle nutzen mehr als
    zwei Threads kaum, zwei Erkenner nebeneinander lasten die Kerne besser
    aus. (Sprechertrennung parallel dazu brachte nichts: 65 statt 57 s.)
    Liefert (s, e, tokens, zeiten, canary_text) in Stück-Reihenfolge."""
    import queue
    je = max(1, (threads + 1) // 2)
    asr = _erkenner(modelle, je)
    zweit = ZweitErkenner(modelle, je, gross) or None
    zu_canary: "queue.Queue" = queue.Queue()
    fertig: "queue.Queue" = queue.Queue()
    fehler: list[BaseException] = []

    def parakeet() -> None:
        try:
            for i, (s, e) in enumerate(stuecke):
                if stopp.is_set():
                    break
                _, tokens, zeiten = _erkennen(asr, ton[int(s * SR):int(e * SR)])
                (zu_canary if zweit is not None and tokens else fertig).put((i, s, e, tokens, zeiten))
        except BaseException as x:  # noqa: BLE001 - im Hauptfaden neu werfen
            fehler.append(x)
        finally:
            zu_canary.put(None)

    def canary() -> None:
        try:
            while True:
                job = zu_canary.get()
                if job is None:
                    break
                i, s, e, tokens, zeiten = job
                text = "" if stopp.is_set() else zweit.text(ton[int(s * SR):int(e * SR)])
                fertig.put((i, s, e, tokens, zeiten, text))
        except BaseException as x:  # noqa: BLE001
            fehler.append(x)
        finally:
            fertig.put(None)

    faeden = [threading.Thread(target=parakeet, daemon=True, name="genau-parakeet"),
              threading.Thread(target=canary, daemon=True, name="genau-canary")]
    for f in faeden:
        f.start()
    # In Reihenfolge herausgeben: Stücke ohne Canary-Arbeit überholen sonst.
    warten: dict[int, tuple] = {}
    naechstes, offen = 0, True
    while naechstes < len(stuecke):
        if stopp.is_set():
            raise InterruptedError
        while naechstes in warten:
            yield warten.pop(naechstes)
            naechstes += 1
        if naechstes >= len(stuecke):
            break
        if not offen:
            if fehler:
                raise fehler[0]
            raise InterruptedError
        x = fertig.get()
        if x is None:
            offen = False
            continue
        if len(x) == 5:
            x = (*x, "")
        warten[x[0]] = x[1:]
    if fehler:
        raise fehler[0]


ABDRUCK_MAX_S = 60.0     # so viel Rede je Sprecher reicht für einen sicheren Abdruck
ABDRUCK_STUECK_S = (1.5, 15.0)   # kürzere Fetzen sind unsicher, längere bringen nichts


def stimm_abdruecke(ton, abschnitte: list[Abschnitt], modelle: Path, threads: int = 1) -> dict:
    """Je Sprecher (S00, S01 … wie im Transkript) ein Stimmabdruck (TitaNet,
    nach Dauer gemittelt, Länge 1). Damit erkennt die App Stimmen am nächsten
    Abend wieder (aufnahme.py, Stimmprofile) - Kalle: einmal anmelden reicht."""
    import math
    import sherpa_onnx as so
    ex = so.SpeakerEmbeddingExtractor(
        so.SpeakerEmbeddingExtractorConfig(model=str(modelle / MODELLE["stimme"][1]), num_threads=threads))
    nummer = sprecher_nummern(abschnitte)
    je: dict[int, list[Abschnitt]] = {}
    for a in abschnitte:
        if a.ende - a.start >= ABDRUCK_STUECK_S[0]:
            je.setdefault(a.sprecher, []).append(a)
    erg: dict[str, list[float]] = {}
    for sp, liste in je.items():
        summe, gesamt = None, 0.0
        for a in sorted(liste, key=lambda x: x.start - x.ende):      # längste zuerst
            if gesamt >= ABDRUCK_MAX_S:
                break
            ende = min(a.ende, a.start + ABDRUCK_STUECK_S[1])
            stueck = ton[int(a.start * SR):int(ende * SR)]
            if len(stueck) < SR:
                continue
            st = ex.create_stream()
            st.accept_waveform(SR, stueck)
            st.input_finished()
            v = list(ex.compute(st))
            laenge = math.sqrt(sum(x * x for x in v)) or 1.0
            gewicht = ende - a.start
            v = [x / laenge * gewicht for x in v]
            summe = v if summe is None else [x + y for x, y in zip(summe, v)]
            gesamt += gewicht
        if summe:
            laenge = math.sqrt(sum(x * x for x in summe)) or 1.0
            erg[f"S{nummer[sp]:02d}"] = [round(x / laenge, 5) for x in summe]
    return erg


def transkribieren(pfad: Path, modelle: Path, personen: int = 0,
                   fortschritt: Optional[Callable[[float, str], None]] = None,
                   stopp: Optional[threading.Event] = None, namen=(),
                   abdruecke: Optional[dict] = None, richtung: Optional[Callable] = None,
                   plaetze: Optional[dict] = None, anmeldungen=(), zuordnung: Optional[dict] = None,
                   gross: bool = True) -> str:
    """Ganze Aufnahme -> Transkript „[hh:mm:ss] S00: …". fortschritt(0..1, Schritt).
    personen: höchstens so viele Sprecher (0 = bis zu 8).
    namen: Eigennamen der Runde (server/namen.py).
    abdruecke: wird (falls gegeben) mit den Stimmabdrücken je Sprecher gefüllt.
    richtung(ton, fenster): Sitzplatz-Merkmale des Tischmikros (server/richtung.py)
    oder None.
    plaetze/anmeldungen: feste Plätze (plaetze_sortieren). Klappt das, steht
    in zuordnung {S00: Name} - die Namen sind dann sicher, nicht geraten."""
    stopp = stopp or threading.Event()
    melden = fortschritt or (lambda a, s: None)
    threads = _threads()
    melden(0.0, "Ton lesen")
    ton = ton_laden(pfad)
    if len(ton) < SR:
        return ""
    melden(0.0, "Sprache finden")
    stuecke = sprache_finden(ton, modelle, stopp=stopp)
    # Sprecher trennen ist der kleinere Teil (im Test ~1/5 der Zeit).
    melden(0.02, "Sprecher trennen")
    # Zahl nie erzwingen, nur als Obergrenze (kleine_sprecher_weg): in der
    # Tisch-Simulation fand die Schwelle alle 4 Stimmen, „genau 4" legte zwei
    # Spielerinnen zusammen. Und Gäste, die nicht in der App stehen, fehlen
    # sonst.
    teile = None
    fest_namen: Optional[list[str]] = None
    if plaetze:
        try:
            erg = plaetze_sortieren(ton, stuecke, modelle, plaetze, list(anmeldungen), threads, stopp,
                                    lambda a: melden(0.02 + 0.23 * a, "Stimmen zuordnen"),
                                    (lambda fenster: richtung(ton, fenster)) if richtung else None)
        except InterruptedError:
            raise
        except Exception:   # noqa: BLE001 - dann frei sortieren wie bisher
            erg = None
        if erg is not None:
            teile, fest_namen = erg
    if teile is None:
        try:
            teile = sprecher_sortieren(ton, stuecke, modelle, threads, stopp,
                                       lambda a: melden(0.02 + 0.23 * a, "Stimmen sortieren"),
                                       (lambda fenster: richtung(ton, fenster)) if richtung else None)
        except InterruptedError:
            raise
        except Exception:   # noqa: BLE001 - dann der alte Weg
            teile = None
    if teile is None:
        # Alter Weg (bis 2.0.10; bleibt für alle, denen das neue Stimm-Modell
        # noch fehlt - kein Internet beim Update).
        dia = _sprechertrennung(modelle, threads, 0)

        def dia_weiter(fertig, gesamt):
            melden(0.02 + 0.18 * fertig / max(1, gesamt), "Sprecher trennen")
            return 1 if stopp.is_set() else 0
        roh = dia.process(ton, callback=dia_weiter).sort_by_start_time()
        if stopp.is_set():
            raise InterruptedError
        teile = [(x.start, x.end, x.speaker) for x in roh]
        # Grob -> fein (Testabend 04.11.: kurze Einwürfe landeten beim Falschen).
        try:
            teile = stimmen_nachhoeren(ton, stuecke, teile, modelle, threads, stopp,
                                       lambda a: melden(0.2 + 0.05 * a, "Stimmen nachhören"))
        except InterruptedError:
            raise
        except Exception:   # noqa: BLE001 - dann eben die gröbere Sprechertrennung
            pass
    if stopp.is_set():
        raise InterruptedError
    korrektur = _namen_korrektur(namen)
    sprach_s = sum(e - s for s, e in stuecke) or 1
    erledigt = 0.0
    abschnitte: list[Abschnitt] = []
    for s, e, tokens, zeiten, canary_text in erkennen_parallel(ton, stuecke, modelle, threads, stopp, gross):
        # sherpa-onnx zwingt Canary zu einem Wort, auch wenn es „nichts gesagt"
        # erkannt hat („first generated token is <|endoftext|> … Using the best
        # non-eos token instead", Konsole bei Kalle) - daher „T S F" & Co. Ist
        # nach dem Aufräumen nichts Sprachliches übrig: nur Parakeet.
        if canary_text and text_sauber(canary_text):
            # Beide hören, Canarys Text an Parakeets Wort-Zeiten (Tisch-Test:
            # Parakeet allein 21,5 %, Canary allein 16,9 %, beide 15,3 %).
            woerter = verschmelzen(canary_text, woerter_mit_zeit(tokens, zeiten), e - s, korrektur)
            tokens, zeiten = [" " + w for _, w in woerter], [t for t, _ in woerter]
        neu = stueck_zuordnen(s, e, tokens, zeiten, teile)
        for a in neu:
            a.text = text_sauber(korrektur.korrigieren(a.text))
            abschnitte.append(a)
        erledigt += e - s
        melden(0.25 + 0.75 * erledigt / sprach_s, "Text erkennen")
    fertig = beitraege(kleine_sprecher_weg(abschnitte, len(fest_namen) if fest_namen else
                                           personen or MAX_LEUTE_UNBEKANNT))
    if fest_namen and zuordnung is not None and fertig:
        nummer = sprecher_nummern(fertig)
        zuordnung.update({f"S{nr:02d}": fest_namen[sp] for sp, nr in nummer.items()})
    if abdruecke is not None and fertig:
        melden(1.0, "Stimmen merken")
        try:
            abdruecke.update(stimm_abdruecke(ton, fertig, modelle, threads))
        except Exception:   # noqa: BLE001 - ohne Abdrücke gibt es trotzdem ein Transkript
            pass
    return transkript_text(fertig)


# --- Live ---------------------------------------------------------------------------------

class Mitschrift:
    """Live: Silero-VAD schneidet Sprache heraus (≤ 12 s), pyannote trennt
    Sprecherwechsel IM Stück (am Tisch fällt man sich ins Wort, die Pausen
    reichen der VAD nicht), TitaNet ordnet die Stimme über den Abend zu, ein
    Erkenner-Aufruf je Stück, Wörter per Zeitstempel an den Sprecher."""

    def __init__(self, modelle: Path, personen: int = 0,
                 namen: Callable[[], list[str]] = lambda: []) -> None:
        import sherpa_onnx as so
        threads = _threads()
        self.vad = _vad(modelle, LIVE_STUECK_MAX_S)
        self.dia = _sprechertrennung(modelle, 1)
        self.abdruck = so.SpeakerEmbeddingExtractor(
            so.SpeakerEmbeddingExtractorConfig(model=str(modelle / MODELLE["stimme"][1]), num_threads=1))
        self.asr = _erkenner(modelle, threads)
        # Leute unbekannt: höchstens 8 - sonst wird live aus jedem Rascheln
        # ein neuer Sprecher (erster echter Test: S00 bis S33).
        self.stimmen = Stimmen(personen or MAX_LEUTE_UNBEKANNT)
        # Namen ändern sich am Abend (neue Gegner im Kampf) - je Stück frisch
        # holen, neu gebaut wird die Korrektur nur, wenn sich etwas tut.
        self._namen = namen
        self._namen_stand: Optional[tuple] = None
        self._korrektur = _namen_korrektur([])

    def korrektur(self):
        try:
            jetzt = tuple(self._namen() or ())
        except Exception:
            jetzt = ()
        if jetzt != self._namen_stand:
            self._namen_stand = jetzt
            self._korrektur = _namen_korrektur(jetzt)
        return self._korrektur

    def _stimme(self, ton):
        import numpy as np
        st = self.abdruck.create_stream()
        st.accept_waveform(SR, ton)
        st.input_finished()
        return np.array(self.abdruck.compute(st))

    def stueck(self, start_s: float, ton) -> list[tuple[float, int, str]]:
        """Ein VAD-Stück -> [(start_s, sprecher, text)]."""
        import numpy as np
        try:
            lokal = [(x.start, x.end, x.speaker) for x in self.dia.process(ton).sort_by_start_time()]
        except Exception:
            lokal = []
        if not lokal:
            lokal = [(0.0, len(ton) / SR, 0)]
        # Lokale Sprecher (0, 1 … nur in diesem Stück) -> Sprecher des Abends,
        # je lokaler Stimme ein Abdruck über alles, was sie hier sagt.
        global_von: dict[int, int] = {}
        for sp in sorted({x[2] for x in lokal}):
            alles = np.concatenate([ton[int(s * SR):int(e * SR)] for s, e, x in lokal if x == sp])
            global_von[sp] = self.stimmen.zuordnen(self._stimme(alles), len(alles) / SR)
        _, tokens, zeiten = _erkennen(self.asr, ton)
        teile = [(s, e, global_von[x]) for s, e, x in lokal]
        korrektur = self.korrektur()
        erg = []
        for s, sp, text in woerter_verteilen(tokens, zeiten, teile):
            text = text_sauber(korrektur.korrigieren(text))
            if text:
                erg.append((start_s + max(0.0, s), sp, text))
        return erg


def live_laufen(quelle, modelle: Path, ausgeben: Callable[[float, str, str], None],
                stopp: threading.Event, ab_s: float = 0.0, personen: int = 0,
                hinweis: Callable[[str], None] = lambda t: None,
                namen: Callable[[], list[str]] = lambda: []) -> None:
    """Blöcke aus ``quelle`` mitschreiben. ausgeben(sekunden_ab_beginn, „S01", text).
    Ton vor ab_s wird übergangen (Live erst mitten in der Aufnahme
    eingeschaltet: der Anfang ist dann Sache des genauen Durchgangs)."""
    import numpy as np
    m = Mitschrift(modelle, personen, namen)
    warte: list = []
    sperre = threading.Condition()
    fertig = threading.Event()

    def arbeiter() -> None:
        while True:
            with sperre:
                while not warte and not fertig.is_set():
                    sperre.wait(0.5)
                if not warte:
                    return
                # Live heißt live: kommt der Rechner nicht hinterher, lieber
                # Lücken als immer weiter zurückfallen. Die Aufnahme ist ja
                # vollständig, der genaue Durchgang danach holt alles.
                weg = rueckstau_kuerzen(warte)
                start_s, ton = warte.pop(0)
            if weg:
                hinweis(f"Rechner kommt nicht hinterher – {weg} Stück(e) übersprungen")
            try:
                for s, sp, text in m.stueck(start_s, ton):
                    ausgeben(s, f"S{sp:02d}", text)
            except Exception as e:      # ein kaputtes Stück beendet nicht den Abend
                hinweis(f"Fehler bei einem Stück: {e}")

    t = threading.Thread(target=arbeiter, daemon=True, name="live-erkennen")
    t.start()

    def abholen() -> None:
        while not m.vad.empty():
            seg = m.vad.front
            if seg.start / SR + len(seg.samples) / SR > ab_s:
                with sperre:
                    warte.append((seg.start / SR, np.array(seg.samples, dtype=np.float32)))
                    sperre.notify()
            m.vad.pop()

    puffer = np.zeros(0, dtype=np.float32)
    for block in quelle:
        # Silero will 512er-Fenster; Reste fürs nächste Mal aufheben.
        # (je 512 einzeln, siehe sprache_finden)
        puffer = np.concatenate([puffer, block])
        n = len(puffer) // 512 * 512
        for i in range(0, n, 512):
            m.vad.accept_waveform(puffer[i:i + 512])
        if n:
            puffer = puffer[n:]
            abholen()
        if stopp.is_set():
            break
    m.vad.flush()
    abholen()
    fertig.set()
    with sperre:
        sperre.notify()
    t.join()


def begriffe_lesen(text: str) -> list[str]:
    """Eingabe des SL (eine Zeile oder Komma je Name) -> saubere Liste."""
    erg, gesehen = [], set()
    for teil in re.split(r"[\n,;]+", str(text or "")):
        t = " ".join(teil.split())[:60]
        if len(t) >= 2 and t.lower() not in gesehen:
            gesehen.add(t.lower())
            erg.append(t)
    return erg[:300]


# --- Verwaltung im Server -----------------------------------------------------------------

class Sprache:
    """Hält den Zustand für die SL-Ansicht: Modelle (fehlen/laden/bereit), die
    Live-Mitschrift der laufenden Aufnahme und einen „genau"-Durchgang. Alles
    läuft in Hintergrund-Threads; sherpa-onnx gibt beim Rechnen das GIL frei
    (gemessen: Hauptthread hing höchstens 0,04 s), der Server bleibt flüssig."""

    def __init__(self, modelle: Path, aufnahmen) -> None:
        self.modelle = modelle
        self.aufnahmen = aufnahmen
        self.einst_pfad = aufnahmen.ordner / "einstellungen.json"
        self.laden: Optional[dict] = None        # {"b", "gesamt", "fehler"}
        self.live: Optional[dict] = None         # {"name", "hinweis", "stopp"}
        self.job: Optional[dict] = None          # {"name", "anteil", "schritt", "start", "stopp", "fehler"}
        # Aufnahmen, die genau transkribiert werden sollen, aber warten müssen:
        # auf einen laufenden Durchgang (CPU) oder aufs Genauer-Modell.
        self.warten: list[str] = []
        self._sperre = threading.Lock()
        # Von app.py gesetzt: Namen, die das Spiel gerade kennt, und wie viele
        # Leute laut App am Tisch sitzen (Spieler + SL).
        self.namen_quelle: Callable[[], list[str]] = lambda: []
        self.personen_quelle: Callable[[], int] = lambda: 0
        # Vier Kapseln des Tischmikros hören mit (Sprecher nach Sitzplatz).
        self.mithoerer = richtung_mod.Mithoerer()
        # Was der Sitzplatz-Erkennung noch fehlt (Mikro, SSL-Treiber,
        # Immersive) und der Ein-Klick-Weg zum Treiber. Der Installer landet
        # neben den Modellen - dort darf die App schreiben.
        self.einrichtung = connex_mod.Einrichtung(modelle / "treiber")
        # Geräteliste neu einlesen und Mithörer starten nie gleichzeitig: das
        # Neu-Einlesen zöge dem eben geöffneten Mikro den Strom weg.
        self._richt_sperre = threading.Lock()

    # Einstellungen (Live an/aus, Personenzahl, Namen & Begriffe) - überleben
    # den Neustart.
    def einstellungen(self) -> dict:
        try:
            e = json.loads(self.einst_pfad.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            e = {}
        if not isinstance(e, dict):
            # „null" oder eine Liste in der Datei legte sonst Aufnahme-Panel
            # und Start der Aufnahme lahm (Nachttest 08.12.2026).
            e = {}
        try:
            personen = max(0, min(12, int(e.get("personen") or 0)))
        except (TypeError, ValueError, OverflowError):
            personen = 0
        b = e.get("begriffe")
        # Live standardmäßig aus (seit 1.5.30): Kalle will nur das beste
        # Ergebnis, und das kommt vom genauen Durchgang danach - live ist
        # gröber und kostet beim Spielen Rechenzeit.
        # Großer Canary standardmäßig an (wenn da); aus = der kleine wie früher.
        return {"live": bool(e.get("live", False)), "personen": personen, "gross": bool(e.get("gross", True)),
                "begriffe": [x for x in b if isinstance(x, str)] if isinstance(b, list) else []}

    def einstellen(self, live: Optional[bool] = None, personen: Optional[int] = None,
                   begriffe: Optional[str] = None, gross: Optional[bool] = None) -> dict:
        e = self.einstellungen()
        if live is not None:
            e["live"] = bool(live)
        if personen is not None:
            e["personen"] = max(0, min(12, int(personen)))
        if begriffe is not None:
            e["begriffe"] = begriffe_lesen(begriffe)
        if gross is not None:
            e["gross"] = bool(gross)
        try:
            self.einst_pfad.parent.mkdir(parents=True, exist_ok=True)
            self.einst_pfad.write_text(json.dumps(e), encoding="utf-8")
        except OSError:
            pass
        if live is False and self.live:
            self.live["stopp"].set()
        elif live:
            self.aufnahme_laeuft()
        return e

    def begriffe(self) -> list[str]:
        return self.einstellungen()["begriffe"]

    def _app_namen(self) -> list[str]:
        try:
            return list(self.namen_quelle() or [])
        except Exception:
            return []

    def hoechstens(self, name: Optional[str] = None) -> int:
        """Obergrenze für den genauen Durchgang. Selbst eingestellt: genau die.
        Aus der App (Spieler + SL): 2 mehr - Kalle: „vllt mal noch 2 extra
        Gastspieler", die stehen oft nicht in der App."""
        if self.einstellungen()["personen"]:
            return self.einstellungen()["personen"]
        n = self.personen_fuer(name)
        return min(12, n + 2) if n else 0

    def personen_fuer(self, name: Optional[str] = None) -> int:
        """Eingestellt > laut Aufnahme (wer mitgespielt hat) > laut App jetzt."""
        n = self.einstellungen()["personen"]
        if n:
            return n
        if name:
            n = self.aufnahmen.personen_zahl(name)
        if not n:
            try:
                n = int(self.personen_quelle() or 0)
            except Exception:
                n = 0
        return n if n >= 2 else 0

    def bereit(self) -> bool:
        return pakete_da() and not set(PFLICHT) & set(modelle_fehlen(self.modelle))

    def status(self) -> dict:
        job = self.job
        e = self.einstellungen()
        return {
            "verfuegbar": pakete_da(),
            "bereit": self.bereit(),
            "groesseMb": sum(MODELLE[n][2] for n in modelle_fehlen(self.modelle))
            + (canary_gross.GROESSE_MB if canary_gross.fehlt(self.modelle) else 0),
            "genauerFehlt": pakete_da() and (not genau_komplett(self.modelle) or canary_gross.fehlt(self.modelle)),
            "grossDa": canary_gross.pakete_da() and canary_gross.da(self.modelle), "gross": e["gross"],
            "richtung": self.richtung_status(),
            "laden": None if not self.laden else {k: self.laden[k] for k in ("b", "gesamt", "fehler")},
            "live": None if not self.live else {"name": self.live["name"], "hinweis": self.live["hinweis"]},
            "job": None if not job else {k: job[k] for k in ("name", "anteil", "schritt", "start", "fehler")},
            "warten": list(self.warten),
            "liveAn": e["live"], "personen": e["personen"],
            "personenApp": self.personen_fuer(self.aufnahmen.aktiv["name"] if self.aufnahmen.aktiv else None)
            if not e["personen"] else 0,
            "begriffe": e["begriffe"],
        }

    # --- Modelle holen ---
    def modelle_holen(self) -> bool:
        with self._sperre:
            if (self.laden and not self.laden["fehler"]) or not pakete_da():
                return False
            self.laden = {"b": 0, "gesamt": 1, "fehler": None}

        def los() -> None:
            try:
                modelle_laden(self.modelle, lambda b, g: self.laden.update(b=b, gesamt=g))
                self.laden = None
                self.aufnahme_laeuft()
            except Exception as e:
                self.laden["fehler"] = f"Download fehlgeschlagen ({e.__class__.__name__}). Internet da?"
            # Wartende Aufnahmen jetzt rechnen - ging der Download schief, eben
            # ohne Genauer-Modell: besser als gar kein Transkript.
            self._naechste()
        threading.Thread(target=los, daemon=True, name="modelle-laden").start()
        return True

    def genauer_nachholen(self) -> None:
        """Beim Serverstart: wer vor 1.5.28 eingerichtet hat, hat das
        Genauer-Modell (Canary) nicht. Ohne Klick nachladen - Kalle will immer
        das beste Ergebnis. Ohne Internet bleibt der Knopf „⬇ Genauer"."""
        if pakete_da() and self.bereit() and (not genau_komplett(self.modelle) or canary_gross.fehlt(self.modelle)):
            self.modelle_holen()

    def unterbrochene_nachholen(self) -> None:
        """Beim Serverstart: Aufnahmen, die nie sauber beendet wurden, jetzt
        abschließen und genau transkribieren (siehe
        Aufnahmen.unterbrochene_abschliessen) - wie nach ■ Beenden, ohne Klick."""
        try:
            namen = self.aufnahmen.unterbrochene_abschliessen()
        except Exception:  # noqa: BLE001 - darf den Start nie stören
            return
        for name in namen:
            self.nach_aufnahme(name)

    def _laedt(self) -> bool:
        return bool(self.laden and not self.laden["fehler"])

    # --- Richtung (vier Kapseln, server/richtung.py) ---
    def richtung_starten(self) -> None:
        """Nach Start einer Aufnahme: mithören, falls das Mikro seine Kapseln
        einzeln hergibt. Im Hintergrund - das Öffnen des Geräts kann eine
        Sekunde dauern, und geht es nicht, läuft die Aufnahme trotzdem."""
        a = self.aufnahmen.aktiv
        if not a or not pakete_da():
            return
        name = a["name"]
        pfad = richtung_mod.pfad_fuer(self.aufnahmen.ordner, name)

        def los() -> None:
            from . import diag
            with self._richt_sperre:
                # Erst frisch nachsehen: PortAudio merkt sich die Geräte vom
                # Programmstart - wer Immersive erst danach einschaltet (oder
                # den Treiber eben installiert hat), bliebe sonst unerkannt.
                if not self.mithoerer.laeuft:
                    self.einrichtung.pruefen(neu=True)
                gestartet = self.mithoerer.starten(pfad)
            if gestartet:
                g = self.mithoerer.geraet or {}
                stumm = (self.einrichtung.zustand() or {}).get("stumm")
                diag.log(f"RICHTUNG hört mit: {g.get('name')} [{g.get('api')}, {g.get('fs')} Hz]"
                         + (" - Kapseln stumm (Immersive aus?)" if stumm else ""))
            else:
                # Damit sich am echten Mikro nachsehen lässt, woran es lag
                # (Immersive aus? Treiber fehlt? Gerät belegt?).
                diag.log(f"RICHTUNG aus ({self.mithoerer.fehler or 'kein Mikro mit einzelnen Kapseln'}): "
                         f"{richtung_mod.geraete_text()}")
            # Inzwischen schon wieder beendet (Doppelklick)? Dann nicht weiterlaufen.
            if not self.aufnahmen.aktiv or self.aufnahmen.aktiv["name"] != name:
                self.mithoerer.stoppen()
        threading.Thread(target=los, daemon=True, name="richtung").start()

    def richtung_stoppen(self) -> None:
        self.mithoerer.stoppen()

    def richtung_status(self) -> dict:
        m = self.mithoerer
        return {"laeuft": m.laeuft, "geraet": (m.geraet or {}).get("name") if m.laeuft else None,
                "einrichtung": self.einrichtung.zustand()}

    def richtung_pruefen(self) -> None:
        """Mikro/Treiber/Immersive neu ansehen (Programmstart, „Erneut
        prüfen"). Läuft der Mithörer, ist ohnehin alles da - dann Finger weg
        von der Geräteliste."""
        if not pakete_da():
            return
        with self._richt_sperre:
            if not self.mithoerer.laeuft:
                self.einrichtung.pruefen(neu=True)

    # --- Live ---
    def aufnahme_laeuft(self) -> None:
        """Nach Start einer Aufnahme (und wenn Live eingeschaltet wird):
        mitschreiben, falls gewünscht und möglich."""
        a = self.aufnahmen.aktiv
        if not a or not self.einstellungen()["live"] or not self.bereit():
            return
        if self.live and self.live["name"] == a["name"] and not self.live["stopp"].is_set():
            return
        if self.live:
            self.live["stopp"].set()
        name, start = a["name"], a["start"]
        stopp = threading.Event()
        zustand = {"name": name, "hinweis": None, "stopp": stopp}
        self.live = zustand
        # Live mitten in der Aufnahme eingeschaltet -> erst ab jetzt (in Ton-Zeit).
        ab_s = max(0.0, a.get("dauerMs", 0) / 1000 - 3)

        def laeuft() -> bool:
            return bool(self.aufnahmen.aktiv and self.aufnahmen.aktiv["name"] == name)

        def teile_lesen():
            """Alle Teile nacheinander mitlesen: ein Teil ist zu Ende, sobald
            der nächste angelegt ist - dann den Rest lesen und weiter."""
            nr = 1
            while True:
                while True:
                    akt = self.aufnahmen.aktiv
                    teile = (akt or {}).get("teile") or []
                    if stopp.is_set() or not laeuft():
                        if len(teile) < nr:
                            return
                    if len(teile) >= nr:
                        break
                    time.sleep(0.5)
                t = teile[nr - 1]
                pfad = self.aufnahmen._teil_pfad(name, nr, t["e"])
                fmt = {".ogg": "ogg", ".m4a": "mp4"}.get(t["e"], "webm")

                def offen(n=nr) -> bool:
                    akt = self.aufnahmen.aktiv
                    return laeuft() and len((akt or {}).get("teile") or []) == n
                yield from ton_mitlesen(pfad, offen, stopp, fmt)
                if stopp.is_set() or not laeuft():
                    return
                nr += 1

        def ausgeben(s: float, sprecher: str, text: str) -> None:
            if laeuft():
                self.aufnahmen.live(start + int(s * 1000), sprecher, text)

        def hinweis(t: str) -> None:
            zustand["hinweis"] = t

        def los() -> None:
            try:
                # teile_lesen wartet aufs erste Stück: vorher gibt es die Datei
                # (und ihren Kopf) nicht.
                quelle = teile_lesen()
                # Personenzahl live nur als Obergrenze (Stimmen): wer später
                # dazukommt, landet sonst nie als eigener Sprecher.
                live_laufen(quelle, self.modelle, ausgeben, stopp, ab_s=ab_s,
                            personen=self.personen_fuer(name), hinweis=hinweis,
                            namen=lambda: self.begriffe() + self._app_namen() + self.aufnahmen.namen(name))
            except Exception as e:
                zustand["hinweis"] = f"Live-Mitschrift abgebrochen ({e.__class__.__name__})"
                return
            if self.live is zustand:
                self.live = None
        threading.Thread(target=los, daemon=True, name="live").start()

    # --- Danach ---
    def nach_aufnahme(self, name: str) -> None:
        """Aufnahme beendet: gleich genau transkribieren, ohne Knopf (seit
        1.5.30, Kalle: „immer das beste Ergebnis"). Fehlt das Genauer-Modell,
        erst das holen - genau() wartet darauf."""
        if not pakete_da() or not self.bereit():
            return
        if name not in self.warten:
            self.warten.append(name)
        if not genau_komplett(self.modelle) and not self._laedt():
            self.modelle_holen()          # rechnet die Wartenden danach
        else:
            self._naechste()

    def _naechste(self) -> None:
        """Die nächste wartende Aufnahme starten. Weg sind nur die, die gar
        nicht gehen (Ton gelöscht); wer weiter warten muss, bleibt vorn."""
        for name in list(self.warten):
            if self.genau(name):
                return                    # läuft - oder muss weiter warten
            if name in self.warten:
                self.warten.remove(name)

    def genau(self, name: str) -> bool:
        pfad = self.aufnahmen.audio_pfade(name)
        if not pfad or not self.bereit():
            return False
        if self.aufnahmen.aktiv and self.aufnahmen.aktiv["name"] == name:
            return False                      # erst nach dem Ende
        with self._sperre:
            busy = self.job and not self.job.get("fehler")
            if busy and self.job["name"] == name:
                return False
            if busy or self._laedt() or self.aufnahmen.aktiv:
                # Einer nach dem anderen (CPU); beim Download des
                # Genauer-Modells darauf warten statt ohne zu rechnen; und
                # nicht, während gespielt und aufgenommen wird (der Laptop
                # soll flüssig bleiben) - nach_aufnahme() holt es nach.
                if name not in self.warten:
                    self.warten.append(name)
                return True
            if name in self.warten:
                self.warten.remove(name)
            stopp = threading.Event()
            job = {"name": name, "anteil": 0.0, "schritt": "startet", "start": int(time.time() * 1000),
                   "stopp": stopp, "fehler": None}
            self.job = job

        def melden(anteil: float, schritt: str) -> None:
            job["anteil"], job["schritt"] = round(anteil, 4), schritt

        def los() -> None:
            try:
                namen = self.begriffe() + self.aufnahmen.namen(name) + self._app_namen()
                abdruecke: dict = {}
                meta = self.aufnahmen._meta(name) or {}
                rpfad = richtung_mod.pfad_fuer(self.aufnahmen.ordner, name)
                plaetze, anmeldungen = self.aufnahmen.feste_plaetze(name)
                zuordnung: dict = {}
                text = transkribieren(pfad, self.modelle, self.hoechstens(name), melden, stopp, namen=namen,
                                      abdruecke=abdruecke,
                                      richtung=(lambda ton, fenster: richtung_mod.fuer_ton(rpfad, meta, ton, SR, fenster))
                                      if rpfad.exists() else None,
                                      plaetze=plaetze, anmeldungen=anmeldungen, zuordnung=zuordnung,
                                      gross=self.einstellungen()["gross"])
                if text.strip():
                    (self.aufnahmen.ordner / f"{name}-transkript.txt").write_text(text, encoding="utf-8")
                    self.aufnahmen.abdruecke_speichern(name, abdruecke)
                    # Feste Plätze (alle vorgestellt): Namen stehen fest. Sonst
                    # wer ist wer aus dem Kontext, ohne dass der SL wählen muss.
                    if not (zuordnung and self.aufnahmen.sprecher_fest(name, zuordnung)):
                        self.aufnahmen.sprecher_automatisch(name)
                self.job = None
            except InterruptedError:
                self.job = None
            except Exception as e:
                job["fehler"] = f"Abgebrochen ({e.__class__.__name__})"
            if not stopp.is_set():
                self._naechste()
        threading.Thread(target=los, daemon=True, name="genau").start()
        return True

    def genau_abbrechen(self) -> None:
        # Abbrechen heißt: Laptop soll Ruhe geben - auch die Wartenden nicht.
        self.warten.clear()
        job = self.job
        if job:
            job["stopp"].set()
            if job.get("fehler"):
                self.job = None
