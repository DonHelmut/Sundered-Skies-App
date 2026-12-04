"""Geldbörse je Charakter + Gruppenkasse (Kalle, 18.11.2026).

Die Währung im Himmel nach der Barriere:

- **Fater** – Seelenstein, unheimlich viel wert („eine Milliarde"). Sammelbar,
  wird nie umgerechnet.
- Lose (Scheine mit Teilwert) gab es bis 2.0.40 - Kalle 04.12.2026: „Hab
  Lose falsch verstanden, nimm Lose ganz raus." Alte Stände und Buchungen
  mit Losen werden beim Lesen still verworfen (sonst stünden Werte da, die
  man nirgends mehr bedienen kann).
- **Geld** in Stufen je 100 (Kalle 28.11.2026): 100 Funken = 1 Splitter,
  100 Splitter = 1 Dreher, 100 Dreher = 1 Schicksal (100 Schicksal = 1 Fater,
  aber der Stein bleibt ein Sammelstück). JEDE STUFE FÜR SICH: wer 3 Splitter
  hat, hat 3 Splitter - nichts wird von selbst zusammengelegt oder als
  Wechselgeld zerlegt (Kalle, gleicher Tag, Korrektur an der ersten Fassung,
  die alles als EINEN Betrag in Funken führte). Wechseln geht nur auf Wunsch
  (``wechseln``). Alte Stände mit „muenzen" (Betrag in Funken; die alten
  Münzen sind Funken) werden beim Lesen einmal in Stufen zerlegt - so, wie
  sie bis dahin angezeigt wurden.

Die App zählt, was jemand hat, und schreibt jede Buchung in einen Verlauf.

Hier nur reine Funktionen (prüfen, buchen, Verlauf). Wem was gehört und wer
was darf, entscheidet ``Game`` (game.py).
"""
from __future__ import annotations

import time
import uuid
from typing import Any, Optional

STUFEN = ("funken", "splitter", "dreher", "schicksal")   # klein -> groß, je 100
ARTEN = ("fater",) + STUFEN
MAX_BESTAND = 1_000_000_000       # je Sorte; schützt vor Tippfehlern ohne Ende
MAX_FUNKEN = 10 ** 13             # 1.000 Schicksal; bleibt in JS eine genaue Zahl
MAX_VERLAUF = 200                 # Buchungen je Börse bzw. Kasse (älteste fallen raus)
MAX_WOFUER = 80
MUENZ_NAME_STANDARD = "Münzen"


def _ganz(x: Any, mn: int = 0, mx: int = MAX_BESTAND) -> Optional[int]:
    """Ganze Zahl in [mn, mx] oder None. bool zählt nicht (True wäre sonst 1)."""
    if isinstance(x, bool):
        return None
    try:
        n = int(x)
    except (TypeError, ValueError):
        return None
    if isinstance(x, float) and x != n:
        return None
    return n if mn <= n <= mx else None


def leerer_stand() -> dict:
    return {"fater": 0, **{st: 0 for st in STUFEN}}


def zerlegen(funken: int) -> dict:
    """Betrag in Funken -> {stufe: anzahl}, größte Stufe zuerst gefüllt."""
    aus, rest = {}, max(0, int(funken))
    for i in range(len(STUFEN) - 1, -1, -1):
        w = 100 ** i
        aus[STUFEN[i]], rest = divmod(rest, w)
    return aus


def stand(roh: Any) -> dict:
    """Gespeicherten Stand bereinigen (Handbearbeitung, alte Sicherung …).
    Alte „lose" fallen weg (siehe oben)."""
    s = leerer_stand()
    if not isinstance(roh, dict):
        return s
    s["fater"] = _ganz(roh.get("fater")) or 0
    for st in STUFEN:
        s[st] = _ganz(roh.get(st)) or 0
    # Alter Stand (bis 2.0.29): ein Betrag in Funken. Einmal zerlegen.
    alt = _ganz(roh.get("muenzen"), 0, MAX_FUNKEN) or 0
    for st, n in zerlegen(alt).items():
        s[st] = min(MAX_BESTAND, s[st] + n)
    return s


def verlauf(roh: Any) -> list:
    if not isinstance(roh, list):
        return []
    aus = []
    for e in roh:
        # „muenzen" = alte Buchung in Funken, „wechsel" = Umtausch (beides nur
        # Anzeige). Alte Los-Buchungen („los") fallen hier mit raus.
        if not isinstance(e, dict) or e.get("art") not in ARTEN + ("muenzen", "wechsel") \
                or _ganz(e.get("n"), -MAX_FUNKEN, MAX_FUNKEN) in (None, 0):
            continue
        aus.append(e)
    return aus[-MAX_VERLAUF:]


def kasse(roh: Any) -> dict:
    """Gruppenkasse aus der Datei: {"stand": …, "verlauf": […]}."""
    roh = roh if isinstance(roh, dict) else {}
    return {"stand": stand(roh.get("stand")), "verlauf": verlauf(roh.get("verlauf"))}


def bestand(s: dict, art: str) -> int:
    return int(s[art])


def posten(a: dict) -> Optional[tuple[str, int]]:
    """(art, anzahl) aus einer Aktion – oder None, wenn unbrauchbar. Anzahl
    immer > 0; die Richtung sagt die Aktion selbst. „muenzen" (altes Handy)
    zählt als Funken; „los" (altes Handy) bucht nichts mehr."""
    art = a.get("art")
    if art == "muenzen":
        art = "funken"
    if art not in ARTEN:
        return None
    anzahl = _ganz(a.get("anzahl"), 1, MAX_BESTAND)
    if not anzahl:
        return None
    return art, anzahl


def wofuer(a: dict) -> str:
    return " ".join(str(a.get("wofuer") or "").split())[:MAX_WOFUER]


def geht(s: dict, art: str, n: int) -> bool:
    """Bleibt der Bestand nach ±n zwischen 0 und MAX_BESTAND? Ins Minus geht
    nichts: wer 2 Fater hat, kann nicht 3 bezahlen (sonst stimmt der Stand
    nicht mehr mit dem überein, was am Tisch liegt)."""
    return 0 <= bestand(s, art) + n <= MAX_BESTAND


def buchen(s: dict, liste: list, art: str, n: int,
           von: str, text: str, vonId: str = "") -> None:
    """±n verbuchen und in den Verlauf schreiben. Vorher ``geht`` prüfen."""
    s[art] += n
    liste.append({"id": uuid.uuid4().hex[:10], "ts": int(time.time() * 1000), "art": art, "n": n,
                  "von": (von or "")[:60], "vonId": vonId or "", "wofuer": text})
    del liste[:-MAX_VERLAUF]


def wechsel(a: dict) -> Optional[tuple[str, int, str, int, int]]:
    """Umtausch auf Wunsch: (von, gib, nach, bekomm, anzahl) oder None.
    ``anzahl`` zählt immer die GRÖSSERE Stufe: 1 Schicksal -> 100 Dreher wie
    100 Dreher -> 1 Schicksal heißt beides anzahl 1. Fater wechselt man
    nicht (Sammelstück)."""
    von, nach = a.get("von"), a.get("nach")
    if von not in STUFEN or nach not in STUFEN or von == nach:
        return None
    anzahl = _ganz(a.get("anzahl"), 1, MAX_BESTAND)
    if not anzahl:
        return None
    f = 100 ** abs(STUFEN.index(von) - STUFEN.index(nach))
    gib, bekomm = (anzahl, anzahl * f) if STUFEN.index(von) > STUFEN.index(nach) else (anzahl * f, anzahl)
    if gib > MAX_BESTAND or bekomm > MAX_BESTAND:
        return None
    return von, gib, nach, bekomm, anzahl


def wechseln(s: dict, liste: list, a: dict, von_name: str, vonId: str = "") -> bool:
    """Wechseln in EINEM Konto, alles oder nichts; eine Zeile im Verlauf."""
    w = wechsel(a)
    if w is None:
        return False
    von, gib, nach, bekomm, _ = w
    if not (geht(s, von, -gib) and geht(s, nach, bekomm)):
        return False
    s[von] -= gib
    s[nach] += bekomm
    liste.append({"id": uuid.uuid4().hex[:10], "ts": int(time.time() * 1000), "art": "wechsel",
                  "n": gib, "von": (von_name or "")[:60], "vonId": vonId or "", "wofuer": "Gewechselt",
                  "aus": von, "nach": nach, "bekommen": bekomm})
    del liste[:-MAX_VERLAUF]
    return True


def muenz_name(roh: Any) -> str:
    name = " ".join(str(roh or "").split())[:24]
    return name or MUENZ_NAME_STANDARD
