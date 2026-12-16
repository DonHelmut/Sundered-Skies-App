"""WebSocket-Nachrichtenverarbeitung: Heartbeat + Robustheit gegen Unsinn."""
import asyncio

from server import app as A


class FakeWS:
    """Minimaler WebSocket-Ersatz, der gesendete Nachrichten mitschreibt."""
    def __init__(self):
        self.sent = []

    async def send_json(self, data):
        self.sent.append(data)


def test_ping_returns_pong():
    ws = FakeWS()
    meta = {"role": "gm", "playerId": None}
    asyncio.run(A.handle_message(ws, meta, {"type": "ping"}))
    assert ws.sent == [{"type": "pong"}]


def test_unknown_message_does_not_crash_or_send():
    ws = FakeWS()
    meta = {"role": "gm", "playerId": None}
    # Darf weder werfen noch etwas an den Client schicken.
    asyncio.run(A.handle_message(ws, meta, {"type": "totaler_quatsch", "x": 1}))
    assert ws.sent == []


def test_ping_ignores_extra_fields():
    ws = FakeWS()
    meta = {"role": "player", "playerId": None}
    asyncio.run(A.handle_message(ws, meta, {"type": "ping", "junk": [1, 2, 3]}))
    assert ws.sent == [{"type": "pong"}]


def test_clientlog_is_swallowed_and_silent():
    # Handy-Ausfall-Meldung: darf nichts an den Client senden und nicht crashen.
    ws = FakeWS()
    meta = {"role": "player", "playerId": None, "ip": "192.168.0.5"}
    asyncio.run(A.handle_message(ws, meta, {"type": "clientlog", "event": "wieder verbunden", "gapMs": 8200}))
    assert ws.sent == []


def test_stilles_wiederbeitreten_nur_fuer_bekannte_geraete(fresh_game, monkeypatch):
    """Ein Browser mit gemerkter ID aus einer anderen Installation darf nicht
    ungefragt als Gast auftauchen – ein bekanntes Gerät kommt wieder rein."""
    monkeypatch.setattr(A, "game", fresh_game)
    ws = FakeWS()
    meta = {"role": "player", "playerId": None, "ip": "10.0.0.5"}
    fremd = {"type": "join", "name": "Probe Schnell", "characterId": None, "playerId": "plr-alt", "auto": True}
    asyncio.run(A.handle_message(ws, meta, fremd))
    assert ws.sent[-1] == {"type": "joinError", "grund": "unbekannt", "message": ""}
    assert fresh_game.combatants == [] and fresh_game.players == []

    # Von Hand beitreten (ohne auto) geht, und danach klappt auch das stille Wiederkommen.
    fresh_game.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    fremd["characterId"] = fresh_game.roster[-1]["id"]
    asyncio.run(A.handle_message(ws, meta, {**fremd, "auto": False}))
    assert ws.sent[-1]["type"] == "joined"
    pid, schluessel = ws.sent[-1]["playerId"], ws.sent[-1]["schluessel"]
    ws2 = FakeWS()
    asyncio.run(A.handle_message(ws2, {"role": "player", "playerId": None, "ip": "10.0.0.5"},
                                 {**fremd, "playerId": pid, "schluessel": schluessel}))
    assert ws2.sent[-1] == {"type": "joined", "playerId": pid, "schluessel": schluessel}


def test_spieler_setzt_nur_die_eigene_rueckseite(fresh_game, monkeypatch):
    """Die ID kommt vom Server: ein Handy kann nicht die Rückseite eines
    anderen Spielers umstellen, auch wenn es dessen ID schickt."""
    monkeypatch.setattr(A, "game", fresh_game)
    fresh_game.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    korgo, tessa = fresh_game.roster[-2], fresh_game.roster[-1]
    ich = fresh_game.add_combatant_from_character(korgo, "plr-ich")
    andere = fresh_game.add_combatant_from_character(tessa, "plr-andere")
    meta = {"role": "player", "playerId": "plr-ich", "ip": "10.0.0.5"}
    asyncio.run(A.handle_message(FakeWS(), meta, {"type": "gm_action", "action": {
        "type": "set_figur_rueckseite", "id": andere["id"], "wert": "profil"}}))
    assert ich["rueckseite"] == "profil" and andere["rueckseite"] is None


def test_beitritt_ohne_charakter_abgelehnt(fresh_game, monkeypatch):
    """Kein „Nur zuschauen"/Gast mehr: ohne Charakter wird niemand Figur."""
    monkeypatch.setattr(A, "game", fresh_game)
    ws = FakeWS()
    meta = {"role": "player", "playerId": None, "ip": "10.0.0.6"}
    asyncio.run(A.handle_message(ws, meta, {"type": "join", "name": "Gast", "characterId": None, "playerId": None}))
    assert ws.sent[-1]["type"] == "joinError" and ws.sent[-1]["grund"] == "ohne-charakter"
    assert ws.sent[-1]["message"]
    assert fresh_game.combatants == [] and fresh_game.players == []


def test_stilles_wiederbeitreten_ohne_charakter_ohne_meldung(fresh_game, monkeypatch):
    """Bekanntes Geraet ohne Figur und ohne Charakter-ID (z. B. Charakter
    vergessen): zurueck zur Auswahl, aber ohne Fehlermeldung."""
    monkeypatch.setattr(A, "game", fresh_game)
    fresh_game.players.append({"id": "plr-da", "name": "Stefan", "connected": False, "characterId": None})
    ws = FakeWS()
    meta = {"role": "player", "playerId": None, "ip": "10.0.0.7"}
    asyncio.run(A.handle_message(ws, meta, {"type": "join", "name": "Stefan", "characterId": None,
                                            "playerId": "plr-da", "auto": True}))
    assert ws.sent[-1] == {"type": "joinError", "grund": "ohne-charakter", "message": ""}
    assert fresh_game.combatants == []


def test_broadcast_fluestern_nur_an_ziel_handy(fresh_game, monkeypatch):
    """Jedes Handy bekommt seine eigene Nachrichtenliste - Geflüstertes an
    Spieler A landet nicht bei Spieler B oder am TV."""
    monkeypatch.setattr(A, "game", fresh_game)
    hub = A.Hub()
    a, b, tv, gm = FakeWS(), FakeWS(), FakeWS(), FakeWS()
    hub.sockets = {a: {"role": "player", "playerId": "plr-a"}, b: {"role": "player", "playerId": "plr-b"},
                   tv: {"role": "tv", "playerId": None}, gm: {"role": "gm", "playerId": None}}
    fresh_game.apply({"type": "message", "target": "plr-a", "text": "Psst"})
    asyncio.run(hub.broadcast_state())
    hat = lambda ws: any(m["text"] == "Psst" for m in ws.sent[-1]["state"]["messages"])
    assert hat(a) and hat(gm)
    assert not hat(b) and not hat(tv)


def test_nachgereichte_aktion_bucht_nur_einmal(fresh_game, monkeypatch):
    """Nach einem WLAN-Aussetzer schickt das Handy alles nach, worauf keine
    Antwort mehr kam - auch was doch noch durchging. Gleiche Kennung „aid"
    = schon erledigt: „10 Funken in die Kasse" bucht nicht zweimal
    (Nachtlauf 2, 16.12.2026)."""
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "_ERLEDIGT", type(A._ERLEDIGT)())
    fresh_game.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    korgo = fresh_game.roster[-1]
    fresh_game.add_combatant_from_character(korgo, "plr-ich")
    fresh_game.apply({"type": "geld", "was": "geben", "art": "funken", "anzahl": 100, "ziele": [korgo["id"]]})
    meta = {"role": "player", "playerId": "plr-ich", "ip": "10.0.0.5"}
    zahlen = {"type": "gm_action", "aid": "k1abc", "action": {
        "type": "geld", "was": "einlegen", "art": "funken", "anzahl": 10}}
    for _ in range(2):
        ws = FakeWS()
        asyncio.run(A.handle_message(ws, meta, zahlen))
    assert fresh_game.gruppenkasse["stand"]["funken"] == 10
    assert korgo["geld"]["funken"] == 90
    assert ws.sent and ws.sent[-1]["type"] == "state"     # Handy bekommt trotzdem den Stand
    # Neue Kennung = neue Aktion; ohne Kennung (altes Handy) wie bisher.
    asyncio.run(A.handle_message(FakeWS(), meta, {**zahlen, "aid": "k1abd"}))
    asyncio.run(A.handle_message(FakeWS(), meta, {k: v for k, v in zahlen.items() if k != "aid"}))
    assert fresh_game.gruppenkasse["stand"]["funken"] == 30
