"""Jeder Regelsatz steht nur in regeltexte.js (Regelprüfung 29.12.2026:
„Wilder Angriff" stand zweimal mit verschiedenen Regeln in der App)."""
import re
from pathlib import Path

STATIC = Path(__file__).parent.parent / "web" / "static"


def _lies(name):
    return (STATIC / name).read_text(encoding="utf-8")


def test_jeder_schluessel_wird_benutzt_und_existiert():
    alle = set(re.findall(r"^  (\w+): \{ quelle: ", _lies("regeltexte.js"), re.M))
    regeln, bogen = _lies("regeln.js"), _lies("bogen.js")
    liste = regeln[regeln.index("const REGEL_ABSCHNITTE"):regeln.index("function regelnOeffnen")]
    spick = {k for block in re.findall(r"\[((?:\"\w+\"(?:, )?)+)\]\]", liste) for k in re.findall(r"\w+", block)}
    im_bogen = {k for block in re.findall(r"regelPunkte\(([^)]*)\)", bogen) for k in re.findall(r"\w+", block)}
    assert spick == alle
    assert im_bogen and im_bogen <= alle


def test_regelsaetze_nicht_doppelt():
    for name in ("regeln.js", "bogen.js"):
        for wort in ("Wilder Angriff:", "Mehrere gegen einen", "Wunden wegstecken:", "−2 Parade"):
            zeilen = [z for z in _lies(name).splitlines() if wort in z and not z.strip().startswith("//")]
            assert not zeilen, (name, zeilen)
