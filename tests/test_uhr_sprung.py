"""Extra-Prüfung 09.12.2026: Windows stellt mitten im Abend die Uhr
(Zeitabgleich nach dem Aufwachen, falsch gestellte CMOS-Uhr)."""
import os
import time

from server import aufnahme as A
from server import game as gmod
from server import sicherung, uhr


def _uhr_springt(monkeypatch, sprung_s):
    echt = time.time
    monkeypatch.setattr(uhr.time, "time", lambda: echt() + sprung_s)


def test_spieluhr_springt_nicht_mit(monkeypatch):
    vorher = gmod.now_ms()
    _uhr_springt(monkeypatch, -3600)
    nachher = gmod.now_ms()
    assert 0 <= nachher - vorher < 5000
    _uhr_springt(monkeypatch, +3600)
    assert gmod.now_ms() - nachher < 5000


def test_nachricht_nach_rueckstellen_ist_neuer(monkeypatch):
    g = gmod.Game()
    g.apply({"type": "message", "target": "all", "text": "Erste"})
    _uhr_springt(monkeypatch, -3600)
    g.apply({"type": "message", "target": "all", "text": "Zweite"})
    erste, zweite = g.messages[-2:]
    assert zweite["ts"] >= erste["ts"]   # sonst zeigt das Handy die zweite nie


def test_aufnahme_zaehlt_keine_stunde_dazu(tmp_path, monkeypatch):
    a = A.Aufnahmen(tmp_path)
    a.starten("audio/webm")
    _uhr_springt(monkeypatch, +3600)
    assert a.stueck(a.aktiv["name"], b"x" * 10)
    assert a.aktiv["dauerMs"] < 60000


def test_frische_sicherung_ueberlebt_zurueckgestellte_uhr(tmp_path):
    daten = {"roster": [], "notizen": {}}
    ordner = tmp_path / "sicherungen"
    for i in range(3):
        p = sicherung.auto_sichern({**daten, "n": i}, tmp_path, ordner, behalten=3)
        # Diese lagen „eine Stunde in der Zukunft" (Uhr danach zurückgestellt).
        t = time.time() + 3600 + i
        os.utime(p, (t, t))
    neu = sicherung.auto_sichern({**daten, "n": 99}, tmp_path, ordner, behalten=3)
    assert neu is not None and neu.exists()
    assert sicherung.auto_liste(ordner)[0]["name"] == neu.name


def test_kapsel_rahmen_in_spieluhr(monkeypatch):
    """Richtungs-Rahmen und Aufnahme müssen dieselbe Uhr haben - sonst liegen
    Hallo-Fenster und Sprecher-Richtung nach einem Uhr-Sprung daneben."""
    from server import richtung
    _uhr_springt(monkeypatch, -3600)
    assert abs(richtung._spieluhr_s() * 1000 - A.now_ms()) < 1000
