"""🗺 Himmelskarte – die Reiseroute der Gruppe (Kalle, 06.12.2026).

Die Gruppe reist im Himmel nach der Barriere von Insel zu Insel. Die Karte
zeigt die Orte, an denen sie war, verbunden durch die Route, und das
Luftschiff am letzten Halt. Ein Ort auf der Karte IST eine 👥 Gruppen-Notiz
mit Thema „Orte" (Steckbrief seit PR #84) – die Karte merkt sich nur, wo die
Insel liegt und in welcher Reihenfolge die Gruppe dort war. So steht alles,
was man über einen Ort weiß, an genau einer Stelle; antippen auf der Karte
zeigt den Steckbrief.

Gespeichert: ``{"orte": {notiz_id: [x, y]}, "route": [notiz_id, …]}``.
x/y in Einheiten der Kartenzeichnung (BREITE × HOEHE, wie das SVG am Handy).
Den Weg bestimmt der SL („Weiterreisen nach …"), Spieler sehen nur.

Hier nur reine Funktionen (prüfen, ändern). Speichern macht ``Game``.
"""
from __future__ import annotations

import math
from typing import Any, Optional

BREITE, HOEHE = 360, 470
# Inseln brauchen Platz für Fels und Namen darunter: nicht ganz an den Rand.
RAND_X, RAND_OBEN, RAND_UNTEN = 34, 60, 70
START = (46, 432)          # Wo die Route an der Barriere beginnt (links unten)
MAX_ORTE = 120
MAX_ROUTE = 300
ABSTAND = 118               # So weit liegt ein neuer Ort vom letzten Halt
MIN_ABSTAND = 82            # Näher sollen sich zwei Inseln nicht kommen


def leer() -> dict:
    return {"orte": {}, "route": []}


def _id(x: Any) -> Optional[str]:
    return x[:40] if isinstance(x, str) and x.strip() else None


def _zahl(x: Any) -> Optional[float]:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        return None
    return float(x)


def _klemmen(x: float, y: float) -> list:
    return [round(max(RAND_X, min(BREITE - RAND_X, x))), round(max(RAND_OBEN, min(HOEHE - RAND_UNTEN, y)))]


def sauber(roh: Any) -> dict:
    """Gespeicherten oder importierten Stand prüfen; Unbrauchbares fliegt raus."""
    k = leer()
    if not isinstance(roh, dict):
        return k
    orte = roh.get("orte")
    if isinstance(orte, dict):
        for nid, pos in list(orte.items())[:MAX_ORTE]:
            nid = _id(nid)
            if nid and isinstance(pos, (list, tuple)) and len(pos) == 2:
                x, y = _zahl(pos[0]), _zahl(pos[1])
                if x is not None and y is not None:
                    k["orte"][nid] = _klemmen(x, y)
    route = roh.get("route")
    if isinstance(route, list):
        for nid in route:
            nid = _id(nid)
            # Zweimal hintereinander derselbe Ort ist kein Halt.
            if nid and (not k["route"] or k["route"][-1] != nid):
                k["route"].append(nid)
        k["route"] = k["route"][-MAX_ROUTE:]
    return k


def freier_platz(k: dict) -> list:
    """Wohin ein Ort ohne Platz kommt: ein Stück weiter vom letzten Halt aus,
    möglichst nach oben (die Route wächst von der Barriere unten nach oben)
    und nicht auf eine andere Insel. Der SL kann ihn danach verschieben – aber
    er muss nicht: „Weiterreisen" allein ergibt schon eine brauchbare Karte."""
    belegt = list(k["orte"].values())
    letzter = k["orte"].get(k["route"][-1]) if k["route"] else None
    vx, vy = letzter if letzter else START
    bester, beste_luft = None, -1.0
    # Schräg nach oben zur Kartenmitte hin, dann gerade hoch, dann die andere
    # Seite, zuletzt seitlich/unten. Immer gerade hoch füllte nur einen
    # schmalen Streifen am linken Rand (die Barriere liegt links unten).
    zur_mitte = 1 if vx < BREITE / 2 else -1
    for grad in (40 * zur_mitte, 0, -40 * zur_mitte, 75 * zur_mitte, -75 * zur_mitte,
                 110 * zur_mitte, -110 * zur_mitte, 145, -145, 180):
        for weit in (1.0, 0.8, 1.3):
            a = math.radians(grad)
            x, y = _klemmen(vx + math.sin(a) * ABSTAND * weit, vy - math.cos(a) * ABSTAND * weit)
            luft = min((math.dist((x, y), p) for p in belegt), default=1e9)
            if luft >= MIN_ABSTAND:
                return [x, y]
            if luft > beste_luft:
                bester, beste_luft = [x, y], luft
    return bester or _klemmen(vx, vy - ABSTAND)


def aendern(alt: dict, a: dict, gibt_es) -> Optional[dict]:
    """SL-Aktion ``{"type": "karte", "op": …}`` anwenden. ``gibt_es(id)`` sagt,
    ob es die Orte-Notiz (noch) gibt. Gibt den neuen Stand zurück, oder None,
    wenn sich nichts ändert.

    - ``reisen`` + ``id``: neuer Halt am Ende der Route (bekommt einen Platz,
      falls der Ort noch keinen hat)
    - ``zurueck``: letzten Halt wieder weg (verreist)
    - ``setzen`` + ``id`` + ``x``/``y``: Insel verschieben bzw. auf die Karte
      legen (ohne x/y: freier Platz)
    - ``weg`` + ``id``: Ort ganz von der Karte (Platz und alle Halte)
    """
    k = sauber(alt)
    op, nid = a.get("op"), _id(a.get("id"))
    if op == "reisen":
        if not nid or not gibt_es(nid) or (k["route"] and k["route"][-1] == nid):
            return None
        if nid not in k["orte"]:
            if len(k["orte"]) >= MAX_ORTE:
                return None
            k["orte"][nid] = freier_platz(k)
        k["route"].append(nid)
        k["route"] = k["route"][-MAX_ROUTE:]
    elif op == "zurueck":
        if not k["route"]:
            return None
        k["route"].pop()
    elif op == "setzen":
        x, y = _zahl(a.get("x")), _zahl(a.get("y"))
        if not nid or not gibt_es(nid):
            return None
        if nid not in k["orte"] and len(k["orte"]) >= MAX_ORTE:
            return None
        if x is None or y is None:
            # „＋ Auf die Karte" ohne Ziehen: freier Platz neben dem letzten Halt.
            if nid in k["orte"]:
                return None
            k["orte"][nid] = freier_platz(k)
        else:
            k["orte"][nid] = _klemmen(x, y)
    elif op == "weg":
        if not nid:
            return None
        k["orte"].pop(nid, None)
        k = sauber({"orte": k["orte"], "route": [r for r in k["route"] if r != nid]})
    else:
        return None
    return None if k == sauber(alt) else k
