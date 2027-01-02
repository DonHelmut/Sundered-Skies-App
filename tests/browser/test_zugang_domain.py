"""Der ganze Weg wie am Spielabend: Handy -> https-Domain -> Tunnel -> App.

Statt Cloudflare steht hier ein kleiner TLS-Durchreicher auf 127.0.0.1. Er fügt
keine Cloudflare-Köpfe hinzu: die App muss auch so merken, dass das nicht der
Laptop ist (strenger als in echt)."""
import asyncio
import shutil
import ssl
import subprocess
import threading

import pytest

from conftest import _chromium_pfad
from test_zugang_sl import _link, _post

NAME = "pnp.beispiel.test"


async def _pumpen(leser, schreiber):
    try:
        while daten := await leser.read(65536):
            schreiber.write(daten)
            await schreiber.drain()
    except OSError:
        pass
    finally:
        schreiber.close()


@pytest.fixture
def domain(tisch, tmp_path):
    if not shutil.which("openssl"):
        pytest.skip("openssl fehlt")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
                    "-subj", f"/CN={NAME}", "-keyout", str(tmp_path / "k.pem"), "-out", str(tmp_path / "c.pem")],
                   check=True, capture_output=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(tmp_path / "c.pem", tmp_path / "k.pem")
    schleife = asyncio.new_event_loop()

    async def bedienen(leser, schreiber):
        innen_l, innen_s = await asyncio.open_connection("127.0.0.1", tisch.server.port)
        await asyncio.gather(_pumpen(leser, innen_s), _pumpen(innen_l, schreiber))

    # Eigener Faden: im Testfaden läuft schon die Schleife von Playwright.
    threading.Thread(target=schleife.run_forever, daemon=True).start()
    lauscher = asyncio.run_coroutine_threadsafe(
        asyncio.start_server(bedienen, "127.0.0.1", 0, ssl=tls), schleife).result(10)
    port = lauscher.sockets[0].getsockname()[1]
    b = tisch.browser.browser_type.launch(executable_path=_chromium_pfad(),
                                          # --no-proxy-server: der Name gilt nur hier, kein Proxy kennt ihn.
                                          args=[f"--host-resolver-rules=MAP {NAME} 127.0.0.1", "--no-proxy-server"])
    ctx = b.new_context(ignore_https_errors=True, viewport={"width": 390, "height": 844},
                        is_mobile=True, has_touch=True)
    yield ctx.new_page(), f"https://{NAME}:{port}"
    b.close()
    schleife.call_soon_threadsafe(schleife.stop)


def test_handy_ueber_die_domain(tisch, domain):
    seite, url = domain
    _post(tisch, "api/zugang/adresse", {"adresse": NAME})
    assert seite.goto(url + "/").status == 403
    assert "Kein Zutritt" in seite.inner_text("body")

    frage = _link(tisch).split("/?")[1]
    seite.goto(f"{url}/?{frage}")
    seite.wait_for_function("() => App.state && App.role === 'player'", timeout=15000)
    assert seite.url == url + "/"                         # Link steht nicht mehr oben
    assert "Flugmodus" not in seite.inner_text("body")    # Mobilfunk ist hier richtig
    assert seite.evaluate("fetch('/api/gm-token').then(r => r.status)") == 403

    # Ohne Link wieder da (Gerät gemerkt).
    seite.goto(url + "/")
    seite.wait_for_function("() => App.state && App.role === 'player'", timeout=15000)

    # Neuer Link: das offene Handy fliegt raus und sieht, warum.
    _post(tisch, "api/zugang/erneuern")
    seite.get_by_text("Kein Zutritt").wait_for(timeout=15000)
    seite.goto(f"{url}/?{_link(tisch).split('/?')[1]}")
    seite.wait_for_function("() => App.state && App.role === 'player'", timeout=15000)
