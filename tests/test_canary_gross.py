"""Großer Canary (server/canary_gross.py) mit Rückfallweg. Das echte Modell
(1 GB) läuft hier nicht - geprüft wird, dass bei JEDEM Problem der kleine
Canary einspringt und nie eine Ausnahme aus dem Erkennen kommt."""
import threading

import pytest

from server import canary_gross as CG
from server import sprache as SP


def _modell_ordner(tmp_path, groessen=None):
    d = tmp_path / CG.ORDNER
    d.mkdir()
    for n, g in CG.DATEIEN:
        (d / n).write_bytes(b"x" * (groessen or {}).get(n, g) if g < 1000 else b"")
    return d


def test_da_prueft_groesse(tmp_path):
    assert not CG.da(tmp_path)
    d = tmp_path / CG.ORDNER
    d.mkdir()
    for n, g in CG.DATEIEN:
        with open(d / n, "wb") as f:
            f.truncate(g)          # sparse: richtige Größe ohne 1 GB Platte
    assert CG.da(tmp_path)
    with open(d / "vocab.txt", "wb") as f:
        f.truncate(5)              # halbe Datei gilt nicht als Modell
    assert not CG.da(tmp_path)


def test_holen_ueberspringt_vorhandenes_und_verwirft_falsche_groesse(tmp_path):
    geholt = []

    def laden(url, ziel, weiter, stopp):
        geholt.append(ziel.name)
        with open(ziel, "wb") as f:
            f.truncate(dict(CG.DATEIEN)[ziel.name] - (1 if ziel.name == "vocab.txt" else 0))
    d = tmp_path / CG.ORDNER
    d.mkdir()
    with open(d / "config.json", "wb") as f:
        f.truncate(193)
    with pytest.raises(OSError):
        CG.holen(tmp_path, laden, lambda n: None, threading.Event())
    assert "config.json" not in geholt
    assert not (d / "vocab.txt").exists()


class _Kaputt:
    def erkennen(self, ton):
        raise RuntimeError("onnx kaputt")


class _Gut:
    def erkennen(self, ton):
        return "Ich ziehe meine Axt ."


def _zweit(monkeypatch, gross, klein_da=True):
    monkeypatch.setattr(CG, "laden", lambda m, t: gross)
    monkeypatch.setattr(SP, "canary_da", lambda m: klein_da)
    monkeypatch.setattr(SP, "_canary", lambda m, t: "klein")
    monkeypatch.setattr(SP, "_erkennen", lambda asr, ton: (f"{asr} sagt Hallo .", [], []))


def test_gross_wird_bevorzugt(monkeypatch, tmp_path):
    _zweit(monkeypatch, _Gut())
    z = SP.ZweitErkenner(tmp_path, 1)
    assert z.name == "gross" and z.text([0.0]) == "Ich ziehe meine Axt."


def test_gross_abgeschaltet_oder_fehlt_nimmt_klein(monkeypatch, tmp_path):
    _zweit(monkeypatch, _Gut())
    assert SP.ZweitErkenner(tmp_path, 1, gross=False).name == "klein"
    _zweit(monkeypatch, None)
    z = SP.ZweitErkenner(tmp_path, 1)
    assert z.name == "klein" and z.text([0.0]) == "klein sagt Hallo."


def test_gross_bricht_mittendrin_ab_dann_klein_fuer_den_Rest(monkeypatch, tmp_path):
    _zweit(monkeypatch, _Kaputt())
    z = SP.ZweitErkenner(tmp_path, 1)
    assert z.name == "gross"
    assert z.text([0.0]) == "klein sagt Hallo."      # kein Fehler nach außen
    assert z.name == "klein"


def test_nichts_da_gibt_leeren_text_statt_fehler(monkeypatch, tmp_path):
    _zweit(monkeypatch, None, klein_da=False)
    z = SP.ZweitErkenner(tmp_path, 1)
    assert not z and z.text([0.0]) == ""


def test_einstellung_gross_standard_an(tmp_path):
    s = SP.Sprache.__new__(SP.Sprache)
    s.einst_pfad = tmp_path / "e.json"
    assert s.einstellungen()["gross"] is True
    s.einst_pfad.write_text('{"gross": false}', encoding="utf-8")
    assert s.einstellungen()["gross"] is False


def test_kindprozess_ohne_modell_gibt_fehler_statt_absturz(tmp_path, monkeypatch):
    # Modell-Ordner leer: das Kind meldet den Fehler als Zeile, der Server
    # bekommt None und nimmt den kleinen Canary - kein Hänger, keine Ausnahme.
    monkeypatch.setattr(CG, "da", lambda m: True)
    monkeypatch.setattr(CG, "pakete_da", lambda: True)
    with pytest.raises(RuntimeError):
        CG.Gross(tmp_path, 1)
    assert CG.laden(tmp_path, 1) is None
