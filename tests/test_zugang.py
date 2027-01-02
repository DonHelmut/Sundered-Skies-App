"""Zugang von außen (Domain/Tunnel): Einladungslink, Cookie, nie SL.

Kernsatz (Kalle 02.01.2027): nur Verbesserungen - ohne Tunnel-Anzeichen darf
sich NICHTS ändern (Heim-WLAN, SL am Laptop, Aufnahme, Updater)."""
import json

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from server import zugang
from server import app as appmod

DOMAIN = "pnp-stammtisch.beispiel.de"
TUNNEL = {"host": DOMAIN, "cf-ray": "abc-FRA", "cf-connecting-ip": "203.0.113.7",
          "cf-visitor": '{"scheme":"https"}'}


@pytest.fixture
def z(tmp_path, monkeypatch):
    monkeypatch.setattr(zugang, "ZUGANG_DATEI", tmp_path / "zugang.json")
    zugang.zuruecksetzen()
    yield zugang
    zugang.zuruecksetzen()


def wlan(client=("192.168.1.20", 5000)):
    return TestClient(appmod.app, client=client, follow_redirects=False)


def laptop():
    return TestClient(appmod.app, client=("127.0.0.1", 5000), follow_redirects=False,
                      base_url="http://localhost")


def tunnel():
    """Wie cloudflared: Anfrage kommt von 127.0.0.1, mit Host der Domain."""
    return TestClient(appmod.app, client=("127.0.0.1", 5000), follow_redirects=False,
                      base_url=f"http://{DOMAIN}")


# --- Reiner Zusatz: ohne Domain/Tunnel bleibt alles wie heute -----------------

def test_wlan_ohne_domain_offen(z):
    c = wlan()
    assert c.get("/").status_code == 200
    assert c.get("/api/info").status_code == 200
    assert c.get("/static/manifest.json").json()["start_url"] == "/"


def test_wlan_mit_eingerichteter_domain_bleibt_offen(z):
    z.adresse_setzen(DOMAIN)
    c = wlan()
    assert c.get("/").status_code == 200
    assert c.get("/static/manifest.json").json()["start_url"] == "/"
    with c.websocket_connect("/ws") as ws:
        assert ws.receive_json()["type"] == "hello"


def test_wlan_fremder_hostname_bleibt_offen(z):
    """Router-Namen wie laptop.fritz.box dürfen nicht plötzlich gesperrt sein."""
    z.adresse_setzen(DOMAIN)
    c = TestClient(appmod.app, client=("192.168.1.20", 1), base_url="http://laptop.fritz.box")
    assert c.get("/").status_code == 200


def test_laptop_bleibt_spielleiter(z):
    z.adresse_setzen(DOMAIN)
    assert laptop().get("/api/gm-token").json() == {"gm": True}
    with laptop().websocket_connect("/ws", headers={"host": "localhost"}) as ws:
        assert ws.receive_json()["role"] == "gm"


# --- Von außen: nur mit Link oder gemerktem Gerät ---------------------------

def test_tunnel_ohne_link_kein_zutritt(z):
    z.adresse_setzen(DOMAIN)
    r = tunnel().get("/", headers=TUNNEL)
    assert r.status_code == 403 and "Kein Zutritt" in r.text
    assert tunnel().get("/api/info", headers=TUNNEL).status_code == 403
    assert tunnel().get("/uploads/x.png", headers=TUNNEL).json() == {"error": "kein_zutritt"}


def test_cloudflare_kopf_reicht_auch_ohne_domain_einstellung(z):
    """Tunnel vor der App-Einstellung eingerichtet: trotzdem geschlossen."""
    r = wlan(("127.0.0.1", 1)).get("/", headers={"cf-ray": "x"})
    assert r.status_code == 403


def test_link_setzt_geraet_dauerhaft(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    r = c.get(f"/?e={z.token()}&x=1", headers=TUNNEL)
    assert r.status_code == 303 and r.headers["location"] == "/?x=1"
    set_cookie = r.headers["set-cookie"]
    assert "HttpOnly" in set_cookie and "SameSite=Lax" in set_cookie and "Secure" in set_cookie
    assert "Max-Age=31536000" in set_cookie
    assert z.token() not in set_cookie            # Abdruck, nicht der Link selbst
    cookie = set_cookie.split(";")[0]
    r2 = c.get("/", headers={**TUNNEL, "cookie": cookie})
    assert r2.status_code == 200
    with c.websocket_connect("/ws", headers={**TUNNEL, "cookie": cookie}) as ws:
        assert ws.receive_json()["role"] == "player"        # nie SL


def test_falscher_link_und_falsches_cookie(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    assert c.get("/?e=falsch", headers=TUNNEL).status_code == 403
    assert c.get("/", headers={**TUNNEL, "cookie": "ss_zugang=falsch"}).status_code == 403
    assert c.get("/", headers={**TUNNEL, "cookie": "muell;;=="}).status_code == 403


def test_websocket_ohne_zugang_zu(z):
    z.adresse_setzen(DOMAIN)
    with pytest.raises(WebSocketDisconnect):
        with tunnel().websocket_connect("/ws", headers=TUNNEL):
            pass


def test_nur_bilder_und_schrift_oeffentlich(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    assert c.get("/static/icon-192.png", headers=TUNNEL).status_code == 200
    assert c.get("/static/style.css", headers=TUNNEL).status_code == 200
    assert c.get("/static/app.js", headers=TUNNEL).status_code == 403
    assert c.get("/static/manifest.json", headers=TUNNEL).status_code == 403


def test_manifest_traegt_link_nur_am_iphone(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    h = {**TUNNEL, "cookie": f"ss_zugang={z.cookie_wert()}"}
    iphone = c.get("/static/manifest.json", headers={**h, "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0)"}).json()
    assert iphone["start_url"] == f"/?e={z.token()}" and iphone["display"] == "standalone"
    android = c.get("/static/manifest.json", headers={**h, "user-agent": "Mozilla/5.0 (Linux; Android 15)"}).json()
    assert android["start_url"] == "/"


def test_erneuern_sperrt_alte_geraete(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    alt = c.get(f"/?e={z.token()}", headers=TUNNEL).headers["set-cookie"].split(";")[0]
    alter_link = z.token()
    z.erneuern()
    assert c.get("/", headers={**TUNNEL, "cookie": alt}).status_code == 403
    assert c.get(f"/?e={alter_link}", headers=TUNNEL).status_code == 403
    assert c.get(f"/?e={z.token()}", headers=TUNNEL).status_code == 303


def test_viele_alte_links_sperren_niemanden_aus(z):
    """Am Tisch teilen sich alle Handys eine Absender-Adresse."""
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    for _ in range(50):
        assert c.get("/?e=falsch", headers=TUNNEL).status_code == 403
    assert c.get(f"/?e={z.token()}", headers=TUNNEL).status_code == 303


def test_umlaute_im_link_und_cookie_sind_kein_absturz(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    assert c.get("/?e=%C3%BC%F0", headers=TUNNEL).status_code == 403
    assert c.get("/", headers={**TUNNEL, "cookie": b"ss_zugang=\xfc\xfc"}).status_code == 403


def test_link_leitet_nie_auf_fremde_seite(z):
    z.adresse_setzen(DOMAIN)
    for pfad in ("//fremd.de", "/%5Cfremd.de", "/%0d%0aX-Boese:1", "/%2F%2Ffremd.de"):
        r = tunnel().get(f"http://{DOMAIN}{pfad}?e={z.token()}", headers=TUNNEL)
        ziel = r.headers["location"]
        assert r.status_code == 303 and ziel[0] == "/" and ziel[1:2] not in ("/", "\\"), ziel
        assert "x-boese" not in r.headers


def test_fremder_name_vom_laptop_selbst_ist_von_aussen(z):
    """Ohne jeden Cloudflare-Kopf und ohne Einstellung: so liefert ein Tunnel ab."""
    r = tunnel().get("/")
    assert r.status_code == 403
    for host in ("localhost:8000", "127.0.0.1:8000", "[::1]:8000", "pnp.local:8000", "192.168.1.5:8000", "laptop"):
        c = TestClient(appmod.app, client=("127.0.0.1", 1))
        assert c.get("/", headers={"host": host}).status_code == 200, host


def test_host_mit_port_gross_und_punkt(z):
    z.adresse_setzen(DOMAIN)
    for host in (DOMAIN + ":443", DOMAIN.upper(), DOMAIN + "."):
        assert wlan().get("/", headers={"host": host}).status_code == 403, host


def test_ohne_benutzung_keine_datei(z):
    wlan().get("/")
    laptop().get("/api/zugang")
    assert not zugang.ZUGANG_DATEI.exists()


def test_platte_voll_alter_link_gilt_weiter(z, monkeypatch):
    """Sonst wäre der gesperrte Link nach dem Neustart wieder offen."""
    z.adresse_setzen(DOMAIN)
    alt = z.token()
    monkeypatch.setattr(zugang, "_speichern", lambda stand: False)
    assert laptop().post("/api/zugang/erneuern").status_code == 507
    assert laptop().post("/api/zugang/adresse", json={"adresse": "x.de"}).status_code == 507
    assert z.token() == alt and z.adresse() == DOMAIN


def test_gesperrte_datei_wirft_niemanden_raus(z, monkeypatch):
    z.adresse_setzen(DOMAIN)
    alt = z.token()
    zugang.zuruecksetzen()
    def gesperrt(self, *a, **k):
        raise PermissionError("gesperrt")
    with monkeypatch.context() as m:
        m.setattr(type(zugang.ZUGANG_DATEI), "read_text", gesperrt)
        assert tunnel().get(f"/?e={alt}", headers=TUNNEL).status_code == 403
    assert z.token() == alt and z.adresse() == DOMAIN


def test_neuer_link_trennt_offene_handys(z):
    z.adresse_setzen(DOMAIN)
    with TestClient(appmod.app, client=("127.0.0.1", 1), base_url="http://localhost") as c:
        cookie = f"ss_zugang={z.cookie_wert()}"
        with c.websocket_connect("/ws", headers={**TUNNEL, "cookie": cookie}) as aussen, \
                c.websocket_connect("/ws", headers={"host": "localhost"}) as sl:
            for ws in (aussen, sl):
                assert ws.receive_json()["type"] == "hello" and ws.receive_json()["type"] == "state"
            assert c.post("/api/zugang/erneuern").status_code == 200
            with pytest.raises(WebSocketDisconnect):
                while True:
                    aussen.receive_json()
            sl.send_json({"type": "ping"})
            assert sl.receive_json()["type"] in ("pong", "state")


# --- Nie SL über den Tunnel --------------------------------------------------

def test_tunnel_ist_nie_spielleiter_auch_mit_gueltigem_geraet(z):
    z.adresse_setzen(DOMAIN)
    c = tunnel()
    cookie = c.get(f"/?e={z.token()}", headers=TUNNEL).headers["set-cookie"].split(";")[0]
    h = {**TUNNEL, "cookie": cookie}
    assert c.get("/api/gm-token", headers=h).status_code == 403
    assert c.get("/api/zugang", headers=h).status_code == 403
    assert c.post("/api/zugang/erneuern", headers=h).status_code == 403
    assert c.post("/api/zugang/adresse", json={"adresse": "x.de"}, headers=h).status_code == 403
    assert c.get("/api/zugang/qr.png", headers=h).status_code == 403
    assert c.get("/api/update", headers=h).status_code == 403


def test_spielleiter_kopf_der_domain_am_laptop_reicht_nicht(z):
    """Tunnel-Köpfe an einer Loopback-Anfrage: nicht SL."""
    r = laptop().get("/api/gm-token", headers={"cf-ray": "x"})
    assert r.status_code == 403


# --- SL-Routen am Laptop -----------------------------------------------------

def test_sl_adresse_und_link(z):
    c = laptop()
    assert c.get("/api/zugang").json() == {"adresse": "", "link": None}
    assert c.get("/api/zugang/qr.png").status_code == 404
    r = c.post("/api/zugang/adresse", json={"adresse": f"https://{DOMAIN.upper()}/irgendwas"})
    assert r.json()["adresse"] == DOMAIN
    assert r.json()["link"] == f"https://{DOMAIN}/?e={z.token()}"
    assert c.get("/api/zugang/qr.png").headers["content-type"] == "image/png"
    alt = z.token()
    assert c.post("/api/zugang/erneuern").json()["link"].endswith(z.token()) and z.token() != alt
    assert c.post("/api/zugang/adresse", json={"adresse": ""}).json() == {"adresse": "", "link": None}


@pytest.mark.parametrize("müll", ["kein host", "a", "-x.de", "x..de", "http://", 5, None, ["a.de"], "a" * 300 + ".de"])
def test_adresse_muell_wird_abgelehnt(z, müll):
    r = laptop().post("/api/zugang/adresse", json={"adresse": müll})
    assert r.status_code in (400, 200)
    if r.status_code == 200:
        assert r.json()["adresse"] == ""          # leer = aus, sonst nichts gesetzt


def test_wlan_handy_kommt_an_sl_routen_nicht(z):
    c = wlan()
    assert c.get("/api/zugang").status_code == 403
    assert c.post("/api/zugang/erneuern").status_code == 403


def test_datei_kaputt_wird_neu_angelegt(z, tmp_path):
    for inhalt in ("[1,2]", "null", "{", '{"token": 5, "adresse": ["x"]}', ""):
        (tmp_path / "zugang.json").write_text(inhalt, encoding="utf-8")
        zugang.zuruecksetzen()
        assert len(zugang.token()) >= 20 and zugang.adresse() == ""
        json.loads((tmp_path / "zugang.json").read_text(encoding="utf-8"))


def test_token_bleibt_ueber_neustart(z):
    t = z.token()
    z.adresse_setzen(DOMAIN)
    zugang.zuruecksetzen()
    assert z.token() == t and z.adresse() == DOMAIN
