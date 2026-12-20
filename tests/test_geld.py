"""Geldbörse je Charakter + Gruppenkasse (18.11.2026): Fater + Geld in Stufen.
Lose gibt es seit 04.12.2026 nicht mehr (Kalle: „nimm Lose ganz raus")."""
import json

from server import geld as G
from server.game import Game


def _zwei(g):
    g.apply({"type": "roster_upsert", "id": "char_mira", "name": "Mira", "isWildCard": True})
    g.apply({"type": "roster_upsert", "id": "char_korgo", "name": "Korgo", "isWildCard": True})
    mira = g.register_player("Anna", "char_mira", None)
    korgo = g.register_player("Tim", "char_korgo", None)
    fig = lambda n: next(c for c in g.combatants if c["name"] == n)["id"]  # noqa: E731
    return mira, korgo, fig("Mira"), fig("Korgo")


def _gib(g, char, art, anzahl, wofuer=""):
    """Neues Geld kommt nur vom SL (Spieler können sich nichts selbst geben)."""
    g.apply({"type": "geld", "was": "geben", "ziele": [char], "art": art, "anzahl": anzahl, "wofuer": wofuer})


def _stand(g, pid):
    return g.geld_fuer(pid)["stand"]


def test_spieler_kann_sich_kein_geld_geben(fresh_game):
    """Kalle 20.11.2026: „Spieler können sich selber Geld geben - macht keinen
    Sinn." Weder das alte „einstecken" noch SL-Aktionen gehen vom Handy."""
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    for a in ({"was": "einstecken", "art": "muenzen", "anzahl": 340},
              {"was": "einstecken", "art": "dreher", "anzahl": 3},
              {"was": "einstecken", "art": "fater", "anzahl": 1},
              {"was": "geben", "ziele": ["char_mira"], "art": "fater", "anzahl": 1},
              {"was": "herausnehmen", "art": "muenzen", "anzahl": 5},   # Kasse leer
              {"was": "einlegen", "art": "muenzen", "anzahl": -5}):     # „negativ einlegen"
        assert not g.geld_spieler(m, a), a
    assert _stand(g, mira["id"]) == G.leerer_stand()
    assert g.gruppenkasse["stand"] == G.leerer_stand()


def test_spieler_aktion_geld_geht_nicht_an_geld_sl():
    """Über den WebSocket landet „type: geld" vom Handy nur in geld_spieler,
    nie in Game.apply (dort wäre es das SL-„geben")."""
    import inspect
    from server import app
    quelle = inspect.getsource(app)
    block = quelle[quelle.index('if atype == "geld":'):][:400]
    assert "game.geld_spieler(" in block and "game.apply(" not in block


def test_bezahlen_und_nie_ins_minus(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "splitter", 3, wofuer="Lohn")
    _gib(g, "char_mira", "funken", 40, wofuer="Lohn")
    _gib(g, "char_mira", "dreher", 3)
    _gib(g, "char_mira", "fater", 1)
    assert g.geld_spieler(m, {"was": "bezahlen", "art": "dreher", "anzahl": 2, "wofuer": "Ersatzsegel"})
    assert g.geld_spieler(m, {"was": "bezahlen", "art": "funken", "anzahl": 24, "wofuer": "Tanken"})
    s = _stand(g, mira["id"])
    assert s == {"fater": 1, "funken": 16, "splitter": 3, "dreher": 1, "schicksal": 0}
    # Stufen bleiben getrennt: 54 Funken gehen nicht, obwohl 3 Splitter da sind.
    assert not g.geld_spieler(m, {"was": "bezahlen", "art": "funken", "anzahl": 54})
    # Mehr bezahlen als da ist: nichts passiert.
    assert not g.geld_spieler(m, {"was": "bezahlen", "art": "dreher", "anzahl": 2})
    assert not g.geld_spieler(m, {"was": "bezahlen", "art": "fater", "anzahl": 2})
    assert _stand(g, mira["id"]) == s
    assert g.geld_spieler(m, {"was": "bezahlen", "art": "dreher", "anzahl": 1})
    assert _stand(g, mira["id"])["dreher"] == 0
    vl = g.geld_fuer(mira["id"])["verlauf"]
    assert [e["n"] for e in vl] == [3, 40, 3, 1, -2, -24, -1]
    assert vl[4]["wofuer"] == "Ersatzsegel" and vl[4]["art"] == "dreher" and vl[4]["von"] == "Mira"
    assert _stand(g, korgo["id"]) == G.leerer_stand()


def test_unsinn_wird_abgelehnt(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "muenzen", 10)
    for a in ({"was": "bezahlen", "art": "gold", "anzahl": 1},
              {"was": "bezahlen", "art": "muenzen", "anzahl": 0},
              {"was": "bezahlen", "art": "muenzen", "anzahl": -5},
              {"was": "bezahlen", "art": "muenzen", "anzahl": 1.5},
              {"was": "bezahlen", "art": "muenzen", "anzahl": True},
              {"was": "bezahlen", "art": "los", "nenner": 2, "anzahl": 1},   # Lose gibt es nicht mehr
              {"was": "zaubern", "art": "muenzen", "anzahl": 1}):
        assert not g.geld_spieler(m, a), a
    assert not g.geld_spieler("gibtsnicht", {"was": "bezahlen", "art": "muenzen", "anzahl": 1})
    assert _stand(g, mira["id"]) == {"fater": 0, "funken": 10, "splitter": 0, "dreher": 0, "schicksal": 0}


def test_gruppenkasse_einlegen_herausnehmen_bezahlen(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "splitter", 12)
    assert g.geld_spieler(m, {"was": "einlegen", "art": "splitter", "anzahl": 10})
    assert not g.geld_spieler(m, {"was": "einlegen", "art": "splitter", "anzahl": 3})
    assert g.gruppenkasse["stand"]["splitter"] == 10
    # Korgo nimmt heraus und bezahlt direkt aus der Kasse.
    assert g.geld_spieler(k, {"was": "herausnehmen", "art": "splitter", "anzahl": 4})
    assert g.geld_spieler(k, {"was": "kasse_bezahlen", "art": "splitter", "anzahl": 5, "wofuer": "Reparatur"})
    assert not g.geld_spieler(k, {"was": "kasse_bezahlen", "art": "splitter", "anzahl": 2})
    assert g.gruppenkasse["stand"]["splitter"] == 1
    assert _stand(g, korgo["id"])["splitter"] == 4
    assert _stand(g, mira["id"])["splitter"] == 2
    kv = g.gruppenkasse["verlauf"]
    assert [(e["von"], e["n"]) for e in kv] == [("Mira", 10), ("Korgo", -4), ("Korgo", -5)]
    assert g.geld_fuer(mira["id"])["verlauf"][-1]["wofuer"] == "In die Gruppenkasse"


def test_spieler_sieht_nur_eigene_boerse_sl_alle(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "dreher", 777, wofuer="Geheimversteck")
    snap_k = g.snapshot(fuer_spieler=True, player_id=korgo["id"])
    assert "Geheimversteck" not in json.dumps(snap_k, ensure_ascii=False)
    assert "777" not in json.dumps(snap_k["roster"])
    assert snap_k["meinGeld"]["stand"]["dreher"] == 0 and snap_k["geldAlle"] == {}
    snap_m = g.snapshot(fuer_spieler=True, player_id=mira["id"])
    assert snap_m["meinGeld"]["stand"]["dreher"] == 777
    sl = g.snapshot()
    assert sl["geldAlle"]["char_mira"]["stand"]["dreher"] == 777
    assert "gruppenkasse" in snap_k and snap_k["muenzName"] == "Münzen"


def test_sl_gibt_an_jeden_und_nimmt_alles_oder_nichts(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    g.apply({"type": "geld", "was": "geben", "ziele": ["char_mira", "char_korgo", "gruppe"],
             "art": "fater", "anzahl": 2, "wofuer": "Beute: Piratenkapitän"})
    assert _stand(g, mira["id"])["fater"] == 2 == _stand(g, korgo["id"])["fater"]
    assert g.gruppenkasse["stand"]["fater"] == 2
    assert g.geld_fuer(korgo["id"])["verlauf"][-1]["von"] == "Spielleiter"
    g.geld_spieler(m, {"was": "bezahlen", "art": "fater", "anzahl": 2})
    # Mira hat keins mehr -> beim Nehmen von beiden passiert gar nichts.
    g.apply({"type": "geld", "was": "nehmen", "ziele": ["char_mira", "char_korgo"],
             "art": "fater", "anzahl": 1})
    assert _stand(g, korgo["id"])["fater"] == 2


def test_undo_des_sl_laesst_geld_stehen(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "fater", 2)
    g.apply({"type": "add_npc", "name": "Pirat"})          # ein echter Spielzug (Undo-Ziel)
    g.geld_spieler(m, {"was": "bezahlen", "art": "fater", "anzahl": 1})
    g.apply({"type": "undo"})
    assert _stand(g, mira["id"])["fater"] == 1
    assert not any(c["name"] == "Pirat" for c in g.combatants)


def test_bleibt_nach_neustart_und_beim_bearbeiten(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "splitter", 5)
    g.geld_spieler(m, {"was": "einlegen", "art": "splitter", "anzahl": 2})
    g.apply({"type": "set_muenz_name", "name": "  Kupferlinge "})
    g.apply({"type": "roster_upsert", "id": "char_mira", "name": "Mira die Flinke", "isWildCard": True})
    neu = Game()
    assert next(r for r in neu.roster if r["id"] == "char_mira")["geld"]["splitter"] == 3
    assert neu.gruppenkasse["stand"]["splitter"] == 2
    assert neu.muenz_name == "Kupferlinge"
    g.apply({"type": "set_muenz_name", "name": ""})
    assert g.muenz_name == "Münzen"


def test_sicherung_nimmt_geld_mit(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "fater", 1)
    g.geld_spieler(m, {"was": "einlegen", "art": "fater", "anzahl": 1})
    daten = json.loads(json.dumps(g.export_data()))
    g.gruppenkasse = G.kasse(None)
    g.import_data(daten)
    assert g.gruppenkasse["stand"]["fater"] == 1


def test_stand_bereinigt_kaputte_daten():
    assert G.stand({"fater": -3, "dreher": "x", "muenzen": "12"}) == \
        {"fater": 0, "funken": 12, "splitter": 0, "dreher": 0, "schicksal": 0}
    assert G.stand("Unsinn") == G.leerer_stand()


# --- Stufen je 100 (Kalle 28.11.2026) ---------------------------------------------

def test_stufen_getrennt_wechseln_nur_auf_wunsch(fresh_game):
    """Kalle 28.11.2026: „Splitter werden nicht automatisch zu Funken etc. Man
    hat das dann einfach, aber man kann es so umrechnen.“"""
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "schicksal", 2)
    _gib(g, "char_mira", "funken", 250)
    s = _stand(g, mira["id"])
    assert (s["schicksal"], s["funken"], s["splitter"]) == (2, 250, 0)       # nichts zusammengelegt
    # 5 Dreher bezahlen geht nicht - keine Dreher da, kein Wechselgeld von selbst.
    assert not g.geld_spieler(m, {"was": "bezahlen", "art": "dreher", "anzahl": 5})
    # Wechseln auf Wunsch: 1 Schicksal -> 100 Dreher, dann bezahlen.
    assert g.geld_spieler(m, {"was": "wechseln", "von": "schicksal", "nach": "dreher", "anzahl": 1})
    assert g.geld_spieler(m, {"was": "bezahlen", "art": "dreher", "anzahl": 5})
    s = _stand(g, mira["id"])
    assert (s["schicksal"], s["dreher"]) == (1, 95)
    # Hoch wechseln: 200 Funken -> 2 Splitter (anzahl zählt die größere Stufe).
    assert g.geld_spieler(m, {"was": "wechseln", "von": "funken", "nach": "splitter", "anzahl": 2})
    assert not g.geld_spieler(m, {"was": "wechseln", "von": "funken", "nach": "splitter", "anzahl": 1})  # nur 50
    assert not g.geld_spieler(m, {"was": "wechseln", "von": "schicksal", "nach": "funken", "anzahl": 2})
    s = _stand(g, mira["id"])
    assert (s["funken"], s["splitter"]) == (50, 2)
    vl = g.geld_fuer(mira["id"])["verlauf"]
    assert vl[-1]["art"] == "wechsel" and (vl[-1]["aus"], vl[-1]["nach"], vl[-1]["n"], vl[-1]["bekommen"]) == ("funken", "splitter", 200, 2)
    # Fater wechselt man nicht; Unsinn auch nicht.
    for a in ({"von": "fater", "nach": "schicksal"}, {"von": "dreher", "nach": "dreher"}, {"von": "gold", "nach": "funken"}):
        assert not g.geld_spieler(m, {"was": "wechseln", "anzahl": 1, **a})
    # In der Kasse wechseln (gehört allen).
    _gib(g, "gruppe", "dreher", 1)
    assert g.geld_spieler(k, {"was": "wechseln", "konto": "gruppe", "von": "dreher", "nach": "splitter", "anzahl": 1})
    assert (g.gruppenkasse["stand"]["dreher"], g.gruppenkasse["stand"]["splitter"]) == (0, 100)


def test_alter_stand_in_funken_wird_in_stufen_zerlegt():
    s = G.stand({"fater": 1, "muenzen": 2_140_340, "lose": {}})
    assert (s["schicksal"], s["dreher"], s["splitter"], s["funken"]) == (2, 14, 3, 40)
    assert "muenzen" not in s
    # Altes Handy schickt noch „muenzen": zählt als Funken.
    assert G.posten({"art": "muenzen", "anzahl": 5}) == ("funken", 5)


def test_alte_lose_werden_still_verworfen(fresh_game, tmp_path):
    """Kalle 04.12.2026: „Hab Lose falsch verstanden, nimm Lose ganz raus."
    Spielstände bis 2.0.40 haben noch Lose im Stand und Los-Buchungen im
    Verlauf: laden ohne Fehler, Lose fallen weg, alles andere bleibt."""
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    alt_stand = {"fater": 1, "funken": 40, "lose": {"10@dreher": 2, "1000": 3}}
    alt_verlauf = [{"id": "a1", "ts": 1, "art": "los", "n": 3, "nenner": 1000, "von": "Spielleiter", "vonId": "sl"},
                   {"id": "a2", "ts": 2, "art": "funken", "n": 40, "von": "Spielleiter", "vonId": "sl"}]
    daten = json.loads(json.dumps(g.export_data()))
    for r in daten["roster"]:
        if r["id"] == "char_mira":
            r["geld"], r["geldVerlauf"] = alt_stand, alt_verlauf
    daten["gruppenkasse"] = {"stand": {"lose": {"2": 1}, "dreher": 5}, "verlauf": alt_verlauf}
    g.import_data(daten)
    gm = g.geld_fuer(mira["id"])
    assert gm["stand"] == {"fater": 1, "funken": 40, "splitter": 0, "dreher": 0, "schicksal": 0}
    assert [e["id"] for e in gm["verlauf"]] == ["a2"]
    assert g.gruppenkasse["stand"] == {"fater": 0, "funken": 0, "splitter": 0, "dreher": 5, "schicksal": 0}
    assert [e["id"] for e in g.gruppenkasse["verlauf"]] == ["a2"]
    # Snapshot (SL + Handy) geht durch, Buchen auch.
    assert "lose" not in json.dumps(g.snapshot())
    assert "lose" not in json.dumps(g.snapshot(fuer_spieler=True, player_id=mira["id"]))
    assert g.geld_spieler(m, {"was": "bezahlen", "art": "funken", "anzahl": 4})
    # Altes Handy schickt noch ein Los: bucht nichts, wirft nichts.
    assert not g.geld_spieler(m, {"was": "bezahlen", "art": "los", "nenner": 1000, "anzahl": 1})
    g.apply({"type": "geld", "was": "geben", "ziele": ["char_mira"], "art": "los", "nenner": 10, "anzahl": 1})
    assert "lose" not in g.geld_fuer(mira["id"])["stand"]


# --- Fater-Vitrine (Kalle 06.12.2026): jeder Stein mit Herkunft ---------------------

def _steine(g, pid):
    return g.geld_fuer(pid)["steine"]


def test_fater_steine_tragen_herkunft_und_weg(fresh_game):
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "fater", 1, "Aus dem Wrack der Morgenröte")
    _gib(g, "char_mira", "fater", 2, "Lohn von Vela")
    st = _steine(g, mira["id"])
    assert [s["herkunft"] for s in st] == ["Aus dem Wrack der Morgenröte", "Lohn von Vela", "Lohn von Vela"]
    assert all(s["von"] == "Spielleiter" and s["weg"] == ["Mira"] for s in st)
    assert [s["ton"] for s in st] == [0, 1, 2]   # nebeneinander verschiedene Farben
    wrack = st[0]["id"]
    # Den angetippten Stein in die Kasse legen: Herkunft bleibt, Weg wächst.
    assert g.geld_spieler(m, {"was": "einlegen", "art": "fater", "anzahl": 1, "steine": [wrack]})
    assert [s["id"] for s in g.gruppenkasse["steine"]] == [wrack]
    assert g.gruppenkasse["steine"][0]["weg"] == ["Mira", "Gruppenkasse"]
    assert len(_steine(g, mira["id"])) == 2
    # Korgo nimmt ihn heraus.
    assert g.geld_spieler(k, {"was": "herausnehmen", "art": "fater", "anzahl": 1})
    s = _steine(g, korgo["id"])[0]
    assert s["id"] == wrack and s["herkunft"] == "Aus dem Wrack der Morgenröte"
    assert s["weg"] == ["Mira", "Gruppenkasse", "Korgo"]
    # Bezahlen mit einem bestimmten Stein.
    vela = _steine(g, mira["id"])[0]["id"]
    assert g.geld_spieler(m, {"was": "bezahlen", "art": "fater", "anzahl": 1, "steine": [vela]})
    assert vela not in [x["id"] for x in _steine(g, mira["id"])]
    assert _stand(g, mira["id"])["fater"] == len(_steine(g, mira["id"])) == 1
    # SL zieht ab: ohne Wahl der neueste.
    g.apply({"type": "geld", "was": "nehmen", "ziele": ["char_korgo"], "art": "fater", "anzahl": 1})
    assert _steine(g, korgo["id"]) == []
    # Spieler sieht die Steine anderer nicht, der SL schon.
    _gib(g, "char_korgo", "fater", 1, "Geheim")
    spieler = g.snapshot(fuer_spieler=True, player_id=mira["id"])
    assert "Geheim" not in json.dumps(spieler)
    assert g.snapshot()["geldAlle"]["char_korgo"]["steine"][0]["herkunft"] == "Geheim"


def test_alter_stand_bekommt_steine_aus_dem_verlauf(fresh_game):
    """Fater von vor der Vitrine: Herkunft aus den Fater-Buchungen holen."""
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "fater", 1, "Seelenschmiede")
    _gib(g, "char_mira", "fater", 1)
    r = next(r for r in g.roster if r["id"] == "char_mira")
    r.pop("faterSteine")
    st = _steine(g, mira["id"])
    assert [s["herkunft"] for s in st] == ["Seelenschmiede", ""]
    # Mehr gezählt als im Verlauf: Rest ohne Herkunft; nie mehr Steine als Fater.
    r["geld"]["fater"] = 3
    assert [s["herkunft"] for s in _steine(g, mira["id"])] == ["", "Seelenschmiede", ""]
    r["geld"]["fater"] = 1
    assert len(_steine(g, mira["id"])) == 1
    assert G.steine("Unsinn", 0, []) == []
    assert G.steine([{"id": "x", "herkunft": 5, "weg": "kaputt", "ts": "?"}], 1, [])[0] == \
        {"id": "x", "herkunft": "5", "ts": 0, "von": "", "weg": [], "ton": 0}


def test_kasse_steine_nach_neustart(fresh_game):
    g = fresh_game
    _zwei(g)
    _gib(g, "gruppe", "fater", 1, "Vom Spielleiter")
    assert g.gruppenkasse["steine"][0]["herkunft"] == ""
    _gib(g, "gruppe", "fater", 1, "Beute aus der Festung")
    neu = Game()
    assert [s["herkunft"] for s in neu.gruppenkasse["steine"]] == ["", "Beute aus der Festung"]


def test_gleicher_stein_zweimal_angetippt(fresh_game):
    """Nachtlauf 10.12.2026: zwei Handys nehmen fast gleichzeitig DENSELBEN
    Stein aus der Kasse. Der zweite bekam vorher still einen anderen Stein -
    jetzt passiert bei ihm nichts (alles oder nichts)."""
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    for woher in ("Erster", "Zweiter"):
        g.apply({"type": "geld", "was": "geben", "ziele": ["gruppe"], "art": "fater", "anzahl": 1, "wofuer": woher})
    erster = g.gruppenkasse["steine"][0]["id"]
    a = {"was": "herausnehmen", "art": "fater", "anzahl": 1, "steine": [erster]}
    assert g.geld_spieler(m, a)
    assert not g.geld_spieler(k, a)
    assert _stand(g, korgo["id"])["fater"] == 0 and g.gruppenkasse["stand"]["fater"] == 1
    assert [s["herkunft"] for s in g.gruppenkasse["steine"]] == ["Zweiter"]
    # Bezahlen mit einem Stein, den man nicht (mehr) hat, ebenso nicht.
    assert not g.geld_spieler(k, {"was": "bezahlen", "art": "fater", "anzahl": 1, "steine": [erster]})
    # Ohne Wahl geht es wie bisher.
    assert g.geld_spieler(k, {"was": "herausnehmen", "art": "fater", "anzahl": 1})
    assert _stand(g, korgo["id"])["fater"] == 1


def test_fater_haben_eine_obergrenze(fresh_game):
    """Nachtlauf 3 (20.12.2026): Jeder Fater ist ein Stein in einer Liste.
    Ein vertipptes „1000000" vom SL (oder eine handbearbeitete Datei) legte
    so viele Steine an, dass der Server beim Bauen jedes Standes hing. Jetzt
    gehen höchstens MAX_FATER - der Rest der Buchung wird abgelehnt."""
    import time
    g = fresh_game
    mira, korgo, m, k = _zwei(g)
    _gib(g, "char_mira", "fater", 1_000_000)
    assert _stand(g, mira["id"])["fater"] == 0
    _gib(g, "char_mira", "fater", G.MAX_FATER)
    assert len(g.geld_fuer(mira["id"])["steine"]) == G.MAX_FATER
    _gib(g, "char_mira", "fater", 1)                      # voll: nichts dazu
    assert _stand(g, mira["id"])["fater"] == G.MAX_FATER
    assert not g.geld_spieler(k, {"was": "herausnehmen", "art": "fater", "anzahl": 1})
    # Handbearbeitete Datei mit Riesenzahl: Stand wird gedeckelt, schnell.
    char = next(r for r in g.roster if r["id"] == "char_korgo")
    char["geld"] = {"fater": 10 ** 9}
    t = time.monotonic()
    assert len(g.geld_fuer(korgo["id"])["steine"]) == G.MAX_FATER
    assert time.monotonic() - t < 2
    assert G.kasse({"stand": {"fater": 10 ** 9}})["stand"]["fater"] == G.MAX_FATER
