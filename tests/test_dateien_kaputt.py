"""Kaputte Dateien in data/ (Strom weg mitten im Schreiben, Platte voll) dürfen
die App nicht lahmlegen - Nachttest 08.12.2026. Vorher: ein Byte, das kein
UTF-8 ist, und die App startete nicht mehr; „null" in einer Nebendatei und das
Aufnahme-Panel blieb leer."""
import json

import pytest

from server import aufnahme as A
from server import game as gmod
from server import sicherung, update
from server.sprache import Sprache

KEIN_UTF8 = b'{"a": "\xff\xfe\x80"}'


@pytest.mark.parametrize("datei", ["ROSTER_FILE", "BESTIARY_FILE", "PROTOKOLLE_FILE",
                                   "GRUPPENKASSE_FILE", "SCHIFF_FILE", "KARTE_FILE", "SETTINGS_FILE"])
def test_kein_utf8_beim_start(fresh_game, datei):
    getattr(gmod, datei).write_bytes(KEIN_UTF8)
    g = gmod.Game()
    json.dumps(g.snapshot(), allow_nan=False)


@pytest.mark.parametrize("inhalt", [b"[1, 2]", b"7", b"null", b'["a"]'])
def test_settings_kein_objekt(fresh_game, inhalt):
    gmod.SETTINGS_FILE.write_bytes(inhalt)
    g = gmod.Game()
    assert g.benny_start == 3


def test_roster_mit_fremden_eintraegen(fresh_game):
    gmod.ROSTER_FILE.write_text('[1, "x", null, {"id": "c-1", "name": "Flix"}]', encoding="utf-8")
    g = gmod.Game()
    assert [r["name"] for r in g.roster] == ["Flix"]
    json.dumps(g.snapshot(), allow_nan=False)


@pytest.mark.parametrize("inhalt", [b"null", b"[1]", b"7", KEIN_UTF8])
def test_aufnahme_nebendateien_kaputt(tmp_path, inhalt):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    auf.ordner.mkdir(parents=True)
    (auf.ordner / "2026-12-08_20-00.json").write_bytes(inhalt)
    (auf.ordner / "einstellungen.json").write_bytes(inhalt)
    assert auf.status()["liste"] == []
    sp = Sprache(tmp_path / "modelle", auf)
    assert sp.einstellungen() == {"live": False, "personen": 0, "gross": True, "begriffe": []}


def test_aufnahme_meta_mit_falschen_listen(tmp_path):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    auf.ordner.mkdir(parents=True)
    (auf.ordner / "2026-12-08_20-00.json").write_text(json.dumps(
        {"name": "2026-12-08_20-00", "start": 1, "endung": ".webm", "ereignisse": 5, "teile": 3,
         "pausen": "x", "dauerMs": 1000, "ende": 2}), encoding="utf-8")
    (auf.ordner / "2026-12-08_20-00.webm").write_bytes(b"x" * 100)
    assert [e["name"] for e in auf.status()["liste"]] == ["2026-12-08_20-00"]


def test_transkript_kein_utf8(tmp_path):
    auf = A.Aufnahmen(tmp_path / "aufnahmen")
    auf.ordner.mkdir(parents=True)
    (auf.ordner / "2026-12-08_20-00-transkript.txt").write_bytes(b"[00:00] SPRECHER_1: Hallo \xff\n")
    assert "Hallo" in auf._text("2026-12-08_20-00", "genau")


def test_update_stand_kein_objekt(tmp_path, monkeypatch):
    pfad = tmp_path / "update-stand.json"
    pfad.write_text("[1]", encoding="utf-8")
    monkeypatch.setattr(update, "STAND_DATEI", pfad)
    assert update.fortschritt()["version"]


def test_sicherung_trotz_kaputter_merkdatei(tmp_path):
    ordner = tmp_path / "sicherungen"
    ordner.mkdir()
    (ordner / ".letzter-stand").write_bytes(b"\xff\xfe")
    (tmp_path / "uploads").mkdir()
    assert sicherung.auto_sichern({"roster": []}, tmp_path / "uploads", ordner)
