"""Stabilitätstest Runde 2: Verbindungsabbrüche, hängende Handys, kaputte Dateien."""
import asyncio
import json

from fastapi import WebSocketDisconnect

from server import app as A
from server import game as G


class FakeWS:
    def __init__(self, haengt=False):
        self.sent = []
        self.haengt = haengt
        self.geschlossen = False

    async def send_json(self, data):
        if self.haengt:
            await asyncio.sleep(3600)     # Handy nimmt nichts mehr an
        self.sent.append(data)

    async def close(self):
        self.geschlossen = True


def test_haengendes_handy_bremst_die_anderen_nicht(fresh_game, monkeypatch):
    """Ein Handy, dessen Leitung nichts mehr annimmt, liess vorher JEDES
    Verteilen des Spielstands haengen - der ganze Tisch stand still."""
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "hub", A.Hub())
    monkeypatch.setattr(A, "SENDE_FRIST", 0.2)
    fresh_game.players.append({"id": "plr-weg", "name": "Tessa", "connected": True})
    gut, weg = FakeWS(), FakeWS(haengt=True)

    async def ablauf():
        await A.hub.add(weg, {"role": "player", "playerId": "plr-weg"})
        await A.hub.add(gut, {"role": "player", "playerId": None})
        await asyncio.wait_for(A.hub.broadcast_state(), 2)
        await asyncio.wait_for(A.hub.broadcast_state(), 2)
        await asyncio.sleep(0)

    asyncio.run(ablauf())
    assert len(gut.sent) == 2
    assert weg not in A.hub.sockets                  # aufgegeben, verbindet sich neu
    assert fresh_game.players[0]["connected"] is False


class Leitung:
    """Handy-Leitung fuer websocket_endpoint - ohne TestClient (der braucht je
    nach Starlette-Version ein Zusatzpaket, das auf GitHub fehlt)."""
    class client:
        host = "10.0.0.5"
    query_params: dict = {}

    def __init__(self):
        self.sent = []
        self.rein = asyncio.Queue()

    async def accept(self):
        pass

    async def send_json(self, data):
        self.sent.append(data)

    async def receive_json(self):
        m = await self.rein.get()
        if m is None:
            raise WebSocketDisconnect()
        return m

    async def bis(self, typ):
        for _ in range(200):
            treffer = [m for m in self.sent if m.get("type") == typ]
            if treffer:
                return treffer[-1]
            await asyncio.sleep(0.01)
        raise AssertionError(f"kein {typ}")


def test_alte_leitung_stirbt_nach_neuverbinden_spieler_bleibt_online(fresh_game, monkeypatch):
    """Handy verbindet sich neu, BEVOR der Server die alte Leitung beerdigt.
    Deren Ende setzte den Spieler auf „offline" - obwohl er gerade spielt, und
    sein Charakter war fuer jedes andere Geraet frei."""
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "hub", A.Hub())
    fresh_game.resume_available = False

    async def ablauf():
        alt, neu = Leitung(), Leitung()
        t_alt = asyncio.create_task(A.websocket_endpoint(alt))
        await alt.rein.put({"type": "join", "name": "Tessa", "neuerCharakter": "Tessa"})
        beitritt = await alt.bis("joined")
        pid = beitritt["playerId"]
        t_neu = asyncio.create_task(A.websocket_endpoint(neu))
        await neu.rein.put({"type": "join", "name": "Tessa", "playerId": pid, "auto": True,
                            "schluessel": beitritt["schluessel"],
                            "characterId": fresh_game.roster[0]["id"]})
        await neu.bis("joined")
        await alt.rein.put(None)            # alte Leitung stirbt jetzt erst
        await t_alt
        spieler = [p for p in fresh_game.players if p["id"] == pid]
        assert spieler and spieler[0]["connected"] is True
        await neu.rein.put(None)
        await t_neu
        assert fresh_game.players[0]["connected"] is False   # jetzt wirklich weg

    asyncio.run(ablauf())


def test_kaputte_charakterliste_nimmt_die_sicherung(fresh_game):
    """Strom weg beim Speichern: roster.json voller Nullbytes. Vorher startete
    die App mit leerer Liste, und die erste Aenderung ueberschrieb auch noch die
    .bak - alle Charaktere weg."""
    for name in ("Tessa", "Korgo", "Brakk"):
        fresh_game.apply({"type": "roster_upsert", "name": name})
    G.ROSTER_FILE.write_bytes(b"\x00" * 300)

    neu = G.Game()
    assert [r["name"] for r in neu.roster] == ["Tessa", "Korgo"]   # Stand der .bak
    neu.resume_available = False
    neu.apply({"type": "roster_upsert", "name": "Vex"})
    gerettet = json.loads(G.ROSTER_FILE.with_suffix(".json.bak").read_text("utf-8"))
    assert [r["name"] for r in gerettet] == ["Tessa", "Korgo"]       # kein Muell in der .bak
    assert G.ROSTER_FILE.with_suffix(".json.kaputt").exists()


def test_leere_charakterliste_bleibt_leer(fresh_game):
    """Absichtlich geleert ist nicht kaputt: die .bak darf dann nicht zurueckkommen."""
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa"})
    fresh_game.apply({"type": "roster_delete", "id": fresh_game.roster[0]["id"]})
    assert G.Game().roster == []


def test_unlesbare_sitzung_beendet_die_fortsetzen_frage(fresh_game):
    """Sonst blieb „Fortsetzen?" stehen, Spieleraktionen zaehlten nicht, und
    gespeichert wurde den ganzen Abend nichts."""
    for kaputt in ("", "[]", "{nicht json"):
        G.SESSION_FILE.write_text(kaputt, encoding="utf-8")
        g = G.Game()
        assert g.resume_available is True
        assert g.spieler_bekannt("plr-x") is False
        assert g.resume_session() is False
        assert g.resume_available is False
        g.apply({"type": "add_npc", "name": "Ork"})
        assert json.loads(G.SESSION_FILE.read_text("utf-8"))["combatants"]


def test_import_ohne_ids_legt_beitritt_nicht_lahm(fresh_game):
    """Eine Sicherung mit Charakteren ohne ID (von Hand gebaut) liess jeden
    folgenden Beitritt mit KeyError scheitern."""
    bericht = fresh_game.import_data({"roster": [
        {"name": "Ohne ID"}, {"name": "Tessa", "id": "char-1"}, {"name": "Doppelt", "id": "char-1"}]})
    assert bericht["ok"]
    ids = [r["id"] for r in fresh_game.roster]
    assert len(set(ids)) == 3 and "char-1" in ids
    assert fresh_game.register_player("Tessa", "char-1", None) is not None


def test_notizen_gehen_auch_solange_fortsetzen_offen_ist(fresh_game, monkeypatch):
    """Nach dem Start wartet „Fortsetzen?" auf den SL - die Handys sind aber
    schon da. Vorher wurden Notizen dann still verworfen: die 👥 Notiz sah
    niemand (Kalle, 04.11.2026), die eigene war nach dem Neuladen weg."""
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "hub", A.Hub())
    for name in ("Mira", "Korgo"):
        fresh_game.apply({"type": "roster_upsert", "name": name})
    fresh_game.resume_available = True                # „Fortsetzen?" noch offen
    mira_id, korgo_id = (r["id"] for r in fresh_game.roster)

    async def ablauf():
        a, b = Leitung(), Leitung()
        ta = asyncio.create_task(A.websocket_endpoint(a))
        tb = asyncio.create_task(A.websocket_endpoint(b))
        await a.rein.put({"type": "join", "name": "Anna", "characterId": mira_id})
        await b.rein.put({"type": "join", "name": "Tim", "characterId": korgo_id})
        await a.bis("joined")
        await b.bis("joined")
        await a.rein.put({"type": "gm_action", "action": {"type": "gruppen_notiz", "op": "neu",
                          "eintrag": {"id": "g1", "text": "Treffpunkt Hafen"}}})
        await a.rein.put({"type": "gm_action", "action": {"type": "notizen_setzen",
                          "eintraege": [{"id": "n1", "text": "Rask lügt"}]}})
        for _ in range(200):
            if [e["id"] for e in b.sent[-1].get("state", {}).get("gruppenNotizen", [])] == ["g1"] \
                    and a.sent[-1].get("state", {}).get("meineNotizen"):
                break
            await asyncio.sleep(0.01)
        assert [e["text"] for e in b.sent[-1]["state"]["gruppenNotizen"]] == ["Treffpunkt Hafen"]
        assert [e["text"] for e in a.sent[-1]["state"]["meineNotizen"]] == ["Rask lügt"]
        assert b.sent[-1]["state"]["meineNotizen"] == []         # eigene bleibt privat
        # Der Kampf zählt weiter nicht: die Fortsetzen-Frage bleibt stehen.
        await a.rein.put({"type": "gm_action", "action": {"type": "reveal", "id": "x"}})
        await asyncio.sleep(0.05)
        assert fresh_game.resume_available is True
        for l, t in ((a, ta), (b, tb)):
            await l.rein.put(None)
            await t

    asyncio.run(ablauf())


def test_talente_mit_muell_in_der_liste_werden_trotzdem_gespeichert(fresh_game):
    """Nachttest 04.12.2026: Ein Objekt in der Talent-Liste (kaputter
    Handy-Stand) warf „unhashable type" - nichts wurde gespeichert."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    c = g.add_combatant_from_character(g.roster[-1], "p1")
    g.talente_setzen(c["id"], [{"x": 1}, "schnell", ["y"], "schnell", 5], True, False)
    assert g._combatant(c["id"])["talents"] == ["schnell"]
    assert g._combatant(c["id"])["gluck"] is True


def test_nachttest_0712_unendlich_und_listen_werfen_nicht(fresh_game):
    """Nachttest 07.12.2026 (Zufalls-Eingaben auf Geld/Schiff/Karte/Notizen):
    „Infinity" (liest Python aus JSON) warf OverflowError, eine Liste als
    Schiff-Feld „unhashable type". Jetzt: nichts passiert, nichts wirft."""
    from server import geld, schiff
    assert geld._ganz(float("inf")) is None
    assert schiff._ganz(float("inf")) is None
    g = fresh_game
    vorher = dict(g.schiff)
    g.apply({"type": "schiff", "plus": float("inf"), "feld": "schaden"})
    g.apply({"type": "schiff", "plus": 1, "feld": ["schaden"]})
    g.apply({"type": "schiff", "plus": 1, "feld": {}})
    assert g.schiff == vorher


def test_nachricht_mit_nan_wird_verworfen():
    """NaN/Infinity kommen nie vom Browser - so eine Nachricht erreicht das
    Spiel gar nicht erst (sonst ungültiges JSON an alle Geräte)."""
    assert A._endlich({"a": [1, 2.5, {"b": "x"}], "c": None})
    assert not A._endlich({"action": {"anzahl": float("inf")}})
    assert not A._endlich([{"x": [float("nan")]}])


def test_nachttest_0712b_liste_als_id_legt_den_stand_nicht_lahm(fresh_game):
    """Eine Liste als „id" landete per roster_upsert im Spielstand - danach
    scheiterte jedes Verteilen des Stands und das Fortsetzen (unhashable)."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "id": ["x", {"a": 1}], "name": "Müll"})
    g.apply({"type": "group_create", "ids": -5})
    g.apply({"type": "add_npc", "name": -5})
    g.apply({"type": "message", "text": 1e308})
    g.apply({"type": "bestiary_upsert", "name": {"x": 1}})
    assert all(isinstance(r["id"], str) for r in g.roster)
    json.dumps(g.snapshot(), allow_nan=False)
    json.dumps(g.snapshot(fuer_spieler=True), allow_nan=False)
    g.save_session()
    assert G.Game().resume_session() in (True, False)


def test_beitritt_mit_zahl_als_name_wirft_nicht(fresh_game, monkeypatch):
    monkeypatch.setattr(A, "game", fresh_game)
    monkeypatch.setattr(A, "hub", A.Hub())
    fehler = []
    monkeypatch.setattr(A.diag, "log", lambda s: fehler.append(s) if "FEHLER" in s else None)
    fresh_game.resume_available = False

    async def ablauf():
        l = Leitung()
        t = asyncio.create_task(A.websocket_endpoint(l))
        await l.rein.put({"type": "join", "name": 5, "neuerCharakter": ["x"]})
        await l.bis("joinError")
        await l.rein.put(None)
        await t

    asyncio.run(ablauf())
    assert not fehler
