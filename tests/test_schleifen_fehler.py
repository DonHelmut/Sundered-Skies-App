"""Windows-Rauschen: hart gekappte Handy-Verbindung (ConnectionResetError)
landet nicht als Traceback im Log, alles andere schon (CI 14.12.2026)."""
import asyncio, logging
from server.app import _schleifen_fehler
def test():
    loop = asyncio.new_event_loop()
    gerufen = []
    loop.default_exception_handler = lambda k: gerufen.append(k)
    _schleifen_fehler(loop, {"message": "x", "exception": ConnectionResetError(10054)})
    assert not gerufen
    _schleifen_fehler(loop, {"message": "y", "exception": ValueError()})
    assert len(gerufen) == 1
    loop.close()
