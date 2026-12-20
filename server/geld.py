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
# Fater sind einzelne Steine mit Herkunft (Vitrine) - jeder ist ein Eintrag in
# einer Liste, die mit jedem Stand ans Handy geht. Ohne eigene Grenze legte ein
# vertipptes „1000000" (oder eine handbearbeitete Datei) eine Million Steine
# an: der Server hing beim Bauen jedes Standes, ein Handy bekam zig MB
# (Nachtlauf 3, 20.12.2026). Ein Fater ist „eine Milliarde" wert - 999 reichen.
MAX_FATER = 999
MAX_FUNKEN = 10 ** 13             # 1.000 Schicksal; bleibt in JS eine genaue Zahl
MAX_VERLAUF = 200                 # Buchungen je Börse bzw. Kasse (älteste fallen raus)
MAX_WOFUER = 80
MUENZ_NAME_STANDARD = "Münzen"
KASSE_NAME = "Gruppenkasse"


def _ganz(x: Any, mn: int = 0, mx: int = MAX_BESTAND) -> Optional[int]:
    """Ganze Zahl in [mn, mx] oder None. bool zählt nicht (True wäre sonst 1)."""
    if isinstance(x, bool):
        return None
    try:
        n = int(x)
    except (TypeError, ValueError, OverflowError):   # OverflowError: „Infinity" im JSON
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
    s["fater"] = min(_ganz(roh.get("fater")) or 0, MAX_FATER)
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
    st, vl = stand(roh.get("stand")), verlauf(roh.get("verlauf"))
    return {"stand": st, "verlauf": vl, "steine": steine(roh.get("steine"), st["fater"], vl, KASSE_NAME)}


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
    anzahl = _ganz(a.get("anzahl"), 1, MAX_FATER if art == "fater" else MAX_BESTAND)
    if not anzahl:
        return None
    return art, anzahl


def wofuer(a: dict) -> str:
    return " ".join(str(a.get("wofuer") or "").split())[:MAX_WOFUER]


def geht(s: dict, art: str, n: int) -> bool:
    """Bleibt der Bestand nach ±n zwischen 0 und MAX_BESTAND? Ins Minus geht
    nichts: wer 2 Fater hat, kann nicht 3 bezahlen (sonst stimmt der Stand
    nicht mehr mit dem überein, was am Tisch liegt)."""
    return 0 <= bestand(s, art) + n <= (MAX_FATER if art == "fater" else MAX_BESTAND)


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


# --- Fater-Vitrine (Kalle 06.12.2026) ------------------------------------------
# Jeder Fater ist ein eigener Stein mit Herkunft: woher er kam (was der SL beim
# Geben unter „Woher?" schreibt), seit wann, von wem, und durch wessen Hände er
# ging. Der Stand zählt weiter nur die Zahl („fater") - die Steine liegen
# daneben in einer eigenen Liste, damit alles, was nur zählt (Verlauf, Wechseln,
# Logbuch, alte Sicherungen), unverändert weiterläuft. Die Liste wird beim
# Lesen immer auf genau so viele Steine gebracht, wie der Stand zählt.
MAX_HERKUNFT = 80
MAX_WEG = 12
# Texte, die die App selbst in den Verlauf schreibt - keine echte Herkunft.
_KEINE_HERKUNFT = ("Vom Spielleiter", "Aus der Gruppenkasse", "In die Gruppenkasse",
                   "Eingelegt", "Herausgenommen", "Eingesteckt", "Bezahlt")


def herkunft(roh: Any) -> str:
    t = " ".join(str(roh or "").split())[:MAX_HERKUNFT]
    return "" if t.startswith(_KEINE_HERKUNFT) else t


TOENE = 6   # Aderfarben der Steine (web/static/geld.js FATER_TOENE)


def neuer_stein(herk: str, von: str, bei: str, ton: int = 0) -> dict:
    return {"id": uuid.uuid4().hex[:10], "herkunft": herkunft(herk), "ts": int(time.time() * 1000),
            "von": (von or "")[:60], "weg": [bei[:60]] if bei else [], "ton": ton % TOENE}


def naechster_ton(liste: list) -> int:
    """Farbe für einen neuen Stein: die nach der des jüngsten - so glühen
    nebeneinanderliegende Steine verschieden (Zufall gab oft dreimal Gold)."""
    return (liste[-1]["ton"] + 1) % TOENE if liste else 0


def _stein(roh: Any) -> Optional[dict]:
    if not isinstance(roh, dict):
        return None
    sid = str(roh.get("id") or "")[:16]
    if not sid:
        return None
    ts = _ganz(roh.get("ts"), 0, 10 ** 14) or 0
    weg = [str(w)[:60] for w in roh.get("weg") or [] if isinstance(w, str) and w.strip()][-MAX_WEG:] \
        if isinstance(roh.get("weg"), list) else []
    return {"id": sid, "herkunft": herkunft(roh.get("herkunft")), "ts": ts,
            "von": str(roh.get("von") or "")[:60], "weg": weg, "ton": (_ganz(roh.get("ton"), 0, TOENE - 1) or 0)}


def steine(roh: Any, anzahl: int, verl: list, bei: str = "") -> list:
    """Steinliste bereinigen und auf ``anzahl`` bringen. Fehlen Steine (alter
    Stand von vor der Vitrine, Handbearbeitung), wird ihre Herkunft aus den
    Fater-Buchungen im Verlauf geholt - die neuesten zuerst, denn die älteren
    sind eher schon ausgegeben. Zu viele: die neuesten fallen weg."""
    aus, ids = [], set()
    for r in roh if isinstance(roh, list) else []:
        s = _stein(r)
        if s and s["id"] not in ids:
            ids.add(s["id"])
            aus.append(s)
    fehlt = anzahl - len(aus)
    if fehlt > 0:
        quellen = []
        for e in verl or []:
            if isinstance(e, dict) and e.get("art") == "fater" and (_ganz(e.get("n"), 1) or 0) > 0:
                quellen += [e] * min(int(e["n"]), anzahl)
        quellen = [{}] * max(0, fehlt - len(quellen)) + quellen[-fehlt:]
        nachgeholt = []
        for i, e in enumerate(quellen):
            s = neuer_stein(e.get("wofuer", ""), "Spielleiter" if e.get("vonId") == "sl" else e.get("von", ""), bei,
                            len(aus) + i)
            s["ts"] = _ganz(e.get("ts"), 0, 10 ** 14) or 0
            nachgeholt.append(s)
        aus = nachgeholt + aus
    aus.sort(key=lambda s: s["ts"])
    return aus[:max(0, anzahl)]


def steine_nehmen(liste: list, n: int, wahl: Any = None) -> list:
    """n Steine herausnehmen: erst die gewählten (IDs), dann die neuesten.
    Gibt die entnommenen zurück (Liste wird geändert)."""
    gewaehlt = [str(x) for x in wahl if isinstance(x, str)] if isinstance(wahl, list) else []
    raus = []
    for sid in gewaehlt:
        s = next((x for x in liste if x["id"] == sid), None)
        if s and len(raus) < n:
            liste.remove(s)
            raus.append(s)
    while len(raus) < n and liste:
        raus.append(liste.pop())
    return raus


def steine_da(liste: list, wahl: Any) -> bool:
    """Liegen die gewählten Steine (IDs) noch in dieser Börse/Kasse? Tippen
    zwei Handys denselben Stein in der Kasse fast gleichzeitig an, ist er beim
    zweiten schon weg - ``steine_nehmen`` griff dann still zum neuesten, und
    der Spieler hatte einen anderen Stein als den angetippten (Nachtlauf
    10.12.2026). Ohne Wahl gilt wie bisher: die neuesten."""
    ids = {s["id"] for s in liste}
    return all(x in ids for x in wahl if isinstance(x, str)) if isinstance(wahl, list) else True


def steine_ablegen(liste: list, neu: list, bei: str) -> None:
    """Steine in eine andere Börse/Kasse legen; der neue Halter kommt an den Weg."""
    for s in neu:
        if bei and (not s["weg"] or s["weg"][-1] != bei):
            s["weg"] = (s["weg"] + [bei[:60]])[-MAX_WEG:]
        liste.append(s)
    liste.sort(key=lambda s: s["ts"])
