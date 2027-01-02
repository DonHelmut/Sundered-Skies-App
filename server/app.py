"""FastAPI-Server: statische Auslieferung, WebSocket-Sync, Bild-Upload.

Rollen-Erkennung ohne Login: Nur Anfragen vom Laptop selbst (Loopback,
127.0.0.1/::1) gelten als Spielleiter. Handys verbinden sich über die
LAN-IP und sind damit automatisch Spieler – sie können nicht SL werden.
"""

from __future__ import annotations

import asyncio
import copy
import hashlib
import io
from contextlib import asynccontextmanager
from collections import OrderedDict
import json
import math
import os
import re
import threading
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

import qrcode
from fastapi import FastAPI, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .game import Game, UPLOAD_DIR, DATA_DIR, TALENTS
from .paths import RESOURCE_DIR, BASE_DIR, HOSTNAME, APP_VERSION, local_ip, all_lan_ips, active_port
from . import diag
from . import nutzung
from . import uhr
from . import winnet
from . import sicherung
from . import kampf_import
from . import update
from . import zugang
from .aufnahme import Aufnahmen, MAX_TRANSKRIPT
from .sprache import Sprache
from .namen import namen_aus_spiel, prompt_begriffe

WEB_DIR = RESOURCE_DIR / "web"
SICHERUNG_DIR = DATA_DIR / "sicherungen"   # automatische Sicherungen (stündlich)
update.STAND_DATEI = DATA_DIR / "update-stand.json"   # Ladebalken beim Update
LOCAL_IP = local_ip()


# Vom IP-Waechter gesetzt: Adressen haben sich im laufenden Betrieb geaendert.
ADRESSWECHSEL: dict = {"passiert": False, "ips": []}
# Warnungen vom Start (OneDrive, schreibgeschützter Ordner …). Standen früher
# nur im schwarzen Fenster - das gibt es seit 2.0.6 nicht mehr, also zeigt sie
# die SL-Ansicht (run.py füllt die Liste).
START_HINWEISE: list[str] = []


def adresse_gewechselt(neue_ips: list[str]) -> None:
    ADRESSWECHSEL["passiert"] = True
    ADRESSWECHSEL["ips"] = list(neue_ips)


def join_url() -> str:
    """Beitritts-URL – immer frisch (IP UND Port koennen sich geaendert haben)."""
    return f"http://{LOCAL_IP}:{active_port()}/"

async def _stille_verbindungen_pruefen() -> None:
    """Haelt den Online-Status an den TATSAECHLICHEN Lebenszeichen fest.

    Ein gekapptes Handy merkt die Gegenseite sonst erst nach 30-40 s (TCP/Ping).
    So lange galt der Charakter als 'wird gerade gespielt' - wer das Geraet
    wechselt oder den Speicher geleert hat, kam nicht wieder rein. Das Handy
    schickt alle 4 s ein Lebenszeichen, 15 s Stille sind also eindeutig.

    WICHTIG in beide Richtungen: ein Handy mit dunklem Bildschirm drosselt
    seine Zeitgeber und faellt kurz unter die Grenze. Meldet es sich danach
    auf DERSELBEN Verbindung zurueck, muss es auch wieder als online gelten -
    sonst bliebe es fuer den Rest des Abends faelschlich 'offline' und jemand
    anderes koennte sich seinen Charakter nehmen."""
    while True:
        await asyncio.sleep(5)
        try:
            jetzt = time.monotonic()
            geaendert = False
            # Pro SPIELER die frischeste Leitung zaehlen: nach einem Neuverbinden
            # haengt die alte, tote Leitung oft noch eine Weile mit derselben ID
            # da. Einzeln betrachtet kippte der Status sonst alle 5 s hin und her.
            letzte: dict = {}
            for meta in list(hub.sockets.values()):
                pid = meta.get("playerId")
                if pid:
                    letzte[pid] = max(letzte.get(pid, 0), meta.get("letzte", jetzt))
            for pid, zuletzt in letzte.items():
                stille = jetzt - zuletzt
                lebt = stille <= 15
                p = next((x for x in game.players if x["id"] == pid), None)
                if not p or bool(p.get("connected")) == lebt:
                    continue
                p["connected"] = lebt
                geaendert = True
                diag.log(f"{'ZURUECK' if lebt else 'STILL'}: {p.get('name', '?')} "
                         f"(seit {stille:.0f} s ohne Lebenszeichen) -> "
                         f"{'wieder online' if lebt else 'gilt als offline'}")
            if geaendert:
                await hub.broadcast_state()
        except Exception:
            pass


SICHERUNG_ERSTE = 60          # s nach dem Start (der Start selbst soll flott sein)
SICHERUNG_ABSTAND = 3600     # dann etwa stündlich


async def _auto_sicherung() -> None:
    """Still im Hintergrund sichern (siehe sicherung.auto_sichern). Darf das
    Spiel nie aufhalten: Zip bauen läuft neben dem Event-Loop."""
    await asyncio.sleep(SICHERUNG_ERSTE)
    while True:
        try:
            # Kopie HIER im Event-Loop ziehen: export_data verweist auf die
            # lebenden Listen. Der Nebenfaden packte sonst, während ein Handy
            # gerade Notizen oder Bogen speichert - halbe Stände in der Zip
            # oder „dictionary changed size during iteration" (Prüfung 05.11.).
            daten = copy.deepcopy(_sicherung_daten())
            pfad = await asyncio.get_event_loop().run_in_executor(
                None, sicherung.auto_sichern, daten, UPLOAD_DIR, SICHERUNG_DIR)
            if pfad:
                diag.log(f"AUTO-SICHERUNG: {pfad.name}")
        except Exception as e:  # noqa: BLE001
            diag.log(f"AUTO-SICHERUNG fehlgeschlagen: {e!r}")
        await asyncio.sleep(SICHERUNG_ABSTAND)


def _schleifen_fehler(loop, kontext: dict) -> None:
    """Windows (Proactor-Schleife) meldet ein Handy, das die Verbindung hart
    kappt (Browser zu, WLAN weg), als „Exception in callback
    _call_connection_lost … ConnectionResetError [WinError 10054]" mit
    Traceback – harmlos, aber es füllt das Log und ließ Browser-Tests, die das
    Log auf „Traceback" prüfen, auf Windows zufällig rot werden (CI 14.12.).
    Alles andere geht wie gewohnt an den Standard-Melder."""
    if isinstance(kontext.get("exception"), ConnectionResetError):
        return
    loop.default_exception_handler(kontext)


@asynccontextmanager
async def _lebenszyklus(_app: FastAPI):
    """Beweist im Log, dass der Server wirklich lauscht - nicht nur gestartet
    wurde. Fehlt diese Zeile, ist er unterwegs haengen geblieben."""
    asyncio.get_running_loop().set_exception_handler(_schleifen_fehler)
    diag.log(f"SERVER BEREIT auf Port {active_port()} - wartet auf Verbindungen")
    wache = asyncio.create_task(_stille_verbindungen_pruefen())
    sichern = asyncio.create_task(_auto_sicherung())
    # Eigener Thread: der erste sherpa-Import dauert eine halbe Sekunde.
    def _sprache_beim_start() -> None:
        sprache.genauer_nachholen()
        sprache.unterbrochene_nachholen()
    threading.Thread(target=_sprache_beim_start, daemon=True, name="genauer").start()
    # Ebenso: nachsehen, was der Sitzplatz-Erkennung fehlt (Geräte abfragen dauert).
    threading.Thread(target=sprache.richtung_pruefen, daemon=True, name="sitzplatz").start()
    yield
    wache.cancel()
    sichern.cancel()
    nutzung.speichern()
    diag.log("SERVER BEENDET")


app = FastAPI(lifespan=_lebenszyklus)
# Von außen (Domain/Tunnel) nur mit Einladungslink; im Heim-WLAN prüft sie nichts.
app.add_middleware(zugang.ZugangsWaechter)
game = Game()


@app.middleware("http")
async def no_cache_for_assets(request: Request, call_next):
    """App-Dateien immer neu validieren, damit Updates sofort ankommen.
    Hochgeladene Bilder (/uploads) dürfen normal gecacht werden."""
    resp = await call_next(request)
    path = request.url.path
    if (path.startswith("/static") or path.startswith("/api") or path == "/qr.png"
            or path in ("/", "/tv") or path.endswith(".html")):
        resp.headers["Cache-Control"] = "no-cache"
    # Nur die SEITEN-Aufrufe loggen (nicht jede Asset-Datei): so sieht man, ob die
    # Anfrage eines Geräts überhaupt ankommt. Fehlt sie -> Firewall/Netz blockt.
    if path in ("/", "/tv"):
        ip = getattr(getattr(request, "client", None), "host", "?")
        diag.log(f"SEITE '{path}' geladen von ip={ip} (status {resp.status_code})")
    return resp


def _port_von(request: Request) -> int:
    """Der Port, über den die Anfrage WIRKLICH kam. Wird der Server nicht über
    server.run gestartet (z. B. Testserver direkt mit uvicorn auf 8765), kennt
    active_port() nur den Wunsch-Port 8000 - QR-Code und Adresse zeigten dann
    ins Leere."""
    return request.url.port or active_port()


@app.get("/api/info")
async def api_info(request: Request):
    """Beitritts-Info (IP/URL) – bei JEDEM Aufruf frisch, damit ein WLAN-Wechsel
    ohne Neustart auffällt. Liefert ALLE Kandidaten-IPs (falls eine nicht geht)."""
    port = _port_von(request)
    ips = all_lan_ips()
    primary = ips[0] if ips else LOCAL_IP
    # netsh startet einen Prozess - nicht im Event-Loop warten (kurz gepuffert).
    wlan = await asyncio.get_event_loop().run_in_executor(None, winnet.wlan_info)
    return JSONResponse({
        "ip": primary, "port": port,
        "url": f"http://{primary}:{port}/",
        "ips": ips,
        "urls": [f"http://{ip}:{port}/" for ip in ips],
        "prettyUrl": f"http://{HOSTNAME}.local:{port}/",
        "version": APP_VERSION,
        "networkPublic": winnet.is_public(),   # True = WLAN „öffentlich" (Firewall blockt)
        "isWindows": os.name == "nt",
        "isAdmin": winnet.ist_admin(),          # ohne Adminrechte keine Firewall-Regel
        "firewallRuleActive": winnet.rule_active(),
        "addressChanged": ADRESSWECHSEL["passiert"],
        "wlan": wlan,   # Netz, Band, Wi-Fi-Standard des Laptops (None = kein WLAN)
        # Nur für den SL-Laptop - die Handys geht der Ordner des Laptops nichts an.
        "startHinweise": START_HINWEISE if _is_loopback(request) else [],
    }, headers={
        # Handys pruefen bei Verbindungsverlust ALLE bekannten Adressen des
        # Servers durch (siehe adressFallback in app.js). Dieser Test laeuft
        # ueber eine andere Herkunft - ohne diesen Kopf blockt der Browser ihn.
        "Access-Control-Allow-Origin": "*",
    })


@app.get("/static/manifest.json")
async def manifest(request: Request):
    """Über die Domain trägt das Symbol den Einladungslink in seiner Startadresse:
    am iPhone hat das Home-Symbol eigenen Speicher und kennt das Cookie aus Safari
    nicht. Ohne Tunnel die Datei unverändert."""
    pfad = WEB_DIR / "static" / "manifest.json"
    if not zugang.verbindung_von_aussen(request):
        return FileResponse(pfad)
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    # Nur für Apple (iPad meldet sich als Mac): Android teilt das Cookie mit Chrome,
    # und Chrome schickt die Startadresse zum Bauen der App an Google.
    if re.search(r"iPhone|iPad|iPod|Macintosh", request.headers.get("user-agent", "")):
        daten["id"] = "/"       # gleiche App, auch wenn der Link später wechselt
        daten["start_url"] = f"/?{zugang.PARAM}={zugang.token()}"
    return Response(content=json.dumps(daten, ensure_ascii=False),
                    media_type="application/manifest+json", headers={"Cache-Control": "no-store"})


def _zugang_auskunft() -> dict:
    return {"adresse": zugang.adresse(), "link": zugang.link() or None}


@app.get("/api/zugang")
async def zugang_auskunft(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse(_zugang_auskunft(), headers={"Cache-Control": "no-store"})


@app.post("/api/zugang/adresse")
async def zugang_adresse(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        daten = await request.json()
    except ValueError:
        return JSONResponse({"error": "bad_json"}, status_code=400)
    try:
        neu = zugang.adresse_setzen(daten.get("adresse") if isinstance(daten, dict) else None)
    except OSError:
        return JSONResponse({"error": "Konnte nicht gespeichert werden."}, status_code=507)
    if neu is None:
        return JSONResponse({"error": "Das ist keine gültige Adresse."}, status_code=400)
    return JSONResponse(_zugang_auskunft())


@app.post("/api/zugang/erneuern")
async def zugang_erneuern(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        zugang.erneuern()
    except OSError:
        return JSONResponse({"error": "Konnte nicht gespeichert werden."}, status_code=507)
    # Offene Leitungen prüfen den Link nicht noch einmal - wer draußen sein soll,
    # bliebe sonst bis zum nächsten Aussetzer drin.
    async with hub.lock:
        offen = [ws for ws in hub.sockets if zugang.verbindung_von_aussen(ws)]
    await asyncio.gather(*(_leise_schliessen(ws) for ws in offen))
    return JSONResponse(_zugang_auskunft())


@app.get("/api/zugang/qr.png")
async def zugang_qr(request: Request):
    """QR-Code des Einladungslinks - nur am Laptop, der Link ist geheim."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    adresse_link = zugang.link()
    if not adresse_link:
        return Response(status_code=404)
    buf = io.BytesIO()
    qrcode.make(adresse_link).save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/api/update")
async def update_auskunft(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse({**update.auskunft(BASE_DIR), "aufnahme": bool(aufnahmen.aktiv)})


@app.get("/api/update/fortschritt")
async def update_fortschritt(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse(update.fortschritt(), headers={"Cache-Control": "no-store"})


@app.post("/api/update/start")
async def update_start(request: Request):
    """Startet Aktualisieren.exe - sie beendet die App gleich darauf. Vorher
    sichern: der Spielstand liegt zwar ohnehin auf der Platte, aber ein Update
    ist genau der Moment, in dem man eine frische Sicherung haben will."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    if aufnahmen.aktiv and (aufnahmen.pausiert or aufnahmen._letztes_stueck > uhr.jetzt_ms() - 180000):
        return JSONResponse({"error": "Erst die Aufnahme beenden – das Update startet die App neu."}, status_code=409)
    if not update.verfuegbar():
        return JSONResponse({"error": "Du hast schon die neueste Version."}, status_code=409)
    try:
        sicherung.auto_sichern(_sicherung_daten(), UPLOAD_DIR, SICHERUNG_DIR)
    except Exception as fehler:  # noqa: BLE001 - Sicherung darf das Update nicht verhindern
        diag.log(f"Sicherung vor dem Update ging nicht: {fehler}")
    if not update.starten(BASE_DIR):
        return JSONResponse({"error": "Aktualisieren.exe fehlt im App-Ordner."}, status_code=409)
    diag.log(f"UPDATE gestartet: {APP_VERSION} -> {update.stand['neu']}")
    return JSONResponse({"ok": True})


@app.get("/qr.png")
async def qr_png(request: Request):
    """QR-Code zur Beitritts-URL – bei jedem Aufruf frisch aus der AKTUELLEN
    LAN-IP (überlebt so einen WLAN-Wechsel ohne Neustart)."""
    ips = all_lan_ips()
    url = f"http://{ips[0]}:{_port_von(request)}/" if ips else join_url()
    buf = io.BytesIO()
    qrcode.make(url).save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


_LOKAL = ("127.0.0.1", "::1", "localhost")


def _sicherung_daten() -> dict:
    """Alles für die Sicherung: was das Spiel dauerhaft hält, plus die
    gemerkten Stimmen (liegen bei den Aufnahmen, sind aber klein und kosten
    sonst nach einem Laptop-Umzug wieder einen Abend Anmelden)."""
    daten = game.export_data()
    profile = aufnahmen.stimmprofile()
    if profile:
        daten = {**daten, "stimmprofile": profile}
    return daten


def _sicherung_einspielen(data) -> dict:
    if not isinstance(data, dict):
        return {"ok": False, "fehler": "Unbekanntes Format."}
    bericht = game.import_data(data)
    n = aufnahmen.stimmprofile_einspielen(data.get("stimmprofile"))
    if n:
        bericht.setdefault("uebernommen", {})["Gemerkte Stimmen"] = n
        bericht["ok"] = True
        bericht["fehler"] = None
    return bericht


def _is_loopback(request_or_ws) -> bool:
    client = getattr(request_or_ws, "client", None)
    host = client.host if client else None
    if host not in _LOKAL:
        return False
    # Kommt die Anfrage zwar vom Laptop, aber aus einer FREMDEN Webseite (der
    # Browser setzt dann Origin auf deren Adresse), ist das nicht der SL: jede
    # Seite, die der SL nebenbei offen hat, hätte sonst per Formular oder
    # WebSocket an localhost:8000 Sicherungen einspielen, Aufnahmen löschen
    # oder den Kampf steuern können (Prüfung 05.11.2026). Eigene Seiten
    # schicken localhost/127.0.0.1 oder gar keinen Origin.
    kopf = getattr(request_or_ws, "headers", None) or {}
    # Auch der Host-Name muss der Laptop selbst sein. Sonst reicht ein Trick
    # (DNS-Rebinding): eine fremde Seite lässt ihren eigenen Namen kurz darauf
    # auf 127.0.0.1 zeigen - ihre Abrufe kommen dann „vom Laptop" und OHNE
    # Origin (gleiche Herkunft). So ließen sich Sicherung und Aufnahmen lesen
    # (Durchleuchtung 10.11.2026). Ohne Host-Kopf (alte Werkzeuge) wie bisher.
    # Durch den Tunnel kommt JEDE Anfrage als 127.0.0.1 an. Auch mit Host-Kopf
    # der Domain ist das nie der SL - nur der Laptop selbst über localhost.
    if zugang.ist_tunnel(kopf, host):
        return False
    host = kopf.get("host")
    if host:
        try:
            if urlsplit("//" + host).hostname not in _LOKAL:
                return False
        except ValueError:
            return False
    origin = kopf.get("origin")
    if origin:
        try:
            herkunft = urlsplit(origin).hostname
        except ValueError:
            return False
        return herkunft in _LOKAL
    return True


def _player_name(pid):
    if not pid:
        return None
    p = next((x for x in game.players if x.get("id") == pid), None)
    return p.get("name") if p else None


# So lange darf ein einzelnes Handy beim Verteilen des Spielstands brauchen.
SENDE_FRIST = 3.0


async def _leise_schliessen(ws: WebSocket) -> None:
    try:
        await asyncio.wait_for(ws.close(), 5)
    except Exception:
        pass


class Hub:
    """Verwaltet alle offenen WebSocket-Verbindungen und verteilt den State."""

    def __init__(self) -> None:
        self.sockets: dict[WebSocket, dict] = {}
        self.lock = asyncio.Lock()

    async def add(self, ws: WebSocket, meta: dict) -> None:
        async with self.lock:
            self.sockets[ws] = meta

    async def remove(self, ws: WebSocket) -> None:
        async with self.lock:
            self.sockets.pop(ws, None)

    @staticmethod
    async def _senden(ws: WebSocket, daten: dict) -> bool:
        try:
            await asyncio.wait_for(ws.send_json(daten), SENDE_FRIST)
            return True
        except Exception:
            return False

    async def broadcast_state(self) -> None:
        # Läuft eine Aufnahme, Kampfbeginn/-ende mitschreiben. Hier, weil jede
        # Änderung am Spiel hier vorbeikommt. Darf das Spiel nie aufhalten.
        try:
            aufnahmen.beobachten(game)
        except Exception as e:  # noqa: BLE001
            diag.log(f"AUFNAHME: Mitschreiben fehlgeschlagen: {e!r}")
        # ZWEI Fassungen: der SL sieht alles, die Spieler bekommen verdeckte
        # Gegner nur als Tarnnamen. Beide einmal bauen statt pro Verbindung.
        fassung = {
            "gm": {"type": "state", "state": game.snapshot()},
            "player": {"type": "state", "state": game.snapshot(fuer_spieler=True)},
        }
        # An alle GLEICHZEITIG und mit Frist. Vorher nacheinander und ohne:
        # ein Handy, das nichts mehr annimmt (WLAN weg, Leitung aber noch
        # nicht tot), liess den Sendepuffer volllaufen, und ab da hing JEDES
        # Senden an diesem einen Handy - der ganze Tisch stand still, bis die
        # Leitung nach Minuten endgueltig starb (im Test: ueber 2 Minuten).
        # Geflüstertes (SL an EINEN Spieler) darf nur auf dessen Handy landen -
        # deshalb bekommt jedes Handy seine eigene Nachrichtenliste. Der Rest der
        # Spieler-Fassung bleibt geteilt (nur flache Kopie mit anderer Liste).
        def fuer(meta: dict) -> dict:
            if meta.get("role") == "gm":
                return fassung["gm"]
            pid = meta.get("playerId")
            return {"type": "state",
                    "state": {**fassung["player"]["state"], "messages": game.nachrichten_fuer(pid),
                              "meineNotizen": game.notizen_fuer(pid),
                              # Börse genauso nur ans eigene Handy (geteilte Fassung hat None).
                              "meinGeld": game.geld_fuer(pid)}}
        ziele = list(self.sockets.items())
        ok = await asyncio.gather(*(self._senden(ws, fuer(meta)) for ws, meta in ziele))
        for (ws, meta), gesendet in zip(ziele, ok):
            if not gesendet:
                await self.rauswerfen(ws, meta)

    async def rauswerfen(self, ws: WebSocket, meta: dict) -> None:
        """Leitung, die nichts mehr annimmt, aufgeben. Das Handy verbindet sich
        von selbst neu, sobald es wieder da ist."""
        if ws not in self.sockets:
            return
        await self.remove(ws)
        diag.log(f"RAUSGEWORFEN {meta.get('role', '?')} ip={meta.get('ip', '?')} "
                 f"({_player_name(meta.get('playerId')) or '-'}): nimmt nichts mehr an")
        pid = meta.get("playerId")
        if pid and not any(m.get("playerId") == pid for m in list(self.sockets.values())):
            game.set_player_connected(pid, False)
        # Schliessen kann selbst an der vollen Leitung haengen - nicht warten.
        asyncio.ensure_future(_leise_schliessen(ws))


hub = Hub()


@app.get("/tv")
async def tv_page():
    """Read-only Beamer-/TV-Ansicht für einen zweiten Bildschirm."""
    return FileResponse(WEB_DIR / "tv.html")


@app.get("/api/gm-token")
async def gm_token(request: Request):
    """Nur der Laptop (Loopback) erhält das SL-Kennzeichen -> SL-Ansicht."""
    if _is_loopback(request):
        return JSONResponse({"gm": True})
    return JSONResponse({"gm": False}, status_code=403)


@app.post("/api/upload")
async def upload(request: Request, file: UploadFile):
    # Bilder dürfen sowohl der SL (Laptop) als auch Spieler (Handy, Char-Bild)
    # hochladen – reines lokales WLAN-Spiel. Nur Bildtypen, mit Größenlimit.
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
        suffix = ".png"
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:   # 8 MB Obergrenze
        return JSONResponse({"error": "too_large"}, status_code=413)
    # Name aus dem Inhalt: dasselbe Bild zweimal hochgeladen liegt nur einmal da.
    # Vorher Zufallsname - in Kalles data/uploads lag jedes dritte Bild doppelt
    # (bis 2,8 MB), und jede Auto-Sicherung packte die Kopien mit ein.
    name = f"{hashlib.sha256(data).hexdigest()[:32]}{suffix}"
    dest = UPLOAD_DIR / name
    if not dest.is_file():
        # Erst als .tmp, dann tauschen: bei voller Platte blieb sonst ein halbes
        # Bild unter dem endgültigen Namen liegen - und weil der Name aus dem
        # Inhalt kommt, bekam JEDER spätere Versuch mit demselben Bild das
        # kaputte zurück (Extra-Prüfung 09.12.2026).
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        try:
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(data)
            tmp.replace(dest)
        except OSError as e:
            tmp.unlink(missing_ok=True)
            diag.log(f"UPLOAD fehlgeschlagen ({len(data) // 1024} KB): {e!r}")
            return JSONResponse({"error": "platte_voll"}, status_code=507)
    return JSONResponse({"url": f"/uploads/{name}"})


@app.get("/api/export")
async def export_backup(request: Request):
    """Sicherung als Download (nur SL/Laptop): Charaktere + Bibliotheken +
    Begegnungen als Zip MIT allen benutzten Bildern (vorher nur JSON - beim
    Laptop-Wechsel fehlten dann die Bilder)."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    body, bilder = sicherung.baue_zip(_sicherung_daten(), UPLOAD_DIR)
    diag.log(f"Sicherung exportiert: {len(body) / 1024:.0f} KB, {bilder} Bild(er)")
    datum = time.strftime("%Y-%m-%d")
    return Response(content=body, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="sundered-skies-sicherung-{datum}.zip"'})


@app.post("/api/import")
async def import_backup(request: Request, file: UploadFile):
    """Sicherung wiederherstellen (nur SL/Laptop). Ersetzt Charaktere/Bibliotheken."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    raw = await file.read()
    if len(raw) > 500 * 1024 * 1024:     # Zip mit Bildern darf gross sein
        return JSONResponse({"error": "too_large"}, status_code=413)
    try:
        data, bilder = sicherung.lies_sicherung(raw, UPLOAD_DIR)
    except ValueError:
        return JSONResponse({"error": "bad_json"}, status_code=400)
    bericht = _sicherung_einspielen(data)
    if bericht.get("ok"):
        bericht.setdefault("uebernommen", {})["Bilder"] = bilder
    if bericht.get("ok"):
        await hub.broadcast_state()
    return JSONResponse(bericht)


@app.post("/api/kampf-import/vorschau")
async def kampf_import_vorschau(request: Request):
    """Was steht im eingefügten Kampf-Text? (nur SL, nur lesen) - der Dialog
    zeigt es beim Tippen an, gespeichert wird erst per encounter_import."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        daten = await request.json()
    except ValueError:
        return JSONResponse({"error": "bad_json"}, status_code=400)
    text = daten.get("text") if isinstance(daten, dict) else ""
    return JSONResponse(game.kampf_import_vorschau(str(text or "")))


@app.get("/api/kampf-import/anleitung")
async def kampf_import_anleitung(request: Request):
    """Die Anleitung für die KI (Gemini & Co.) - Talente aus der App."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse({"text": kampf_import.anleitung(TALENTS)})


@app.get("/api/sicherungen")
async def sicherungen_liste(request: Request):
    """Automatische Sicherungen (nur SL/Laptop), neueste zuerst."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    liste = await asyncio.get_event_loop().run_in_executor(
        None, sicherung.auto_liste_mit_inhalt, SICHERUNG_DIR)
    return JSONResponse({"liste": liste, "jetzt": sicherung.inhalt(_sicherung_daten())})


@app.post("/api/sicherungen/jetzt")
async def sicherung_jetzt(request: Request):
    """Sofort sichern (🌙 Abend beenden) statt auf die stündliche zu warten -
    der Stand am Ende des Abends ist der, den man später sucht. Hat sich seit
    der letzten nichts geändert, gibt es keine zweite gleiche."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    # Kopie wie bei der stündlichen: gepackt wird im Nebenfaden, und am Ende
    # des Abends speichern Handys oft gerade noch Notizen - ohne Kopie halbe
    # Stände oder „dictionary changed size during iteration".
    daten = copy.deepcopy(_sicherung_daten())
    try:
        pfad = await asyncio.get_event_loop().run_in_executor(
            None, sicherung.auto_sichern, daten, UPLOAD_DIR, SICHERUNG_DIR)
    except Exception as e:  # noqa: BLE001
        diag.log(f"SICHERUNG (Abend beenden) fehlgeschlagen: {e!r}")
        return JSONResponse({"error": "Sicherung ging nicht."}, status_code=500)
    if pfad:
        diag.log(f"SICHERUNG (Abend beenden): {pfad.name}")
    sicherung.als_abend_merken(SICHERUNG_DIR)
    return JSONResponse({"ok": True, "neu": bool(pfad)})


@app.post("/api/sicherungen/zurueck/{name}")
async def sicherung_zurueckholen(request: Request, name: str):
    """Eine automatische Sicherung einspielen. Vorher wird der JETZIGE Stand
    selbst gesichert - wer die falsche erwischt, kommt so wieder zurück."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    pfad = SICHERUNG_DIR / name
    if not sicherung.AUTO_NAME.match(name) or not pfad.is_file():
        return JSONResponse({"error": "nicht_da"}, status_code=404)
    try:
        roh = pfad.read_bytes()
        data, bilder = sicherung.lies_sicherung(roh, UPLOAD_DIR)
    except (OSError, ValueError):
        return JSONResponse({"error": "kaputt"}, status_code=400)
    # Vorher-Stand sichern, aber ohne die Sicherung, die gerade zurückkommt,
    # aus der Liste zu schieben (darum einen Platz mehr behalten).
    try:
        sicherung.auto_sichern(_sicherung_daten(), UPLOAD_DIR, SICHERUNG_DIR, immer=True,
                               behalten=sicherung.AUTO_BEHALTEN + 1)
    except OSError as e:
        # Ohne Vorher-Sicherung kein Zurückholen: wer die falsche erwischt,
        # käme sonst nicht wieder zurück. Vorher: nackter 500er.
        diag.log(f"ZURUECKHOLEN abgebrochen, Vorher-Sicherung ging nicht: {e!r}")
        return JSONResponse({"error": "platte_voll"}, status_code=507)
    bericht = _sicherung_einspielen(data)
    if bericht.get("ok"):
        bericht.setdefault("uebernommen", {})["Bilder"] = bilder
        diag.log(f"AUTO-SICHERUNG zurueckgeholt: {name}")
        await hub.broadcast_state()
    return JSONResponse(bericht)


@app.post("/api/bilder-aufraeumen")
async def bilder_aufraeumen(request: Request):
    """Loescht hochgeladene Bilder, auf die nichts mehr zeigt (nur SL/Laptop).
    Jedes ersetzte Portraet bleibt sonst fuer immer liegen."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    ergebnis = game.bilder_aufraeumen()
    diag.log(f"Bilder aufgeraeumt: {ergebnis['geloescht']} Datei(en), "
             f"{ergebnis['bytes'] / 1024:.0f} KB frei")
    return JSONResponse(ergebnis)


@app.get("/api/bilder-verwaist")
async def bilder_verwaist(request: Request):
    """Wie viele Bilder waeren aufraeumbar? (nur lesen)"""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    verwaist = game.verwaiste_bilder()
    return JSONResponse({
        "anzahl": len(verwaist),
        "bytes": sum(p.stat().st_size for p in verwaist if p.exists()),
    })


@app.post("/api/firewall-allow")
async def firewall_allow(request: Request):
    """Gibt ALLE Ports der App (8000 + Ausweich-Ports) in der Windows-Firewall
    frei (nur SL/Laptop). Startet einen
    erhöhten Prozess -> beim SL erscheint eine UAC-Abfrage."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    ok = await asyncio.get_event_loop().run_in_executor(None, winnet.allow_firewall)
    # Kurz warten und dann PRUEFEN, ob die Regel wirklich existiert - "Elevation
    # gestartet" allein sagt noch nicht, ob sie auch angelegt wurde.
    await asyncio.sleep(2.5)
    aktiv = await asyncio.get_event_loop().run_in_executor(None, winnet.rule_active)
    diag.log(f"Firewall-Freigabe: Elevation={ok}, Regel jetzt aktiv={aktiv}")
    return JSONResponse({"ok": bool(ok)})


# --- Spielabend-Protokolle -----------------------------------------------------
# Im Zustand stehen nur Titel/Stand; den Text holt jedes Gerät hier einzeln.
# Handys bekommen nur Freigegebenes, der Laptop (SL) alles.

@app.get("/api/protokoll/{pid}")
async def protokoll_lesen(request: Request, pid: str):
    p = game.protokoll_text(pid, fuer_spieler=not _is_loopback(request))
    if p is None:
        return JSONResponse({"error": "nicht_da"}, status_code=404)
    return JSONResponse(p, headers={"Cache-Control": "no-store"})


@app.get("/api/notiz-namen")
async def notiz_namen(request: Request):
    """Namen für die Vorschläge beim Notiz-Tippen (einmal je Handy geholt -
    im Zustand gingen sie sonst bei jedem Update mit)."""
    return JSONResponse(game.namen_fuer_notizen(fuer_spieler=not _is_loopback(request)),
                        headers={"Cache-Control": "no-store"})


# --- Spielabend aufnehmen (nur SL/Laptop) -------------------------------------
# Der Browser des Laptops nimmt auf und schickt Stücke, siehe server/aufnahme.py.

aufnahmen = Aufnahmen(DATA_DIR / "aufnahmen")
# Modelle in data/: das Aktualisieren tauscht nur die Programmdateien.
sprache = Sprache(DATA_DIR / "modelle", aufnahmen)
# Eigennamen fürs Verbessern der Mitschrift (server/namen.py) und wie viele
# Leute am Tisch sitzen (Spieler-Figuren mit verschiedenen Spielern + SL).
sprache.namen_quelle = lambda: namen_aus_spiel(game)
aufnahmen.begriffe_quelle = lambda: prompt_begriffe(game, sprache.begriffe())
aufnahmen.vorgeschichte_quelle = game.protokoll_vorher


def _leute_am_tisch() -> int:
    leute = {str(c.get("playerName") or c.get("name") or "").strip().lower()
             for c in game.combatants if c.get("kind") == "player" and not c.get("benched")}
    leute.discard("")
    return len(leute) + 1 if leute else 0


sprache.personen_quelle = _leute_am_tisch


def _ordner_bytes(ordner: Path) -> int:
    try:
        return sum(f.stat().st_size for f in ordner.rglob("*") if f.is_file())
    except OSError:
        return 0


def _speicherplatz() -> dict:
    """Wie viel Platz Aufnahmen und Sprachmodelle belegen und wie viel noch
    frei ist (Kalle 10.11.2026: nichts löschen, „aber anzeigen wie viel
    Speicher es braucht"). Ein 4-h-Abend sind ~90 MB - über ein Jahr merkt man
    das, und eine volle Platte beendet die Aufnahme mitten im Abend."""
    import shutil
    try:
        frei = shutil.disk_usage(DATA_DIR if DATA_DIR.exists() else DATA_DIR.parent).free
    except OSError:
        frei = None
    return {"aufnahmen": _ordner_bytes(aufnahmen.ordner), "modelle": _ordner_bytes(sprache.modelle),
            "frei": frei}


@app.get("/api/aufnahme")
async def aufnahme_status(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse({**aufnahmen.status(), "sprache": sprache.status(), "platz": _speicherplatz()})


@app.post("/api/aufnahme/start")
async def aufnahme_start(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    body = body if isinstance(body, dict) else {}
    # „Weiter aufnehmen" nach Neuladen: derselbe Abend, nächster Teil.
    weiter = bool(body.get("weiter")) and bool(aufnahmen.aktiv)
    alt = aufnahmen.aktiv["name"] if aufnahmen.aktiv and not weiter else None
    meta = aufnahmen.starten(str(body.get("mime") or ""), game, weiter=weiter)
    if weiter:
        diag.log(f"AUFNAHME fortgesetzt: {meta['name']} Teil {len(meta.get('teile') or []) + 1}")
        if not sprache.mithoerer.laeuft:
            sprache.richtung_starten()
        sprache.aufnahme_laeuft()
        return JSONResponse({"name": meta["name"], "teil": len(meta.get("teile") or []) + 1,
                             "tonMs": meta.get("dauerMs", 0)})
    if alt:
        # Unterbrochene Aufnahme (Seite neu geladen): ihr Teil wird nach dem
        # Ende der neuen genau transkribiert.
        sprache.nach_aufnahme(alt)
    diag.log(f"AUFNAHME gestartet: {meta['name']}{meta['endung']}")
    sprache.richtung_starten()
    sprache.aufnahme_laeuft()
    return JSONResponse({"name": meta["name"], "teil": 1, "tonMs": 0})


@app.post("/api/aufnahme/stueck")
async def aufnahme_stueck(request: Request, name: str = "", teil: int = 1):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    daten = await request.body()
    try:
        angenommen = aufnahmen.stueck(name, daten, teil)
    except OSError as e:
        # Platte voll: Der Browser versucht es gleich nochmal (siehe stueck).
        diag.log(f"AUFNAHME Stück nicht geschrieben: {e!r}")
        return JSONResponse({"error": "platte_voll"}, status_code=507)
    if not angenommen:
        # 409: Browser nimmt für eine Aufnahme auf, die der Server nicht (mehr)
        # führt (Server neu gestartet) -> er startet eine neue.
        return JSONResponse({"error": "nicht_aktiv"}, status_code=409)
    return JSONResponse({"ok": True})


@app.post("/api/aufnahme/stop")
async def aufnahme_stop(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    meta = aufnahmen.stoppen(game)
    sprache.richtung_stoppen()
    if meta:
        diag.log(f"AUFNAHME beendet: {meta['name']} ({meta['dauerMs'] // 60000} min)")
        sprache.nach_aufnahme(meta["name"])
    return JSONResponse({**aufnahmen.status(), "sprache": sprache.status()})


@app.post("/api/aufnahme/pause")
async def aufnahme_pause(request: Request):
    """⏸/▶: {"an": true|false}. Die Aufnahme bleibt dieselbe (eine Datei, eine
    Mitschrift); „genau" startet erst nach ■ Beenden."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    an = bool((body if isinstance(body, dict) else {}).get("an"))
    ok = aufnahmen.pause(an)
    if ok:
        diag.log(f"AUFNAHME {'pausiert' if an else 'fortgesetzt'}")
    return JSONResponse({"ok": ok, **aufnahmen.status()})


@app.post("/api/aufnahme/marke")
async def aufnahme_marke(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    body = body if isinstance(body, dict) else {}
    if body.get("nachtragen"):
        index = body.get("index")
        return JSONResponse({"ok": aufnahmen.marke_text(str(body.get("text") or ""),
                                                        index if isinstance(index, int) else None)})
    return JSONResponse({"ok": aufnahmen.marke(str(body.get("text") or ""))})


@app.post("/api/aufnahme/stimme")
async def aufnahme_stimme(request: Request):
    """Stimm-Anmeldung: „jetzt spricht Korgo" (siehe Aufnahmen.stimme)."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    body = body if isinstance(body, dict) else {}
    if body.get("ende"):
        # Hallo-Uhr abgelaufen: Fenster schließen, Richtung aus den Kapseln dazu.
        ok = aufnahmen.stimme_ende(_hallo_winkel(body.get("seit")))
    else:
        ok = aufnahmen.stimme(str(body.get("figur") or ""))
    return JSONResponse({"ok": ok, **aufnahmen.status()})


def _hallo_winkel(seit) -> Optional[float]:
    """Woher kam der Ton seit Wandzeit seit (ms)? None ohne Kapseln."""
    if not isinstance(seit, (int, float)) or not sprache.mithoerer.laeuft:
        return None
    try:
        return sprache.mithoerer.winkel_seit(float(seit))
    except Exception:   # noqa: BLE001 - nur Anzeige, nie die Aufnahme stören
        return None


@app.get("/api/aufnahme/hallo")
async def aufnahme_hallo(request: Request, seit: float = 0):
    """Hallo-Runde: Richtung des laufenden Hallos, für die Draufsicht live."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse({"winkel": _hallo_winkel(seit), "kapseln": sprache.mithoerer.laeuft})


@app.get("/api/aufnahme/live")
async def aufnahme_live_lesen(request: Request, ab: int = 0):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse(aufnahmen.live_ab(ab))


@app.get("/api/aufnahme/kapseln")
async def aufnahme_kapseln(request: Request):
    """Pegel je Connex-Kapsel, für Ring im Panel und Mini-Kompass oben."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse({"pegel": sprache.mithoerer.pegel()})


@app.post("/api/aufnahme/prompt-aus/{name}")
async def aufnahme_prompt_aus(request: Request, name: str, quelle: str = "genau", extra: str = ""):
    """Prompt aus dem gespeicherten Transkript (genau) oder der Live-Mitschrift."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    prompt = aufnahmen.prompt_aus(name, quelle, extra)
    if prompt is None:
        return JSONResponse({"error": "leer"}, status_code=400)
    return JSONResponse({"prompt": prompt})


# Spracherkennung (server/sprache.py): Modelle laden, live an/aus, genau.

@app.post("/api/sprache/modelle")
async def sprache_modelle(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    sprache.modelle_holen()
    return JSONResponse(sprache.status())


@app.post("/api/sprache/sitzplatz")
async def sprache_sitzplatz(request: Request):
    """Sitzplatz-Erkennung einrichten: „pruefen" sieht neu nach, „treiber"
    lädt den SSL-Treiber von SSL und startet den Installer (server/connex.py).
    Nur am SL-Rechner selbst - hier wird ein Programm gestartet."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except Exception:   # noqa: BLE001
        body = {}
    aktion = body.get("aktion") if isinstance(body, dict) else None
    if aktion == "treiber":
        sprache.einrichtung.treiber_holen()
    else:
        # Im Thread: das Neu-Einlesen der Geräte hielte sonst alle Spieler auf.
        await asyncio.to_thread(sprache.richtung_pruefen)
    return JSONResponse(sprache.status())


@app.post("/api/sprache/einstellen")
async def sprache_einstellen(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    body = body if isinstance(body, dict) else {}
    try:
        personen = int(body["personen"]) if "personen" in body else None
    except (TypeError, ValueError, OverflowError):
        personen = None
    begriffe = body.get("begriffe") if isinstance(body.get("begriffe"), str) else None
    if begriffe is not None and len(begriffe) > 20000:
        return JSONResponse({"error": "too_large"}, status_code=413)
    sprache.einstellen(live=body.get("live") if isinstance(body.get("live"), bool) else None,
                       personen=personen, begriffe=begriffe,
                       gross=body.get("gross") if isinstance(body.get("gross"), bool) else None)
    return JSONResponse(sprache.status())


@app.get("/api/aufnahme/sprecher/{name}")
async def aufnahme_sprecher(request: Request, name: str, quelle: str = "genau"):
    """„Wer ist wer?": Sprecher mit Beispielsätzen und bisheriger Zuordnung."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    erg = aufnahmen.sprecher(name, quelle)
    if erg is None:
        return JSONResponse({"error": "leer"}, status_code=404)
    return JSONResponse(erg)


@app.post("/api/aufnahme/sprecher/{name}")
async def aufnahme_sprecher_benennen(request: Request, name: str, quelle: str = "genau"):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    ok = aufnahmen.sprecher_benennen(name, quelle, (body or {}).get("namen") if isinstance(body, dict) else None)
    return JSONResponse({"ok": ok}, status_code=200 if ok else 400)


@app.post("/api/sprache/genau/{name}")
async def sprache_genau(request: Request, name: str):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    if sprache.genau(name):
        diag.log(f"TRANSKRIPTION gestartet: {name}")
    return JSONResponse(sprache.status())


@app.post("/api/sprache/abbrechen")
async def sprache_abbrechen(request: Request):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    sprache.genau_abbrechen()
    return JSONResponse(sprache.status())


@app.get("/api/aufnahme/datei/{name}")
async def aufnahme_datei(request: Request, name: str, teil: int = 1):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    pfade = aufnahmen.audio_pfade(name)
    if not 1 <= teil <= len(pfade):
        return Response(status_code=404)
    pfad = pfade[teil - 1]
    # „spielabend-2026-11-28_19-04-teil2.webm" - sortiert sich im Download-Ordner richtig.
    datei = f"spielabend-{name}" + (f"-teil{teil}" if len(pfade) > 1 else "") + pfad.suffix
    return FileResponse(pfad, filename=datei)


@app.post("/api/aufnahme/prompt/{name}")
async def aufnahme_prompt(request: Request, name: str, file: UploadFile, extra: str = ""):
    """Transkript (aus noScribe) rein, fertiger Claude-Prompt raus."""
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    roh = await file.read()
    if len(roh) > MAX_TRANSKRIPT:
        return JSONResponse({"error": "too_large"}, status_code=413)
    text = roh.decode("utf-8", errors="replace")
    prompt = aufnahmen.prompt(name, text, extra)
    if prompt is None:
        return JSONResponse({"error": "leer"}, status_code=400)
    return JSONResponse({"prompt": prompt})


@app.post("/api/aufnahme/loeschen/{name}")
async def aufnahme_loeschen(request: Request, name: str):
    if not _is_loopback(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    ok = aufnahmen.loeschen(name)
    if ok:
        diag.log(f"AUFNAHME gelöscht: {name}")
    return JSONResponse({"ok": ok})


# So heißen hochgeladene Bilder (siehe /api/upload). Alles andere gibt es hier
# nicht: vorher prüfte die Route nur auf „..". Unter Windows hängt pathlib aber
# einen absoluten Namen nicht an, sondern ERSETZT den Pfad - jedes Handy im WLAN
# konnte mit /uploads/C:%5CUsers%5C… beliebige Dateien des Laptops lesen
# (Prüfung 05.11.2026).
UPLOAD_NAME = re.compile(r"^[0-9A-Za-z_-]{1,80}\.(png|jpg|jpeg|gif|webp)$", re.IGNORECASE)


@app.get("/uploads/{name}")
async def serve_upload(name: str):
    if not UPLOAD_NAME.match(name):
        return Response(status_code=404)
    path = UPLOAD_DIR / name
    if not path.is_file():
        return Response(status_code=404)
    return FileResponse(path)


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    is_gm = _is_loopback(ws)
    client_ip = getattr(getattr(ws, "client", None), "host", "?")
    # Die TV-/Beamer-Ansicht meldet sich mit ?tv=1. Sie laeuft meist auf dem
    # SL-Laptop, gilt aber als ZUSCHAUER: sie darf nichts steuern und sieht
    # verdeckte Gegner nur mit Tarnnamen - sonst waere das Verdecken sinnlos.
    ist_tv = ws.query_params.get("tv") == "1"
    rolle = "tv" if ist_tv else ("gm" if is_gm else "player")
    meta = {"role": rolle, "playerId": None, "ip": client_ip,
            "seit": time.monotonic(), "letzte": time.monotonic()}
    await hub.add(ws, meta)
    diag.log(f"VERBUNDEN  {meta['role']:6s} ip={client_ip}")

    # Initialen Zustand senden.
    # Version mitschicken: offene Tabs mit altem Code (nach einem Update) laden
    # sich daran selbst neu, statt mit veralteter Logik weiterzulaufen.
    await ws.send_json({"type": "hello", "role": meta["role"], "version": APP_VERSION})
    await ws.send_json({"type": "state",
                        "state": game.snapshot(fuer_spieler=meta["role"] != "gm",
                                               player_id=meta.get("playerId"))})

    reason = "Abbruch"
    try:
        while True:
            msg = await ws.receive_json()
            # NaN/Infinity: Python liest sie aus dem JSON, ein Browser schreibt
            # sie nie. Kämen sie in den Spielstand, schickte der Server
            # ungültiges JSON an ALLE Geräte (JSON.parse scheitert) und viele
            # int()-Prüfungen werfen OverflowError (Nachttest 07.12.2026).
            if not _endlich(msg):
                diag.log(f"NACHRICHT verworfen ({meta['role']} ip={client_ip}): NaN/Infinity")
                continue
            # Ein fehlerhaftes Einzel-Kommando darf die Verbindung NICHT kappen.
            try:
                await handle_message(ws, meta, msg)
            except WebSocketDisconnect:
                raise
            except Exception as exc:
                diag.log(f"FEHLER in Nachricht ({meta['role']} ip={client_ip}): "
                         f"{type(exc).__name__}: {exc}")
    except WebSocketDisconnect:
        reason = "getrennt"
    except Exception as exc:
        reason = f"Fehler {type(exc).__name__}"
    finally:
        who = _player_name(meta.get("playerId")) or meta["role"]
        # Wichtig fuers Nachvollziehen: War es ein sauberes Ende (Tab zu) oder ist
        # die Leitung gestorben? Das Handy sendet alle 5 s einen Ping - kam laenger
        # nichts, war das WLAN weg und nicht der Finger auf dem Schliessen-Knopf.
        dauer = time.monotonic() - meta.get("seit", 0)
        stille = time.monotonic() - meta.get("letzte", 0)
        art = "Leitung tot (WLAN?)" if stille > 12 else "sauberes Ende"
        diag.log(f"GETRENNT   {meta['role']:6s} ip={client_ip} ({who}) — {reason} "
                 f"nach {dauer / 60:.1f} min, zuletzt gehoert vor {stille:.0f} s "
                 f"[{art}]")
        await hub.remove(ws)
        # Nur offline, wenn KEINE andere Leitung dieses Spielers mehr da ist:
        # das Handy hat sich oft schon neu verbunden, bevor die alte Leitung
        # hier endgueltig stirbt - sonst stand es beim SL faelschlich „offline"
        # und sein Charakter war fuer andere Geraete frei.
        pid = meta.get("playerId")
        if pid and not any(m.get("playerId") == pid for m in list(hub.sockets.values())):
            game.set_player_connected(pid, False)
            game.save_session()
        await hub.broadcast_state()


def _endlich(x, tiefe: int = 0) -> bool:
    """Keine NaN/Infinity irgendwo in der Nachricht (siehe websocket_endpoint)."""
    if isinstance(x, float):
        return math.isfinite(x)
    if tiefe > 40:
        return True
    if isinstance(x, dict):
        return all(_endlich(v, tiefe + 1) for v in x.values())
    if isinstance(x, list):
        return all(_endlich(v, tiefe + 1) for v in x)
    return True


# Kennungen der zuletzt ausgeführten Aktionen (siehe gm_action). Nur im
# Speicher: über einen Server-Neustart hinweg zählt, was gespeichert ist.
_ERLEDIGT: "OrderedDict[str, None]" = OrderedDict()
_ERLEDIGT_MAX = 2000


def _schon_erledigt(aid) -> bool:
    """True, wenn die Aktion mit dieser Kennung schon lief; merkt sie sonst."""
    if not isinstance(aid, str) or not aid or len(aid) > 40:
        return False
    if aid in _ERLEDIGT:
        return True
    _ERLEDIGT[aid] = None
    while len(_ERLEDIGT) > _ERLEDIGT_MAX:
        _ERLEDIGT.popitem(last=False)
    return False


async def handle_message(ws: WebSocket, meta: dict, msg: dict) -> None:
    meta["letzte"] = time.monotonic()   # fuer die Diagnose beim Trennen
    mtype = msg.get("type")

    if mtype == "ping":
        # App-Heartbeat: sofort antworten, damit der Client eine tote Leitung
        # (WLAN-Aussetzer) schnell erkennt. Kein Broadcast, kein State-Touch.
        await ws.send_json({"type": "pong"})
        return

    if mtype == "clientlog":
        # Ein Gerät meldet z. B. „war X s weg" (nach Wieder-Verbinden) -> ins Log,
        # damit die Handy-Seite des Flackerns sichtbar wird. Ändert nichts am Spiel.
        who = _player_name(meta.get("playerId")) or meta.get("role", "?")
        gap = msg.get("gapMs")
        ev = str(msg.get("event", "info"))[:40]
        extra = f" nach {round(gap / 1000, 1)} s weg" if isinstance(gap, (int, float)) else ""
        diag.log(f"HANDY-MELDUNG ({who} ip={meta.get('ip', '?')}): {ev}{extra}")
        return

    if mtype == "nutzung":
        # Klick-Zähler der Oberfläche (nutzung.js): nur Schlüssel, keine Inhalte.
        ks = msg.get("klicks")
        if isinstance(ks, dict):
            for k, n in list(ks.items())[:60]:
                if isinstance(n, int) and 0 < n <= 500:
                    for _ in range(min(n, 50)):
                        nutzung.zaehle(k, meta.get("role", ""))
        return

    if mtype == "join":
        # Name/neuer Charakter sind Texte - sonst warf .strip() mitten im
        # Beitritt (Nachttest 07.12.2026, Zufalls-Nachrichten).
        msg = {**msg, **{k: None for k in ("name", "neuerCharakter")
                         if msg.get(k) is not None and not isinstance(msg.get(k), str)}}
        # Fremde Spieler-ID ohne den passenden Geräte-Schlüssel: nicht dieses
        # Gerät (siehe Game.schluessel_passt). Still beitreten geht dann nicht,
        # ein Beitritt per Tipp läuft wie bei einem neuen Gerät - mit dem
        # Charakter wie gewohnt, solange der nicht gerade gespielt wird.
        if not game.schluessel_passt(msg.get("playerId"), msg.get("schluessel")):
            diag.log(f"SCHLUESSEL passt nicht: {str(msg.get('name') or '?')[:40]!r} "
                     f"(ip={meta.get('ip', '?')}) - als neues Gerät behandelt")
            if msg.get("auto"):
                await ws.send_json({"type": "joinError", "grund": "unbekannt", "message": ""})
                return
            msg = {**msg, "playerId": None, "schluessel": None}
        # Stilles Wiederbeitreten (Handy verbindet sich neu, ohne dass jemand
        # etwas angetippt hat) nur für Geräte, die dieser Server kennt. Sonst
        # tauchten Browser mit gemerkter ID aus alten Installationen ungefragt
        # als Gast auf. Das Handy vergisst die alte ID und zeigt die Beitrittsseite.
        if msg.get("auto") and not game.spieler_bekannt(msg.get("playerId")):
            diag.log(f"AUTO-BEITRITT verworfen: unbekanntes Gerät "
                     f"({str(msg.get('name') or '?')[:40]!r}, ip={meta.get('ip', '?')})")
            await ws.send_json({"type": "joinError", "grund": "unbekannt", "message": ""})
            return
        # Spieler legt sich selbst einen Charakter an (Name aus dem Handy).
        # So kann jemand mitspielen, ohne dass der SL erst etwas eintragen muss.
        if msg.get("neuerCharakter"):
            neu = game.charakter_anlegen(msg["neuerCharakter"])
            if neu is None:
                await ws.send_json({"type": "joinError", "message": "Bitte einen Namen für den Charakter eingeben."})
                return
            diag.log(f"CHARAKTER ANGELEGT (Spieler): {neu['name']}")
            msg = {**msg, "characterId": neu["id"], "name": (msg.get("name") or neu["name"])}

        # Spielt jemand anderes diesen Charakter GERADE? Dann nicht wegnehmen.
        belegt = game.charakter_aktiv_belegt(msg.get("characterId"),
                                             ausser_player_id=msg.get("playerId"))
        if belegt:
            diag.log(f"BEITRITT ABGELEHNT: '{belegt}' wird gerade gespielt "
                     f"(ip={meta.get('ip', '?')})")
            await ws.send_json({
                "type": "joinError",
                # Welcher Charakter: das Handy nimmt die Meldung weg, sobald er
                # frei ist (sonst stand „ist gerade auf einem anderen Handy“
                # noch über der Liste, als die Figur längst übernehmbar war).
                "grund": "belegt",
                "charakterId": msg.get("characterId"),
                # Wichtig: der Server merkt einen Abbruch erst nach ein paar
                # Sekunden (Ping-Zeitfenster). Wer gerade das Gerät gewechselt
                # hat, muss also kurz warten - das gehoert in die Meldung.
                # Kurz (DAU-Test 29.11.2026): vier Sätze las am Handy keiner.
                "message": f"„{belegt}“ ist gerade auf einem anderen Handy. "
                           f"In ein paar Sekunden nochmal versuchen – oder anderen Charakter wählen.",
            })
            return

        # Ohne Charakter kein Beitritt (kein „Gast", der dann als Figur überall
        # mitspielt). Ausnahme: das Gerät hat schon eine Figur im Kampf.
        if not msg.get("characterId") and not game.hat_eigene_figur(msg.get("playerId")):
            diag.log(f"BEITRITT ABGELEHNT: ohne Charakter "
                     f"({str(msg.get('name') or '?')[:40]!r}, ip={meta.get('ip', '?')})")
            await ws.send_json({
                "type": "joinError",
                "grund": "ohne-charakter",
                # Beim stillen Wiederbeitreten keine Meldung - das Handy zeigt
                # einfach die Charakterwahl, niemand hat etwas falsch gemacht.
                "message": "" if msg.get("auto") else "Bitte einen Charakter wählen oder neu erstellen.",
            })
            return

        # Spieler tritt mit seinem Charakter bei (aus der Liste oder neu angelegt).
        player = game.register_player(
            name=(msg.get("name") or "Spieler").strip() or "Spieler",
            character_id=msg.get("characterId"),
            existing_player_id=msg.get("playerId"),
        )
        if player is None:
            # Charakter-ID unbekannt - meist ein Rest aus einer frueheren Runde im
            # Handy-Speicher. Das Handy vergisst sie daraufhin und zeigt die
            # Auswahl neu, statt in der Beitrittsschleife haengen zu bleiben.
            diag.log(f"BEITRITT ABGELEHNT: Charakter-ID unbekannt "
                     f"({msg.get('characterId')!r}, ip={meta.get('ip', '?')})")
            await ws.send_json({
                "type": "joinError",
                "grund": "charakter-unbekannt",
                "message": "Diesen Charakter gibt es hier nicht (mehr) – "
                           "vermutlich noch aus einer früheren Runde gespeichert. "
                           "Bitte oben neu auswählen.",
            })
            return
        meta["playerId"] = player["id"]
        schluessel = game.schluessel_fuer(player, msg.get("schluessel"))
        diag.log(f"BEIGETRETEN  {player.get('name', '?')} (ip={meta.get('ip', '?')})")
        game.save_session()
        await ws.send_json({"type": "joined", "playerId": player["id"], "schluessel": schluessel})
        await hub.broadcast_state()
        return

    if mtype == "leave":
        # Spieler verlässt bewusst: eigenen Teilnehmer + Spielereintrag entfernen.
        pid = meta.get("playerId")
        own = next((c for c in game.combatants if c.get("playerId") == pid), None) if pid else None
        if own and game.resume_available:
            # Wartet „Fortsetzen?" noch, wäre remove_combatant die „erste
            # Aktion" und hätte die gespeicherte Sitzung verworfen - ein Handy,
            # das nach dem Neustart „Verlassen" tippt, kostete den ganzen Kampf.
            # Nur den vorläufigen Eintrag lösen; im gespeicherten Kampf steht
            # die Figur nach dem Fortsetzen wie bei einem Gerät, das weg ist.
            diag.log(f"VERLASSEN    {own.get('name', '?')} (vor dem Fortsetzen)")
            game.combatants = [c for c in game.combatants if c.get("playerId") != pid]
            game.set_player_connected(pid, False)
        elif own:
            diag.log(f"VERLASSEN    {own.get('name', '?')} (ip={meta.get('ip', '?')})")
            game.apply({"type": "remove_combatant", "id": own["id"]})
        elif pid:
            # Ohne Figur blieb der Eintrag sonst für immer „verbunden" stehen.
            game.set_player_connected(pid, False)
        meta["playerId"] = None
        await hub.broadcast_state()
        return

    if mtype == "gm_action":
        action = msg.get("action") or {}
        if not isinstance(action, dict):
            return
        # Schon einmal angekommen? Das Gerät schickt nach einem Aussetzer
        # alles nach, worauf keine Antwort mehr kam (verbindung.js) - auch
        # wenn es doch noch durchging. Zweimal „5 Funken bezahlen" wäre falsch.
        if _schon_erledigt(msg.get("aid")):
            await ws.send_json({"type": "state",
                                "state": game.snapshot(fuer_spieler=meta["role"] != "gm",
                                                       player_id=meta.get("playerId"))})
            return
        atype = action.get("type")
        if isinstance(atype, str):
            nutzung.zaehle(f"aktion:{atype}", meta.get("role", ""))

        if meta["role"] == "gm":
            # Der Laptop hat volle Kontrolle.
            if atype == "resume_session":
                if not game.resume_session():
                    diag.log("FORTSETZEN gescheitert: gespeicherte Sitzung unlesbar - frischer Kampf")
                # Handys, die sich schon vor dem Fortsetzen wieder gemeldet haben,
                # stehen in der geladenen Sitzung als „offline" - sie sind aber da.
                for m in list(hub.sockets.values()):
                    if m.get("playerId"):
                        game.set_player_connected(m["playerId"], True)
            elif atype == "discard_session":
                game.discard_saved_session()
            else:
                game.apply(action)
            await hub.broadcast_state()
            return

        # Spieler dürfen nur eng begrenzte Aktionen für den eigenen Charakter.
        pid = meta.get("playerId")
        # Ohne Beitritt (Beitrittsseite, nach „Verlassen") gehört dem Handy
        # nichts. Vorher passte playerId None auf jede Figur OHNE Handy - Gegner
        # und vom SL eingesetzte Charaktere: so ein Handy konnte deren Zug
        # beenden, Karte aufdecken, Zone ändern und als „Ork" Gruppen-Notizen
        # schreiben (Komplett-Test 04.11.2026).
        if not pid:
            return
        own = next((c for c in game.combatants if c.get("playerId") == pid), None)
        if not own:
            return
        # Notizen hängen am Charakter bzw. in gruppen_notizen.json, nicht am
        # Kampf - sie gehen deshalb auch, solange „Fortsetzen?" noch offen ist.
        # Vorher wurden sie dann still verworfen: die 👥 Notiz tauchte nirgends
        # auf, die eigene stand nur scheinbar da (Handy-Fassung) und war nach
        # dem Neuladen weg (Kalle, 04.11.2026: „Notizen für alle … sehe keine").
        if atype == "notizen_setzen":
            # Eigene Notizen - nur am eigenen Charakter, nur dieses Handy sieht sie.
            # "eintraege" seit 1.5.36; "text" = altes Handy mit Freitext-Feld.
            neu = action.get("eintraege") if "eintraege" in action else action.get("text")
            if game.notizen_setzen(own["id"], neu):
                await hub.broadcast_state()
            return
        if atype == "gruppen_notiz":
            # 👥 Notiz für alle Spieler - Schreiber ist immer der eigene Charakter.
            if game.gruppen_notiz(own["id"], action):
                await hub.broadcast_state()
            return
        if atype == "geld":
            # Börse des eigenen Charakters bzw. 👥 Gruppenkasse - geht wie die
            # Notizen auch, solange „Fortsetzen?" noch offen ist.
            if game.geld_spieler(own["id"], action):
                await hub.broadcast_state()
            return
        # Bogen, Steckbrief, Talente, Rückseite: pflegt der Spieler selbst, sie
        # hängen am Charakter und sind kein Spielzug - darum gehen auch sie,
        # solange „Fortsetzen?" noch offen ist. Vorher standen sie hinter der
        # Sperre unten und wurden still verworfen: das Handy zeigte
        # „Gespeichert", danach war alles wieder leer (Kalle 28.11.2026:
        # „konnte den Steckbrief nicht ausfüllen und speichern", beim anderen
        # auch den Bogen). resume_session holt den Stand dann vom Charakter.
        if atype == "sheet_update":
            # Charakterbogen: NUR der eigene (die ID kommt vom Server, nicht vom Handy).
            game.apply({"type": "sheet_update", "id": own["id"], "bogen": action.get("bogen")})
            await hub.broadcast_state()
            return
        if atype == "steckbrief_setzen":
            # Steckbrief (Reiter „Gruppe"): NUR der eigene, wie der Bogen.
            game.apply({"type": "steckbrief_setzen", "id": own["id"], "steckbrief": action.get("steckbrief")})
            await hub.broadcast_state()
            return
        if atype == "talents_update":
            # Eigene Initiative-Talente - wieder NUR die eigene Figur.
            game.apply({"type": "talents_update", "id": own["id"], "talents": action.get("talents"),
                        "gluck": action.get("gluck"), "grosses_gluck": action.get("grosses_gluck")})
            await hub.broadcast_state()
            return
        if atype == "set_figur_rueckseite":
            # Kartenrückseite NUR der eigenen Figur (Standard/Profil/eigenes Bild).
            game.apply({"type": "set_figur_rueckseite", "id": own["id"], "wert": action.get("wert")})
            await hub.broadcast_state()
            return
        if atype == "set_image":
            # Bild der eigenen Figur (auch „Bild wählen" im Steckbrief): hängt
            # am Charakter wie der Bogen. Stand bis 2.0.31 hinter der Sperre -
            # wer vor dem „Fortsetzen" im Steckbrief ein Bild wählte, sah es
            # kurz und danach nie wieder (Prüfung 28.11.2026).
            if action.get("id") == own["id"]:
                game.bild_vom_spieler(own["id"], action.get("url"))
                await hub.broadcast_state()
            return
        # Wartet noch eine gespeicherte Sitzung auf „Fortsetzen?", zählen die
        # übrigen Spieler-Aktionen nicht: sie träfen nur den vorläufigen
        # Neustart-Stand und würden (als erste Aktion) die Fortsetzen-
        # Möglichkeit wegwerfen.
        if game.resume_available:
            return
        if atype == "confirm_turn" and game.active_id == own["id"]:
            game.apply({"type": "confirm_turn"})
            await hub.broadcast_state()
        elif atype == "reveal" and action.get("id") == own["id"]:
            # Spieler deckt NUR die eigene Karte auf (tischweit sichtbar).
            game.apply({"type": "reveal", "id": own["id"]})
            await hub.broadcast_state()
        elif atype == "move_zone" and action.get("id") == own["id"]:
            # Spieler bewegt NUR die eigene Figur – und nur EINMAL pro Runde.
            game.apply({"type": "move_zone", "id": own["id"], "byPlayer": True,
                        "dir": action.get("dir"), "run": action.get("run")})
            await hub.broadcast_state()
        elif atype == "hold" and action.get("id") == own["id"] and game.active_id == own["id"]:
            # Abwarten sagt man in SEINEM Zug an. Vorher ging es jederzeit -
            # auch nach dem eigenen Zug: Abwarten, dann „Eingreifen" = zweiter
            # Zug in derselben Runde (Rechte-Prüfung 20.11.2026). Das Handy
            # zeigt den Knopf ohnehin nur, wenn man dran ist.
            game.apply({"type": "hold", "id": own["id"]})
            await hub.broadcast_state()
        elif atype == "intervene" and action.get("id") == own["id"]:
            game.apply({"type": "intervene", "id": own["id"]})
            await hub.broadcast_state()
        elif atype == "probe_verpatzt" and game.active_id == own["id"]:
            # „✗ Nicht geschafft": nur die eigene Probe, nur wenn man dran ist.
            game.apply({"type": "probe_verpatzt", "id": own["id"]})
            await hub.broadcast_state()
        elif atype == "betaeubt_probe" and game.active_id == own["id"]:
            # Betäubt: Konstitutions-Probe - nur die eigene, nur wenn man dran ist.
            game.apply({"type": "betaeubt_probe", "id": own["id"], "geschafft": bool(action.get("geschafft"))})
            await hub.broadcast_state()
        elif atype == "wegstecken" and action.get("id") == own["id"]:
            # Wunden wegstecken: nur die eigene Figur, nur solange das Angebot
            # vom letzten Treffer offen ist (prüft game.py).
            game.apply({"type": "wegstecken", "id": own["id"], "weg": action.get("weg"),
                        "nein": bool(action.get("nein"))})
            await hub.broadcast_state()
        elif atype == "timer_halt":
            # Spieler hat „Angreifen" getippt: eigene Uhr anhalten (nur wenn dran).
            game.apply({"type": "timer_halt", "id": own["id"]})
            await hub.broadcast_state()
        elif atype == "request":
            # Spieler ändert nichts selbst, sondern stellt eine Anfrage an den SL.
            game.apply({
                "type": "request", "combatantId": own["id"],
                "kind": action.get("kind"), "detail": action.get("detail"),
                "label": action.get("label"),
            })
            await hub.broadcast_state()
        return


# Statische Dateien zuletzt einhängen, damit /api und /ws Vorrang haben.
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
