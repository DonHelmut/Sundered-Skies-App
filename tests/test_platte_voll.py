"""Extra-Prüfung 09.12.2026: Festplatte voll - Schreiben schlägt fehl."""
import asyncio
import errno
import json
import pathlib
from types import SimpleNamespace

import pytest

from server import aufnahme as A
from server import app as APP
from server import game as gmod
from server import sicherung

VOLL = OSError(errno.ENOSPC, "No space left on device")


class _Datei:
    def __init__(self, name, data):
        self.filename, self._data = name, data

    async def read(self):
        return self._data


def _halb_schreiben(monkeypatch):
    """write_bytes/write_text schreiben die Hälfte und brechen dann ab -
    genau so sieht eine volle Platte aus."""
    echt = pathlib.Path.write_bytes

    def wb(self, data):
        echt(self, data[: len(data) // 2])
        raise VOLL
    monkeypatch.setattr(pathlib.Path, "write_bytes", wb)


def test_upload_hinterlaesst_kein_halbes_bild(tmp_path, monkeypatch):
    monkeypatch.setattr(APP, "UPLOAD_DIR", tmp_path)
    bild = b"\x89PNG" + b"x" * 1000
    _halb_schreiben(monkeypatch)
    antwort = asyncio.run(APP.upload(None, _Datei("a.png", bild)))
    assert antwort.status_code == 507
    assert list(tmp_path.iterdir()) == []
    monkeypatch.undo()
    monkeypatch.setattr(APP, "UPLOAD_DIR", tmp_path)
    url = json.loads(asyncio.run(APP.upload(None, _Datei("a.png", bild))).body)["url"]
    assert (tmp_path / url.rsplit("/", 1)[1]).read_bytes() == bild   # nicht das halbe von vorhin


class _VolleDatei:
    def __init__(self, echt):
        self._f = echt

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self._f.close()

    def tell(self):
        return self._f.tell()

    def write(self, daten):
        self._f.write(daten[: len(daten) // 2])
        self._f.flush()
        raise VOLL

    def flush(self):
        self._f.flush()

    def truncate(self, n):
        return self._f.truncate(n)


def test_aufnahme_stueck_wird_nicht_halb_angehaengt(tmp_path, monkeypatch):
    a = A.Aufnahmen(tmp_path)
    a.starten("audio/webm")
    name = a.aktiv["name"]
    assert a.stueck(name, b"A" * 100)
    echt_open = open
    monkeypatch.setattr("builtins.open", lambda p, m="r", *x, **k: _VolleDatei(echt_open(p, m, *x, **k))
                        if m == "ab" else echt_open(p, m, *x, **k))
    with pytest.raises(OSError):
        a.stueck(name, b"B" * 100)
    monkeypatch.undo()
    assert a.stueck(name, b"B" * 100)          # der Browser schickt es nochmal
    datei = next(tmp_path.glob(f"{name}*.webm"))
    assert datei.read_bytes() == b"A" * 100 + b"B" * 100


def test_auto_sicherung_laesst_keine_tmp_liegen(tmp_path, monkeypatch):
    ordner = tmp_path / "s"
    _halb_schreiben(monkeypatch)
    with pytest.raises(OSError):
        sicherung.auto_sichern({"roster": []}, tmp_path, ordner)
    assert not list(ordner.glob("*.tmp"))


def test_speichern_bei_voller_platte_still_aber_geloggt(fresh_game, monkeypatch):
    zeilen = []
    from server import diag
    monkeypatch.setattr(diag, "log", zeilen.append)
    echt = json.dump

    def halb(data, fh, **k):
        fh.write("[{")
        raise VOLL
    monkeypatch.setattr(gmod.json, "dump", halb)
    fresh_game.save_roster()
    fresh_game.save_roster()
    assert not list(gmod.DATA_DIR.glob("*.tmp"))
    assert len([z for z in zeilen if "SPEICHERN FEHLGESCHLAGEN" in z]) == 1
    monkeypatch.setattr(gmod.json, "dump", echt)
    fresh_game.save_roster()
    assert gmod.ROSTER_FILE.exists()


# --- Viele Bilder (Extra-Prüfung 09.12.2026) ----------------------------------

def test_schiffsbild_kommt_mit_in_die_sicherung():
    name = "a" * 32 + ".png"
    daten = {"schiff": {"name": "Sturmvogel", "bild": f"/uploads/{name}"}}
    assert name in sicherung.bilder_der_sicherung(daten)


def test_aufraeumen_laesst_bilder_aus_nachrichten(fresh_game):
    name = "b" * 32 + ".png"
    (gmod.UPLOAD_DIR / name).write_bytes(b"\x89PNG")
    fresh_game.apply({"type": "message", "target": "all", "text": "Seht!", "imageUrl": f"/uploads/{name}"})
    assert fresh_game.bilder_aufraeumen()["geloescht"] == 0
    assert (gmod.UPLOAD_DIR / name).exists()
