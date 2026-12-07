"""👥 Unser Schiff – das Luftschiff der Gruppe (Kalle, 04.12.2026).

Die Gruppe fliegt im Himmel nach der Barriere ein Steampunk-Luftschiff
(Zeppelin-Hülle mit Gondel, kein Segelschiff). Der SL stellt alles ein, die
Spieler sehen es im Reiter „Gruppe" nur an.

Felder genau nach Kalles Liste: Name, Art, Robustheit (+ Panzer), Tempo,
Proviant, Crew (von max.), Lagerplätze groß/klein, Schaden – wie viele Treffer
das Schiff aushält, trägt der SL selbst ein („haelt"). Traggas, Kohle und
Handling waren im ersten Entwurf und flogen raus („zu kompliziert").
Dazu die vier Teile aus dem Bauplan-Entwurf (Hülle, Gondel, Antrieb,
Steuer), je heil/beschädigt/zerstört.

Schaden läuft von 0 bis haelt + 1: haelt + 1 heißt Wrack (wie bei den
Fahrzeugen in SWADE: drei Wunden, danach Wrack).

Hier nur reine Funktionen (prüfen, ändern). Speichern macht ``Game``.
"""
from __future__ import annotations

from typing import Any, Optional

TEILE = ("huelle", "gondel", "antrieb", "steuer")
TEIL_ZUSTAENDE = ("heil", "beschaedigt", "zerstoert")
HAELT_MAX = 10
# Feld -> (kleinster, größter Wert, Standard). Obergrenzen nur gegen Tippfehler
# ohne Ende (ein „+" mit hängender Taste).
ZAHLEN = {
    "robustheit": (0, 99, 0),
    "panzer": (0, 99, 0),
    "tempo": (0, 9999, 0),
    "proviant": (0, 9999, 0),
    "crew": (0, 9999, 0),
    "crewMax": (0, 9999, 0),
    "lagerGross": (0, 999, 0),
    "lagerKlein": (0, 999, 0),
    "haelt": (1, HAELT_MAX, 3),
}
TEXTE = {"name": 40, "art": 60}


def _ganz(x: Any) -> Optional[int]:
    """Ganze Zahl oder None. bool zählt nicht (True wäre sonst 1)."""
    if isinstance(x, bool):
        return None
    try:
        n = int(x)
    except (TypeError, ValueError, OverflowError):   # OverflowError: „Infinity" im JSON
        return None
    if isinstance(x, float) and x != n:
        return None
    return n


def _klemmen(n: int, mn: int, mx: int) -> int:
    return max(mn, min(mx, n))


def bild_gueltig(url: Any) -> bool:
    return isinstance(url, str) and url.startswith("/uploads/") and len(url) < 200


def leer() -> dict:
    s: dict = {k: std for k, (_mn, _mx, std) in ZAHLEN.items()}
    s.update({k: "" for k in TEXTE})
    s["bild"] = None
    s["schaden"] = 0
    s["teile"] = {t: "heil" for t in TEILE}
    return s


def sauber(roh: Any) -> dict:
    """Gespeicherten oder importierten Stand prüfen; Unbrauchbares -> Standard."""
    s = leer()
    if not isinstance(roh, dict):
        return s
    for k, (mn, mx, _std) in ZAHLEN.items():
        n = _ganz(roh.get(k))
        if n is not None:
            s[k] = _klemmen(n, mn, mx)
    for k, laenge in TEXTE.items():
        if isinstance(roh.get(k), str):
            s[k] = " ".join(roh[k].split())[:laenge]
    if bild_gueltig(roh.get("bild")):
        s["bild"] = roh["bild"]
    n = _ganz(roh.get("schaden"))
    if n is not None:
        s["schaden"] = _klemmen(n, 0, s["haelt"] + 1)
    teile = roh.get("teile")
    if isinstance(teile, dict):
        for t in TEILE:
            if teile.get(t) in TEIL_ZUSTAENDE:
                s["teile"][t] = teile[t]
    return s


def aendern(alt: dict, a: dict) -> Optional[dict]:
    """SL-Aktion ``{"type": "schiff", ...}`` anwenden. Gibt den neuen Stand
    zurück, oder None, wenn sich nichts ändert.

    - ``werte``: Felder setzen (Teilmenge, wird wie beim Laden geprüft)
    - ``plus`` + ``feld``: Zahl um plus ändern (−/+ am SL-Laptop)
    - ``teil`` + ``zustand``: ein Teil setzen
    - ``bild``: Bild-URL oder None
    """
    neu = sauber(alt)
    werte = a.get("werte")
    if isinstance(werte, dict):
        roh = dict(neu)
        roh.update({k: v for k, v in werte.items() if k not in ("teile", "bild")})
        neu = sauber(roh)
    feld, plus = a.get("feld"), _ganz(a.get("plus"))
    # isinstance zuerst: eine Liste/ein Objekt als Feld warf sonst beim
    # Nachschlagen im Set „unhashable type" (Nachttest 07.12.2026).
    if plus is not None and isinstance(feld, str) and (feld in ZAHLEN or feld == "schaden"):
        neu[feld] = neu[feld] + plus
        neu = sauber(neu)
    if a.get("teil") in TEILE and a.get("zustand") in TEIL_ZUSTAENDE:
        neu["teile"][a["teil"]] = a["zustand"]
    if "bild" in a:
        neu["bild"] = a["bild"] if bild_gueltig(a["bild"]) else None
    return None if neu == sauber(alt) else neu
