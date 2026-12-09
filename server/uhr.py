"""Spieluhr: Wanduhr beim Start + seither vergangene Zeit nach der monotonen Uhr.

Stellt Windows mitten im Abend die Uhr (Zeitabgleich nach dem Aufwachen,
falsch gestellte CMOS-Uhr), sprang ``time.time()`` mit: eine Stunde zurück,
und neue Meldungen waren „älter" als die zuletzt gesehene - Treffer-, Mimi-
und SL-Nachrichten kamen am Handy eine Stunde lang nicht mehr; eine Stunde
vor, und die laufende Zug-Uhr war sofort abgelaufen, die Aufnahme bekam eine
Stunde Ton dazugerechnet, die es nie gab (Extra-Prüfung 09.12.2026). Die
monotone Uhr springt nie und läuft auch im Ruhezustand weiter.
"""
from __future__ import annotations

import time

_ANKER = (time.time(), time.monotonic())


def jetzt_ms() -> int:
    wand, mono = _ANKER
    return int((wand + time.monotonic() - mono) * 1000)
