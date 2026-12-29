"""Canary 1B v2 (NVIDIA, groß) als zweiter Erkenner der genauen Mitschrift.

Vorgeschichte: Der kleine Canary (180M, sherpa-onnx) war bisher der zweite
Erkenner neben Parakeet. Auf Kalles echtem Abend (27.11.2026, 2 x 12 min)
war der große schneller (9x statt 5,5x Echtzeit) und lieferte in der
Stichprobe oft bessere Wörter; laut Benchmark 4,5 statt 7,3 % Wortfehler.
Für sherpa-onnx gibt es ihn nicht, nur als ONNX für `onnx-asr`
(istupakov/canary-1b-v2-onnx). Darum dieses eigene kleine Modul.

Er ist immer ZUSATZ mit Rückfallweg (Kalle: „immer mit Möglichkeit des
Fallbacks"): Fehlt das Modell, fehlt onnx-asr, bricht das Laden oder ein Stück
ab, oder hat der SL ihn abgeschaltet, nimmt sprache.py den kleinen Canary wie
bisher. Eine Aufnahme geht dadurch nie verloren.
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable, Optional

# Fester Stand (Commit) statt „main": ein späteres Umbauen des Modells beim
# Anbieter soll nicht ungeprüft bei Kalles Runde landen.
REVISION = "0398abf37d0cdcd77e9cefcbfe5f5f5e946bf68c"
_BASIS = f"https://huggingface.co/istupakov/canary-1b-v2-onnx/resolve/{REVISION}"
ORDNER = "canary-1b-v2-onnx-int8"
# (Datei, Größe in Bytes) - Größe prüft nach dem Laden, ob alles ankam.
DATEIEN = (
    ("encoder-model.int8.onnx", 859612949),
    ("decoder-model.int8.onnx", 190306760),
    ("vocab.txt", 208022),
    ("config.json", 193),
)
GROESSE_MB = 1000


def pakete_da() -> bool:
    """Ist onnx-asr (mit onnxruntime) im Paket? Sonst gibt es den großen nicht."""
    # Nur nachsehen, nicht importieren: Im Server selbst darf onnxruntime nicht
    # geladen werden (siehe Gross) - das macht allein das Kind.
    import importlib.util
    try:
        return all(importlib.util.find_spec(n) is not None for n in ("onnx_asr", "onnxruntime"))
    except Exception:  # noqa: BLE001
        return False


def da(modelle: Path) -> bool:
    """Alle Dateien da, in der richtigen Größe?"""
    ordner = modelle / ORDNER
    try:
        return all((ordner / n).stat().st_size == g for n, g in DATEIEN)
    except OSError:
        return False


def fehlt(modelle: Path) -> bool:
    """Lohnt sich das Nachladen? Nur wenn er auch laufen könnte."""
    return pakete_da() and not da(modelle)


def holen(modelle: Path, laden: Callable[..., None], weiter: Callable[[int], None],
          stopp: threading.Event) -> None:
    """Fehlende Dateien holen. `laden` ist sprache._laden (schreibt .teil und
    benennt am Ende um). Wirft bei Fehlern - der Aufrufer behandelt das als
    „nicht schlimm, es bleibt beim kleinen Canary"."""
    ordner = modelle / ORDNER
    ordner.mkdir(parents=True, exist_ok=True)
    for name, groesse in DATEIEN:
        ziel = ordner / name
        try:
            if ziel.stat().st_size == groesse:
                continue
        except OSError:
            pass
        laden(f"{_BASIS}/{name}", ziel, weiter, stopp)
        if ziel.stat().st_size != groesse:
            ziel.unlink(missing_ok=True)      # halbe Datei gilt nicht als Modell
            raise OSError(f"{name}: falsche Größe")


class Gross:
    """Der große Canary, in einem EIGENEN Prozess. Warum nicht im Server selbst:
    sherpa-onnx bringt eine eigene onnxruntime.dll mit, onnx-asr die des
    Python-Pakets - gleicher Name, unter Windows teilen sie sich im selben
    Prozess nur EINE (Versions-Streit, im schlimmsten Fall Absturz der ganzen
    App mitten in der Mitschrift). Als Kindprozess trennt sich das, und stirbt
    er, fällt sprache.py auf den kleinen Canary zurück. Ein Aufruf je Stück
    (≤ 20 s, von der VAD); das Kind liest Ton, antwortet je Stück eine Zeile."""

    ZEIT_S = 180      # so lange darf EIN Stück rechnen (normal: 1–3 s), sonst gilt er als hängend

    def __init__(self, modelle: Path, threads: int) -> None:
        import subprocess
        import sys
        if getattr(sys, "frozen", False):
            befehl = [sys.executable, "--canary-gross", str(modelle), str(threads)]
        else:
            befehl = [sys.executable, "-m", "server.canary_gross", str(modelle), str(threads)]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.p = subprocess.Popen(befehl, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, creationflags=flags,
                                  cwd=None if getattr(sys, "frozen", False) else str(Path(__file__).resolve().parents[1]))
        antwort = self._lesen()
        if antwort.get("bereit") != 1:
            self.schliessen()
            raise RuntimeError(antwort.get("fehler") or "Canary groß startet nicht")

    def _lesen(self) -> dict:
        import json
        import threading
        wache = threading.Timer(self.ZEIT_S, self.p.kill)
        wache.start()
        try:
            zeile = self.p.stdout.readline()
        finally:
            wache.cancel()
        if not zeile:
            raise RuntimeError("Canary groß: Prozess beendet")
        return json.loads(zeile.decode("utf-8"))

    def erkennen(self, ton) -> str:
        import numpy as np
        roh = np.ascontiguousarray(ton, dtype="<f4").tobytes()
        self.p.stdin.write(len(roh).to_bytes(4, "little") + roh)
        self.p.stdin.flush()
        antwort = self._lesen()
        if "fehler" in antwort:
            raise RuntimeError(antwort["fehler"])
        return str(antwort.get("text", "")).strip()

    def schliessen(self) -> None:
        try:
            self.p.kill()
        except Exception:  # noqa: BLE001
            pass

    def __del__(self) -> None:
        self.schliessen()


def laden(modelle: Path, threads: int) -> Optional[Gross]:
    """Geladener Erkenner oder None (fehlt, Fehler) - nie eine Ausnahme."""
    if not pakete_da() or not da(modelle):
        return None
    try:
        return Gross(modelle, threads)
    except Exception:  # noqa: BLE001 - Rückfall auf den kleinen Canary
        return None


def worker(modelle: str, threads: int) -> None:
    """Kindprozess: Modell laden, dann je Stück „4 Byte Länge + float32-Ton"
    lesen und eine JSON-Zeile antworten. Ende, wenn der Server zumacht."""
    import json
    import sys
    import numpy as np
    aus = sys.stdout.buffer
    ein = sys.stdin.buffer

    def senden(d: dict) -> None:
        aus.write((json.dumps(d, ensure_ascii=False) + "\n").encode("utf-8"))
        aus.flush()
    try:
        import onnx_asr
        import onnxruntime as ort
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = max(1, threads)
        asr = onnx_asr.load_model("nemo-canary-1b-v2", path=str(Path(modelle) / ORDNER),
                                  quantization="int8", sess_options=opt)
    except Exception as e:  # noqa: BLE001
        senden({"fehler": f"{e.__class__.__name__}: {e}"})
        return
    senden({"bereit": 1})
    while True:
        kopf = ein.read(4)
        if len(kopf) < 4:
            return
        n = int.from_bytes(kopf, "little")
        roh = ein.read(n)
        if len(roh) < n:
            return
        try:
            ton = np.frombuffer(roh, dtype="<f4").astype(np.float32)
            senden({"text": str(asr.recognize(ton, sample_rate=16000, language="de")).strip()})
        except Exception as e:  # noqa: BLE001 - ein Stück darf scheitern, der Rest läuft
            senden({"fehler": f"{e.__class__.__name__}: {e}"})


if __name__ == "__main__":
    import sys
    worker(sys.argv[1], int(sys.argv[2]))
