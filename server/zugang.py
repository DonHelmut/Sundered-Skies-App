"""Zugang von außen (eigene Domain per Cloudflare-Tunnel): ein geheimer,
gleichbleibender Einladungslink statt Passwort.

Warum: Hinter dem Tunnel kommt jede Anfrage als 127.0.0.1 an und könnte aus dem
offenen Internet stammen. Im Heim-WLAN war Schutz nie nötig (nur wer im WLAN ist,
kommt an den Server) - im Internet schon. Ein Konto-Login für fünf Spieler ist
zu viel Aufwand (Kalle 02.01.2027): Link einmal antippen, das Gerät bleibt
dauerhaft drin.

Reiner Zusatz: Ohne Tunnel-Anzeichen (Domain-Host, Cloudflare-Köpfe) prüft
nichts etwas - Heim-WLAN, SL-Fenster, Aufnahme und Updater laufen wie immer.

Der Link liegt NUR in data/zugang.json (nicht im Git), die Adresse ebenso
(das Repo ist öffentlich).
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import re
import secrets
import time
from http.cookies import SimpleCookie
from urllib.parse import parse_qsl, quote, urlencode, urlsplit

from starlette.datastructures import Headers

from . import diag
from .game import DATA_DIR

ZUGANG_DATEI = DATA_DIR / "zugang.json"
COOKIE = "ss_zugang"
COOKIE_SEKUNDEN = 365 * 24 * 3600
PARAM = "e"

# Nur solche Köpfe setzt der Tunnel (Cloudflare) - ein Handy im WLAN schickt
# sie nie. Reicht einer, gilt die Anfrage als „von außen".
_LOOPBACK = ("127.0.0.1", "::1")
_TUNNEL_KOEPFE = ("cf-ray", "cf-connecting-ip", "x-forwarded-for", "x-forwarded-host")

# Ohne Cookie erreichbar: reine Bilder/Schrift, damit „Kein Zutritt" hübsch ist
# und das Icon fürs Home-Bildschirm-Symbol geholt werden kann (Browser schicken
# dafür kein Cookie mit). Enthalten nichts Geheimes.
_OEFFENTLICH = {
    "/static/style.css", "/static/icon-64.png", "/static/icon-192.png",
    "/static/icon-512.png", "/static/icon.svg", "/static/apple-touch-icon.png",
    "/static/favicon-32.png", "/static/app.ico",
}
_OEFFENTLICH_PRAEFIX = ("/static/schrift/",)

_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{40,100}$")
_HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$")

_stand: dict | None = None
_letzte_meldung = 0.0


def _speichern(stand: dict) -> bool:
    try:
        ZUGANG_DATEI.parent.mkdir(parents=True, exist_ok=True)
        tmp = ZUGANG_DATEI.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(stand, ensure_ascii=False), encoding="utf-8")
        tmp.replace(ZUGANG_DATEI)
        return True
    except OSError as fehler:
        diag.log(f"ZUGANG: zugang.json nicht gespeichert: {fehler}")
        return False


def _laden() -> dict:
    """Liest nur. Angelegt wird die Datei erst, wenn jemand den Zugang wirklich
    benutzt - ohne Domain soll die App keine Spur davon haben."""
    global _stand
    if _stand is not None:
        return _stand
    try:
        daten = json.loads(ZUGANG_DATEI.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        daten = {}
    except OSError as fehler:
        # Datei kurz gesperrt (Virenscanner, OneDrive): NICHT als leer merken,
        # sonst würde gleich ein neuer Link gespeichert und alle Handys wären
        # draußen. Nur diese Anfrage bleibt zu, die nächste liest neu.
        diag.log(f"ZUGANG: zugang.json nicht lesbar: {fehler}")
        return {"token": secrets.token_urlsafe(32), "adresse": ""}
    # Kaputte Datei (Liste, falsche Typen) wie eine fehlende behandeln.
    if not isinstance(daten, dict):
        daten = {}
    token, adresse = daten.get("token"), daten.get("adresse")
    _stand = {
        "token": token if isinstance(token, str) and _TOKEN_RE.match(token) else "",
        "adresse": adresse if isinstance(adresse, str) and _HOST_RE.match(adresse) else "",
    }
    return _stand


def zuruecksetzen() -> None:
    """Nur für Tests: Speicher leeren, damit die Datei neu gelesen wird."""
    global _stand, _letzte_meldung
    _stand = None
    _letzte_meldung = 0.0


def adresse() -> str:
    return _laden()["adresse"]


def token() -> str:
    stand = _laden()
    if not stand["token"]:
        stand["token"] = secrets.token_urlsafe(32)
        _speichern(stand)
    return stand["token"]


def link() -> str:
    a = adresse()
    return f"https://{a}/?{PARAM}={token()}" if a else ""


def adresse_bereinigen(text) -> str | None:
    """„https://Pnp.Beispiel.de/x" -> „pnp.beispiel.de". Leer = Domain aus.
    None = ungültig."""
    if not isinstance(text, str):
        return None
    t = text.strip().lower()
    t = re.sub(r"^[a-z][a-z0-9+.-]*://", "", t)
    t = re.split(r"[/?#]", t, maxsplit=1)[0]
    t = t.rsplit(":", 1)[0] if re.search(r":\d+$", t) else t
    if not t:
        return ""
    return t if len(t) <= 253 and _HOST_RE.match(t) else None


def _aendern(**neu) -> bool:
    """Erst speichern, dann gelten lassen. Andersherum wäre ein gesperrter Link
    nach dem nächsten Neustart wieder gültig, wenn die Platte voll war."""
    global _stand
    stand = {**_laden(), **neu}
    if not _speichern(stand):
        return False
    _stand = stand
    return True


def adresse_setzen(text) -> str | None:
    """Bereinigte Adresse, None = ungültig. OSError = nicht gespeichert."""
    a = adresse_bereinigen(text)
    if a is None:
        return None
    if not _aendern(adresse=a):
        raise OSError("zugang.json")
    diag.log(f"ZUGANG: Adresse {'gesetzt' if a else 'entfernt'}")
    return a


def erneuern() -> str:
    """Neuer Link: der alte und alle gemerkten Geräte sind sofort ungültig."""
    if not _aendern(token=secrets.token_urlsafe(32)):
        raise OSError("zugang.json")
    diag.log("ZUGANG: neuer Einladungslink (alle Geräte müssen ihn neu öffnen)")
    return token()


def cookie_wert() -> str:
    """Das Gerät bekommt einen Abdruck, nicht den Link selbst."""
    return hmac.new(token().encode(), b"geraet", hashlib.sha256).hexdigest()


# --- Erkennen, woher die Anfrage kommt --------------------------------------

def host_von(kopf) -> str:
    try:
        return (urlsplit("//" + (kopf.get("host") or "").strip()).hostname or "").rstrip(".")
    except ValueError:
        return "?"                                # kaputter Host: gilt als fremd


def _host_ist_lokal(host: str) -> bool:
    if not host or "." not in host or host.endswith(".local"):
        return host != "?"                        # leer, localhost, Rechnername, ::1
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def ist_tunnel(kopf, client_ip: str | None = None) -> bool:
    """Kommt die Anfrage von außen? Drei unabhängige Anzeichen, eins reicht -
    fällt eines weg (Cloudflare ändert einen Kopf), halten die anderen zu:
    Köpfe von Cloudflare, der Name der Domain, oder „vom Laptop selbst, aber mit
    fremdem Namen" (genau so liefert der Tunnel ab; ein Handy im WLAN kommt nie
    von 127.0.0.1)."""
    if any(kopf.get(k) is not None for k in _TUNNEL_KOEPFE):
        return True
    host = host_von(kopf)
    a = adresse()
    if a and host == a:
        return True
    return client_ip in _LOOPBACK and not _host_ist_lokal(host)


def verbindung_von_aussen(verbindung) -> bool:
    """Dasselbe für Request/WebSocket."""
    client = getattr(verbindung, "client", None)
    return ist_tunnel(getattr(verbindung, "headers", None) or {}, client.host if client else None)


def _gleich(a: str, b: str) -> bool:
    # Als Bytes: compare_digest wirft bei Text mit Umlauten einen TypeError.
    return hmac.compare_digest(a.encode("utf-8", "replace"), b.encode("utf-8", "replace"))


def cookie_gueltig(cookie_kopf: str) -> bool:
    if not cookie_kopf:
        return False
    try:
        c = SimpleCookie()
        c.load(cookie_kopf)
        m = c.get(COOKIE)
    except Exception:  # noqa: BLE001 - kaputter Cookie-Kopf = kein Zugang
        return False
    return bool(m) and _gleich(m.value, cookie_wert())


def token_gueltig(probe: str) -> bool:
    return _gleich(probe, token())


def oeffentlich(pfad: str) -> bool:
    return pfad in _OEFFENTLICH or pfad.startswith(_OEFFENTLICH_PRAEFIX)


def _melden(text: str) -> None:
    """Höchstens einmal je Minute: Bots aus dem Netz sollen die Einträge vom
    Spielabend nicht aus dem (kleinen) Diagnose-Log spülen. Bewusst KEINE Sperre
    nach Fehlversuchen: der Link ist nicht zu erraten (256 Bit), am Tisch teilen
    sich aber alle Handys eine Absender-Adresse - ein alter Link würde alle
    aussperren."""
    global _letzte_meldung
    jetzt = time.monotonic()
    if _letzte_meldung and jetzt - _letzte_meldung < 60:
        return
    _letzte_meldung = jetzt
    diag.log(text)


KEIN_ZUTRITT_HTML = """<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<title>Sundered Skies</title>
<link rel="stylesheet" href="/static/style.css">
</head><body>
<div style="min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:32px;text-align:center">
<img src="/static/icon-192.png" width="88" height="88" alt="" style="border-radius:20px;opacity:.7">
<div style="font-size:26px;font-weight:700;letter-spacing:.02em">Kein Zutritt</div>
<div style="opacity:.7;font-size:17px">Link zur Runde fehlt.</div>
</div></body></html>
"""


class ZugangsWaechter:
    """Reine ASGI-Schicht (deckt HTTP UND WebSocket ab): Anfragen von außen
    kommen nur mit gültigem Link oder gemerktem Gerät durch. Alles andere
    bleibt unberührt."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        kopf = Headers(scope=scope)
        client = scope.get("client")
        if not ist_tunnel(kopf, client[0] if client else None):
            return await self.app(scope, receive, send)
        pfad = scope.get("path", "/")
        ist_http = scope["type"] == "http"

        # Der Link zuerst, auch bei schon gemerktem Gerät: er verschwindet so aus
        # der Adresszeile, und das Jahr beginnt von vorn.
        if ist_http and scope.get("method") == "GET":
            abfrage = parse_qsl(scope.get("query_string", b"").decode("latin-1"), keep_blank_values=True)
            probe = next((w for k, w in abfrage if k == PARAM), None)
            if probe is not None:
                if token_gueltig(probe):
                    rest = urlencode([(k, w) for k, w in abfrage if k != PARAM])
                    # quote: sonst könnte ein „/\fremd.de" im Pfad woandershin leiten.
                    ziel = "/" + quote(pfad.lstrip("/")) + ("?" + rest if rest else "")
                    return await self._antwort(send, 303, kopfzeilen={
                        "location": ziel,
                        "set-cookie": f"{COOKIE}={cookie_wert()}; Max-Age={COOKIE_SEKUNDEN}; "
                                      "Path=/; HttpOnly; Secure; SameSite=Lax"})
                _melden("ZUGANG: jemand kam mit einem falschen oder alten Link")

        if (ist_http and oeffentlich(pfad)) or cookie_gueltig(kopf.get("cookie", "")):
            return await self.app(scope, receive, send)
        if not ist_http:
            return await send({"type": "websocket.close", "code": 1008})
        if pfad.startswith(("/api/", "/uploads/")):
            return await self._antwort(send, 403, b'{"error":"kein_zutritt"}', "application/json")
        return await self._antwort(send, 403, KEIN_ZUTRITT_HTML.encode(), "text/html; charset=utf-8")

    @staticmethod
    async def _antwort(send, status: int, inhalt: bytes = b"", typ: str = "text/plain", kopfzeilen=None):
        kopf = {"content-type": typ, "cache-control": "no-store", "content-length": str(len(inhalt)),
                "referrer-policy": "no-referrer", **(kopfzeilen or {})}
        await send({"type": "http.response.start", "status": status,
                    "headers": [(k.encode(), v.encode("latin-1")) for k, v in kopf.items()]})
        await send({"type": "http.response.body", "body": inhalt})
