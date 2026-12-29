"""Nutzungs-Zähler: welche Funktionen an echten Abenden angefasst werden.

Nur lokal in ``data/nutzung.json`` (nichts geht nach außen, keine Namen, keine
Inhalte - nur Schlüssel wie „aktion:new_round" oder „klick:sl:btn-zonen" und
Zähler je Tag). Zweck: nach ein paar Spielabenden sehen, was keiner je
benutzt hat, und das gezielt ausblenden/entfernen (Kalle entscheidet).
Zählen darf NIEMALS das Spiel stören: alle Fehler werden geschluckt, Schreiben
passiert gebündelt (höchstens alle 30 s), sonst schriebe jeder Klick die Platte.
Auswerten: ``python werkzeuge/nutzung.py``.
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

_lock = threading.Lock()
_zaehler: dict[str, dict] = {}
_geladen_aus: Path | None = None
_zuletzt_gespeichert = 0.0
_MAX_SCHLUESSEL = 2000
_SCHLUESSEL_OK = re.compile(r"^[a-z]+:[a-z0-9_:.\-\s]{1,80}$", re.I)


def _pfad() -> Path:
    from .game import DATA_DIR   # lazy: Tests biegen DATA_DIR je Test um
    return DATA_DIR / "nutzung.json"


def _laden(p: Path) -> None:
    global _zaehler, _geladen_aus
    if _geladen_aus == p:
        return
    _geladen_aus = p
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        _zaehler = d if isinstance(d, dict) else {}
    except Exception:
        _zaehler = {}


def zaehle(schluessel, rolle: str = "") -> None:
    """Zählt einen Schlüssel hoch (heute, Rolle gm/player)."""
    global _zuletzt_gespeichert
    try:
        if not isinstance(schluessel, str) or not _SCHLUESSEL_OK.match(schluessel):
            return
        p = _pfad()
        heute = time.strftime("%Y-%m-%d")
        with _lock:
            _laden(p)
            e = _zaehler.get(schluessel)
            if e is None:
                if len(_zaehler) >= _MAX_SCHLUESSEL:
                    return
                e = _zaehler[schluessel] = {"n": 0, "tage": {}, "rollen": {}}
            e["n"] += 1
            e["tage"][heute] = e["tage"].get(heute, 0) + 1
            if rolle:
                e["rollen"][rolle] = e["rollen"].get(rolle, 0) + 1
            if time.monotonic() - _zuletzt_gespeichert > 30:
                _speichern(p)
    except Exception:
        pass


def _speichern(p: Path) -> None:
    global _zuletzt_gespeichert
    _zuletzt_gespeichert = time.monotonic()
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(_zaehler, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def speichern() -> None:
    """Beim Beenden/Tests: Rest wegschreiben."""
    try:
        with _lock:
            if _geladen_aus is not None:
                _speichern(_geladen_aus)
    except Exception:
        pass
