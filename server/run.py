"""Start-Einstiegspunkt (auch der Entry-Point der gebündelten .exe).

- Ermittelt die LAN-IP, druckt QR-Code + Adresse im Terminal.
- Registriert best-effort den Namen ``pnp.local`` per mDNS.
- Öffnet die SL-Ansicht als App-Fenster (localhost -> Loopback -> SL-Rolle).
- In der .exe ohne Konsole: Symbol neben der Uhr statt schwarzem Fenster
  (siehe fenster.py).
- Startet den Uvicorn-Server mit dem App-Objekt (bundle-fest, kein Import-String).
"""

from __future__ import annotations

import os
import socket
import sys
import threading
import time

import qrcode
import uvicorn

from .paths import PORT, PORT_CANDIDATES, HOSTNAME, APP_VERSION, local_ip, all_lan_ips, active_port, set_active_port
from .app import app
from . import app as app_modul
from . import diag
from . import winnet
from . import fenster
from . import update
from . import uhr


NETZ_INTERVALL = 20   # Sekunden zwischen zwei Kontrollen


def netz_pruefen(zustand: dict, ips: set[str], pause: float) -> list[str]:
    """Entscheidet aus zwei Messungen, was ins Protokoll gehoert. Rein
    rechnend und ohne Seiteneffekte ausser ``zustand`` - so ist der Fall
    ``WLAN weg`` pruefbar, ohne wirklich das WLAN abzuschalten.

    ``zustand`` haelt ``bekannt`` (zuletzt gesehene Adressen) und ``weg_seit``.
    """
    zeilen: list[str] = []

    # 1) Stand der Rechner still? (Standby, eingefrorenes Fenster, Ueberlast)
    if pause > NETZ_INTERVALL * 3:
        zeilen.append(f"ZEITSPRUNG: der Rechner stand {pause / 60:.1f} min still "
                      f"(Standby, eingefrorenes Fenster oder Ueberlast). "
                      f"Fuer die Handys war die App in dieser Zeit WEG.")

    # 2) WLAN-Karte noch da?
    if not ips:
        if zustand.get("weg_seit") is None:
            zustand["weg_seit"] = 0.0
            zeilen.append("NETZ WEG: keine LAN-Adresse mehr - WLAN abgerissen. "
                          "Die Handys erreichen den Laptop JETZT nicht.")
        else:
            zustand["weg_seit"] = zustand["weg_seit"] + pause
        return zeilen

    if zustand.get("weg_seit") is not None:
        zeilen.append(f"NETZ ZURUECK nach {zustand['weg_seit'] + pause:.0f} s "
                      f"- Adressen: {sorted(ips)}")
        zustand["weg_seit"] = None

    # 3) Andere Adresse als vorher?
    bekannt = zustand.get("bekannt") or set()
    if bekannt and ips != bekannt:
        zeilen.append(f"ADRESSWECHSEL: vorher {sorted(bekannt)} -> jetzt {sorted(ips)} "
                      f"- Handys mit der alten Adresse kommen nicht mehr durch!")
        zustand["adresswechsel"] = sorted(ips)
    zustand["bekannt"] = ips
    return zeilen


def netz_waechter_starten() -> None:
    """Ueberwacht die Netzwerkseite DIESES Laptops - der blinde Fleck des Logs.

    Reisst hier das WLAN ab, kommen die Anfragen der Handys gar nicht erst an;
    im Protokoll steht dann NICHTS, obwohl fuer alle am Tisch die App weg ist.
    """
    def _lauf():
        zustand = {"bekannt": set(all_lan_ips()), "weg_seit": None}
        letzter = time.time()
        # In welchem WLAN (Netz, Band, Wi-Fi-Standard) der Abend lief, gehoert ins
        # Log: einmal zum Start, danach bei jedem Wechsel.
        wlan = winnet.wlan_info(max_alter=0)
        if os.name == "nt":
            diag.log("WLAN: " + winnet.wlan_text(wlan))
        while True:
            time.sleep(NETZ_INTERVALL)
            try:
                jetzt = time.time()
                pause, letzter = jetzt - letzter, jetzt
                zustand.pop("adresswechsel", None)
                for zeile in netz_pruefen(zustand, set(all_lan_ips()), pause):
                    diag.log(zeile)
                if zustand.get("adresswechsel"):
                    app_modul.adresse_gewechselt(zustand["adresswechsel"])
                neu = winnet.wlan_info()
                zeile = winnet.wlan_wechsel(wlan, neu)
                if zeile:
                    diag.log(zeile)
                wlan = neu
            except Exception:
                pass

    threading.Thread(target=_lauf, daemon=True).start()


def umgebung_protokollieren() -> None:
    """Im HINTERGRUND notieren, wer auf diesem Rechner ueber den Netzzugriff
    bestimmt (Firmen-Laptop: Fremd-Firewall, VPN, Domaenen-Richtlinien). Die
    WMI-Abfragen dauern ein paar Sekunden - der Start darf darauf nicht warten."""
    def _lauf():
        try:
            for zeile in winnet.umgebungsbericht():
                diag.log("UMGEBUNG  " + zeile)
        except Exception:
            pass
    threading.Thread(target=_lauf, daemon=True).start()


def konsole_entschaerfen() -> None:
    """Windows-"QuickEdit" abschalten.

    Sonst friert ein einziger Klick ins schwarze Fenster den GANZEN Server ein
    (Windows wartet dann auf Enter) - fuer die Handys sieht das aus, als waere
    die Verbindung tot. Passiert erfahrungsgemaess dauernd, wenn jemand
    "mal kurz nachschauen" will.
    """
    if os.name != "nt":
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.GetStdHandle(-10)          # STD_INPUT_HANDLE
        modus = ctypes.c_uint()
        if not k32.GetConsoleMode(h, ctypes.byref(modus)):
            return
        ENABLE_QUICK_EDIT, ENABLE_EXTENDED_FLAGS = 0x0040, 0x0080
        neu = (modus.value & ~ENABLE_QUICK_EDIT) | ENABLE_EXTENDED_FLAGS
        k32.SetConsoleMode(h, neu)
    except Exception:
        pass   # Komfort-Funktion - darf den Start nie verhindern


def print_banner(ip: str) -> None:
    url = f"http://{ip}:{active_port()}/"
    others = [x for x in all_lan_ips() if x != ip]
    print("\n" + "=" * 52)
    print(f"  Sundered Skies - Initiative laeuft!  (v{APP_VERSION})")
    print("=" * 52)
    print("\n  Spieler-Handys: diesen QR-Code scannen")
    print(f"  oder im Browser oeffnen:  {url}")
    if others:
        print("\n  Geht die obige Adresse nicht? Dann eine davon probieren")
        print("  (dieselbe muss auch beim WLAN des Handys passen):")
        for x in others:
            print(f"      http://{x}:{active_port()}/")
    if ip.startswith("127."):
        print("\n  ACHTUNG: keine LAN-Adresse gefunden (WLAN verbunden?).")
        print("  127.0.0.1 erreicht NUR diesen Laptop, keine Handys.")
    print(f"\n  (alternativ, falls verfuegbar:  http://{HOSTNAME}.local:{active_port()}/)\n")
    # QR im Terminal ist nur Komfort. Schlaegt die Ausgabe fehl (Zeichensatz),
    # bleibt der Server trotzdem erreichbar - der QR steht auch in der SL-Ansicht.
    try:
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.make(fit=True)
        qr.print_ascii(invert=True)
    except Exception:
        print("  (QR-Code im Terminal nicht darstellbar - QR steht in der SL-Ansicht.)")
    print(f"\n  Spielleiter-Ansicht (dieser Laptop):  http://localhost:{PORT}/")
    print("  Zum Beenden dieses Fenster schliessen oder Strg+C.\n")


def register_mdns(ip: str):
    """Best-effort mDNS-Registrierung für den hübschen Namen. Schlägt das
    fehl (manche Netzwerke/Android), funktionieren IP + QR trotzdem."""
    try:
        from zeroconf import ServiceInfo, Zeroconf

        zc = Zeroconf()
        info = ServiceInfo(
            "_http._tcp.local.",
            f"{HOSTNAME}._http._tcp.local.",
            addresses=[socket.inet_aton(ip)],
            port=active_port(),
            server=f"{HOSTNAME}.local.",
        )
        zc.register_service(info)
        return zc
    except Exception as exc:  # pragma: no cover - rein optional
        print(f"  (Hinweis: mDNS-Name nicht verfügbar: {exc})")
        return None


# Nach „⬆ Jetzt aktualisieren" startet Aktualisieren.exe die App ohne neues
# Fenster (SWI_NO_BROWSER), weil das alte sich von selbst wieder verbindet.
# Kalle 09.12.2026 (2.0.44 -> 2.0.59): App aus, „startet nicht neu". Laut Log
# lief die neue App nach 12 s - nur das Fenster war weg: Edge im App-Modus war
# KIND der alten App, und der Updater beendet die App samt Kindern. Ohne
# Fenster sieht der SL nur „App zu". Darum: nach einem Update kurz warten, ob
# sich das alte Fenster meldet; kommt keins, selbst eins öffnen. Erkennung
# auch über update-stand.json („fertig" gerade eben), weil ältere Updater
# (bis 2.0.59) SWS_NACH_UPDATE noch nicht mitgeben - und genau DIE spielen
# das nächste Update ein.
NACH_UPDATE_FRIST_S = 8.0     # altes Fenster versucht es alle 1,5 s


def nach_update_gestartet(umgebung=None, stand_datei=None, jetzt=None) -> bool:
    umgebung = os.environ if umgebung is None else umgebung
    if umgebung.get("SWS_NACH_UPDATE") or umgebung.get("SWS_UPDATER_TAUSCHT"):
        return True
    stand_datei = update.STAND_DATEI if stand_datei is None else stand_datei
    try:
        import json
        stand = json.loads(stand_datei.read_text(encoding="utf-8"))
        zeit = float(stand.get("zeit") or 0)
    except Exception:  # noqa: BLE001 - keine/kaputte Datei: kein Update
        return False
    jetzt = time.time() if jetzt is None else jetzt
    return stand.get("schritt") == "fertig" and 0 <= jetzt - zeit < 180


def sl_verbunden() -> bool:
    return any(m.get("role") == "gm" for m in list(app_modul.hub.sockets.values()))


def fenster_falls_keins(server=None, frist_s: float = NACH_UPDATE_FRIST_S,
                        verbunden=sl_verbunden, oeffnen=None, warten=time.sleep,
                        uhr_mono=time.monotonic) -> bool:
    """Wartet, bis der Server läuft, dann bis ``frist_s``, ob sich ein
    SL-Fenster verbindet. Sonst eins öffnen. Rückgabe: ob geöffnet."""
    oeffnen = oeffnen or (lambda: diag.log(
        "SL-Ansicht nach Update geoeffnet: "
        + fenster.app_fenster_oeffnen(f"http://localhost:{active_port()}/")))
    start = uhr_mono()
    while server is not None and not getattr(server, "started", True) and uhr_mono() - start < 120:
        warten(0.25)
    ende = uhr_mono() + frist_s
    while uhr_mono() < ende:
        if verbunden():
            return False
        warten(0.25)
    if verbunden():
        return False
    oeffnen()
    return True


def open_browser_later(server=None) -> None:
    if os.environ.get("SWI_NO_BROWSER"):
        if nach_update_gestartet():
            threading.Thread(target=fenster_falls_keins, args=(server,), daemon=True).start()
        return

    def _open():
        time.sleep(1.2)
        diag.log("SL-Ansicht geoeffnet: " + fenster.app_fenster_oeffnen(f"http://localhost:{active_port()}/"))

    threading.Thread(target=_open, daemon=True).start()


def beenden_warnung(aufnahmen, jetzt_ms: int | None = None) -> str:
    """Text für die Nachfrage beim Beenden, "" wenn nichts dagegen spricht.
    Nur die Aufnahme zählt: der Kampf ist gespeichert und nach dem Neustart
    wieder da („Fortsetzen?"), der Ton nach dem Beenden kommt nicht wieder."""
    a = getattr(aufnahmen, "aktiv", None)
    if not a:
        return ""
    jetzt = uhr.jetzt_ms() if jetzt_ms is None else jetzt_ms
    # „aktiv" bleibt auch stehen, wenn das Fenster mitten in der Aufnahme
    # geschlossen wurde - dann kommt seit Minuten kein Ton mehr an und es gibt
    # nichts zu retten. In der Pause kommt auch nichts, die zählt aber.
    letztes = int(getattr(aufnahmen, "_letztes_stueck", 0) or a.get("start") or 0)
    if not getattr(aufnahmen, "pausiert", False) and jetzt - letztes > 3 * 60000:
        return ""
    minuten = max(0, (jetzt - int(a.get("start") or jetzt)) // 60000)
    dauer = f"{minuten // 60}:{minuten % 60:02d} h" if minuten >= 60 else f"{minuten} min"
    return (f"Die Aufnahme läuft noch (seit {dauer}).\n\n"
            "Beenden stoppt sie. Der Ton bis hierher bleibt gespeichert.\n\n"
            "Trotzdem beenden?")


def infobereich_starten(server) -> "fenster.Infobereich | None":
    """Symbol neben der Uhr (nur in der .exe ohne Konsole). Ohne Symbol gäbe
    es dort keinen Weg, die App zu beenden - dann lieber laut ins Log."""
    from .game import DATA_DIR

    def beenden():
        diag.log("Beendet ueber das Symbol im Infobereich.")
        server.should_exit = True

    symbol = fenster.Infobereich(f"http://localhost:{active_port()}/", DATA_DIR,
                                 app_modul.WEB_DIR / "static" / "icon-64.png", beenden, APP_VERSION,
                                 warnung=lambda: beenden_warnung(app_modul.aufnahmen))
    try:
        if not symbol.starten():
            diag.log("WARNUNG: Symbol im Infobereich nicht verfuegbar (pystray fehlt).")
            return None
    except Exception as fehler:
        diag.log(f"WARNUNG: Symbol im Infobereich ging nicht: {fehler}")
        return None

    def _begruessen():
        # Kurz warten: notify() vor dem Anzeigen des Symbols verpufft.
        time.sleep(3)
        symbol.hinweis("Läuft. Fenster zu? Die Handys spielen weiter – "
                       "Symbol unten rechts: Fenster öffnen, QR-Code, Beenden.")
    threading.Thread(target=_begruessen, daemon=True).start()
    return symbol


def _port_in_use(port: int) -> bool:
    """True, wenn Port bereits belegt ist (z. B. die App läuft schon)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("0.0.0.0", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def _is_our_app(port: int) -> bool:
    """Laeuft auf dem Port bereits DIESE App? (dann nicht ausweichen, sondern
    Bescheid sagen – zwei Server wuerden den Spielstand aufteilen)."""
    try:
        import json as _json
        import urllib.request
        # Ausdruecklich OHNE Proxy: manche Firmen-/Virenscanner-Proxys leiten
        # sonst auch 127.0.0.1 um, und wir halten unsere eigene App faelschlich
        # fuer ein fremdes Programm.
        oeffner = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with oeffner.open(f"http://127.0.0.1:{port}/api/info", timeout=1.5) as r:
            data = _json.loads(r.read().decode("utf-8"))
        return isinstance(data, dict) and "prettyUrl" in data and "version" in data
    except Exception:
        return False


def _reservierte_bereiche() -> str:
    """Windows kann Portbereiche fest reservieren (Hyper-V, WSL, Docker). Dann
    ist 8000 'belegt', obwohl gar kein Programm laeuft - das gehoert ins Log."""
    try:
        import subprocess
        r = subprocess.run(["netsh", "int", "ipv4", "show", "excludedportrange",
                            "protocol=tcp"], capture_output=True, text=True, timeout=6,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        zeilen = [z.strip() for z in (r.stdout or "").splitlines()
                  if z.strip() and z.strip()[0].isdigit()]
        return "; ".join(zeilen) or "keine"
    except Exception:
        return "unbekannt"


def _pick_port() -> int | None:
    """Erster freier Port aus der Kandidatenliste (8000 bevorzugt)."""
    for p in PORT_CANDIDATES:
        if not _port_in_use(p):
            return p
    return None


def _already_running(running_port: int) -> str:
    """Die App laeuft schon. Der Nutzer entscheidet: laufende oeffnen (Normalfall)
    oder trotzdem eine zweite Kopie auf einem Ausweich-Port starten.
    Rueckgabe: "zweite" oder "oeffnen"."""
    url = f"http://localhost:{running_port}/"
    if fenster.OHNE_KONSOLE:
        # Ohne schwarzes Fenster gibt es nichts zu fragen: der Normalfall ist
        # „Fenster wieder aufmachen" (Fenster zu, App lief im Infobereich weiter).
        # Eine zweite Kopie geht nur noch über START.bat/Konsole - die braucht
        # am Spieltisch praktisch nie jemand.
        if not os.environ.get("SWI_NO_BROWSER"):
            fenster.app_fenster_oeffnen(url)
        return "oeffnen"
    print()
    print("=" * 52)
    print("  Sundered Skies laeuft bereits.")
    print("=" * 52)
    print()
    print(f"  Sie ist schon gestartet und erreichbar unter:  {url}")
    print()
    print("  [Enter]     laufende App oeffnen  (das willst du meistens)")
    print("  [z] Enter   trotzdem eine ZWEITE Kopie auf einem anderen Port")
    print("              starten - Achtung: beide nutzen denselben data-Ordner,")
    print("              und die Handys muessen die NEUE Adresse scannen.")
    print()
    print("  Kein Fenster zu finden? Dann haengt sie im Hintergrund:")
    print("  Task-Manager (Strg+Shift+Esc) -> Details -> 'SunderedSkies-")
    print("  Initiative.exe' bzw. 'python.exe' beenden.")
    print()
    try:
        wahl = input("  Deine Wahl: ").strip().lower()
    except Exception:
        wahl = ""
    if wahl.startswith("z"):
        return "zweite"
    if not os.environ.get("SWI_NO_BROWSER"):
        fenster.app_fenster_oeffnen(url)
    print()
    print(f"  Geoeffnet: {url}  - dieses Fenster kann zu.")
    try:
        input("  Zum Schliessen die Eingabetaste druecken... ")
    except Exception:
        time.sleep(8)
    return "oeffnen"


def _melden_und_warten(text: str, sekunden: float) -> None:
    """Fehler beim Start zeigen: mit Konsole dort (wartet auf Enter), ohne
    Konsole als Windows-Meldung - sonst verschwände die App kommentarlos."""
    if fenster.OHNE_KONSOLE:
        fenster.meldung(text, fehler=True)
        return
    print()
    for zeile in text.splitlines():
        print("  " + zeile)
    print()
    try:
        input("  Zum Schliessen die Eingabetaste druecken... ")
    except Exception:
        time.sleep(sekunden)


def main() -> None:
    fenster.ausgaben_umleiten()
    # Windows-Konsole (cp1252) vertraegt Umlaute/Blockzeichen sonst nicht.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    konsole_entschaerfen()

    # Neue Updater-Dateien (*.neu), die Aktualisieren.exe nicht ueber sich selbst
    # schreiben konnte, jetzt einsetzen - jetzt laeuft der Updater nicht.
    # Nicht, wenn der Updater uns gerade selbst gestartet hat und sein
    # Tausch-Skript das gleich erledigt (SWS_UPDATER_TAUSCHT, „--auto"): er
    # laeuft dann noch ein paar Sekunden, und zwei wuerden dieselben Dateien
    # umbenennen.
    if getattr(sys, "frozen", False) and not os.environ.get("SWS_UPDATER_TAUSCHT"):
        try:
            import aktualisieren
            from .paths import BASE_DIR
            if aktualisieren.updater_nachziehen(BASE_DIR):
                diag.log("Updater-Dateien nachgezogen (Aktualisieren.exe)")
        except Exception as fehler:
            diag.log(f"Updater nachziehen fehlgeschlagen: {fehler}")

    # Port waehlen: 8000 bevorzugt. Belegt? -> Laeuft dort UNSERE App, brechen wir
    # ab (zwei Server wuerden den Spielstand aufteilen). Blockiert ein FREMDES
    # Programm, weichen wir auf einen anderen Port aus.
    port = PORT
    zweite_kopie = False
    if _port_in_use(PORT):
        # Laeuft die App bereits - egal auf welchem Kandidaten-Port?
        running = next((p for p in PORT_CANDIDATES if _port_in_use(p) and _is_our_app(p)), None)
        if running:
            diag.log(f"App laeuft bereits auf Port {running} - Nutzer entscheidet.")
            if _already_running(running) != "zweite":
                return
            diag.log("Nutzer startet bewusst eine zweite Kopie.")
            zweite_kopie = True
        alt = _pick_port()
        if alt is None:
            diag.log("ABBRUCH: alle Kandidaten-Ports belegt.")
            _melden_und_warten("Alle moeglichen Ports sind belegt. Bitte den Laptop neu starten.", 12)
            return
        port = alt
        print()
        if zweite_kopie:
            print(f"  ZWEITE Kopie: laeuft auf Port {port}. Die Handys muessen die")
            print("  Adresse unten neu scannen - die erste App bleibt daneben offen.")
        else:
            print(f"  Hinweis: Port {PORT} ist von einem anderen Programm belegt -")
            print(f"  die App laeuft deshalb auf Port {port}. Die Adressen unten stimmen.")
        print()
        diag.log(f"Port {PORT} fremd belegt -> Ausweich-Port {port} "
                 f"(reservierte Windows-Portbereiche: {_reservierte_bereiche()})")
    set_active_port(port)

    ip = local_ip()
    public = winnet.detect_public()   # WLAN oeffentlich? (Windows blockt dann eingehend)
    fw = winnet.rule_active()
    from .game import DATA_DIR, DATA_DIR_AUSGEWICHEN_VON
    diag.log(f"===== START v{APP_VERSION} - primaer={ip}:{port}, erkannt={all_lan_ips()}, "
             f"wlan_oeffentlich={public}, firewall_regel={fw}, daten={DATA_DIR} =====")
    if DATA_DIR_AUSGEWICHEN_VON:
        diag.log(f"ACHTUNG: '{DATA_DIR_AUSGEWICHEN_VON}' nicht beschreibbar -> "
                 f"Daten liegen jetzt in {DATA_DIR}")
    print_banner(ip)
    if "onedrive" in str(DATA_DIR).lower():
        # OneDrive synchronisiert den data-Ordner mit: es kann die JSON-Dateien
        # mitten im Speichern sperren, und "Dateien bei Bedarf" macht sie unter
        # Umstaenden zu Platzhaltern. Beides kostet im schlimmsten Fall den
        # Spielstand.
        diag.log(f"WARNUNG: Daten liegen in OneDrive ({DATA_DIR}) - Sync kann "
                 f"Speichern stoeren. Besser einen Ordner ausserhalb waehlen.")
        app_modul.START_HINWEISE.append(
            "⚠ Die App liegt in OneDrive. Der Ordner wird dann ständig synchronisiert – "
            "das kann das Speichern stören und im schlimmsten Fall den Spielstand kosten. "
            "Besser: den ganzen Ordner nach C:\\SunderedSkies\\ verschieben.")
        print("  ! Diese App liegt in OneDrive. Der Ordner wird dann staendig")
        print("    synchronisiert - das kann das Speichern stoeren und im")
        print("    schlimmsten Fall den Spielstand kosten.")
        print(r"    Besser: den ganzen Ordner nach C:\SunderedSkies\ verschieben.")
        print()

    if DATA_DIR_AUSGEWICHEN_VON:
        app_modul.START_HINWEISE.append(
            f"⚠ Der Ordner neben der App ist schreibgeschützt. Spielstand und Log liegen "
            f"deshalb hier: {DATA_DIR}. Besser: den App-Ordner auf den Desktop legen "
            f"(nicht in „Programme“ und nicht direkt aus dem Zip starten).")
        print("  ! Der Ordner neben der App ist schreibgeschuetzt. Spielstand und")
        print(f"    Log liegen deshalb hier:  {DATA_DIR}")
        print("    Besser: den App-Ordner auf den Desktop legen (nicht in")
        print("    'Programme' und nicht direkt aus dem Zip starten).")
        print()
    if public:
        print("  ! Dein WLAN ist als OEFFENTLICH eingestuft - Windows blockt dann")
        print("    eingehende Verbindungen. Wenn sich niemand verbinden kann:")
        print("    in der Spielleiter-Ansicht auf 'Firewall freigeben' klicken")
        print("    (oder WLAN auf Privat stellen).")
        print()
    umgebung_protokollieren()
    diag.log(f"Laptop wach halten: {winnet.wach_halten()}")
    netz_waechter_starten()
    zc = register_mdns(ip)
    server = uvicorn.Server(uvicorn.Config(
        app, host="0.0.0.0", port=active_port(), log_level="warning",
        ws_ping_interval=10, ws_ping_timeout=10, timeout_keep_alive=10))
    symbol = None
    if fenster.OHNE_KONSOLE:
        symbol = infobereich_starten(server)
    open_browser_later(server)
    update.pruefen_im_hintergrund()
    try:
        server.run()
    except OSError as exc:
        # Typisch: die App wurde zweimal angeklickt und beide starten gleichzeitig,
        # oder ein anderes Programm hat sich den Port in der Zwischenzeit geschnappt.
        diag.log(f"SERVER-START FEHLGESCHLAGEN auf Port {active_port()}: {exc}")
        _melden_und_warten(
            f"Der Port {active_port()} liess sich nicht belegen:\n    {exc}\n\n"
            "Meistens: die App laeuft schon (zweimal angeklickt?). Dann das\n"
            "andere Fenster benutzen. Sonst den Laptop neu starten.", 20)
    finally:
        if symbol and symbol.icon:
            try:
                symbol.icon.stop()
            except Exception:
                pass
        if zc:
            try:
                zc.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
