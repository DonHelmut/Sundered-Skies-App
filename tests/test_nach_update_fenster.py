"""Nach „⬆ Jetzt aktualisieren" muss wieder ein SL-Fenster da sein.

Kalle 09.12.2026 (2.0.44 -> 2.0.59): App aus, „startet nicht neu". Die neue
App lief laut Log, aber ohne Fenster: das alte (Edge, Kind der App) war mit
beendet worden, und nach einem Update öffnet die App bewusst keins.
"""
import json

from server import run


def test_nach_update_erkannt_ueber_umgebung(tmp_path):
    leer = tmp_path / "fehlt.json"
    assert run.nach_update_gestartet({"SWS_NACH_UPDATE": "1"}, leer)
    assert run.nach_update_gestartet({"SWS_UPDATER_TAUSCHT": "1"}, leer)
    assert not run.nach_update_gestartet({}, leer)


def test_nach_update_erkannt_ueber_stand_datei(tmp_path):
    # Ältere Updater (bis 2.0.59) geben SWS_NACH_UPDATE nicht mit.
    datei = tmp_path / "update-stand.json"
    datei.write_text(json.dumps({"schritt": "fertig", "neu": "2.0.60", "zeit": 1000.0}))
    assert run.nach_update_gestartet({}, datei, jetzt=1010.0)
    assert not run.nach_update_gestartet({}, datei, jetzt=5000.0)      # altes „fertig"
    datei.write_text(json.dumps({"schritt": "laden", "zeit": 1000.0}))
    assert not run.nach_update_gestartet({}, datei, jetzt=1010.0)
    datei.write_text("[kaputt")
    assert not run.nach_update_gestartet({}, datei, jetzt=1010.0)


class _Uhr:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def warten(self, s):
        self.t += s


def test_fenster_oeffnen_wenn_altes_nicht_kommt():
    uhr, geoeffnet = _Uhr(), []
    assert run.fenster_falls_keins(None, 8, verbunden=lambda: False,
                                   oeffnen=lambda: geoeffnet.append(1),
                                   warten=uhr.warten, uhr_mono=uhr)
    assert geoeffnet == [1] and uhr.t >= 8


def test_kein_zweites_fenster_wenn_altes_sich_meldet():
    uhr, geoeffnet = _Uhr(), []
    assert not run.fenster_falls_keins(None, 8, verbunden=lambda: uhr.t > 2,
                                       oeffnen=lambda: geoeffnet.append(1),
                                       warten=uhr.warten, uhr_mono=uhr)
    assert geoeffnet == []


def test_frist_zaehlt_erst_ab_server_bereit():
    class Server:
        started = False
    server, uhr, geoeffnet = Server(), _Uhr(), []

    def warten(s):
        uhr.warten(s)
        if uhr.t >= 20:
            server.started = True
    # Altes Fenster meldet sich 3 s nach Serverstart (t=23): kein zweites.
    assert not run.fenster_falls_keins(server, 8, verbunden=lambda: uhr.t > 23,
                                       oeffnen=lambda: geoeffnet.append(1),
                                       warten=warten, uhr_mono=uhr)
    assert geoeffnet == []


def test_sl_verbunden_liest_hub(monkeypatch):
    monkeypatch.setattr(run.app_modul.hub, "sockets", {object(): {"role": "player"}})
    assert not run.sl_verbunden()
    monkeypatch.setattr(run.app_modul.hub, "sockets", {object(): {"role": "gm"}})
    assert run.sl_verbunden()
