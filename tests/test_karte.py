"""🗺 Himmelskarte: Orte = 👥 Orte-Notizen, SL bestimmt die Route, alles dauerhaft."""
import math

from server import karte as K


def test_sauber_wirft_muell_raus():
    k = K.sauber({"orte": {"a": [10, 9999], "b": ["x", 1], "": [1, 1], "c": [float("nan"), 3]},
                  "route": ["a", "a", 5, "b", "a"]})
    assert k["orte"] == {"a": [K.RAND_X, K.HOEHE - K.RAND_UNTEN]}
    assert k["route"] == ["a", "b", "a"]          # doppelt hintereinander = ein Halt
    assert K.sauber(None) == {"orte": {}, "route": []}


def test_reisen_legt_ort_von_selbst_hin():
    gibt = lambda nid: nid in {"a", "b", "c"}
    k = K.leer()
    k = K.aendern(k, {"op": "reisen", "id": "a"}, gibt)
    k = K.aendern(k, {"op": "reisen", "id": "b"}, gibt)
    k = K.aendern(k, {"op": "reisen", "id": "c"}, gibt)
    assert k["route"] == ["a", "b", "c"]
    pos = list(k["orte"].values())
    # nicht aufeinander
    assert all(math.dist(p, q) >= K.MIN_ABSTAND for i, p in enumerate(pos) for q in pos[i + 1:])
    assert K.aendern(k, {"op": "reisen", "id": "c"}, gibt) is None      # schon da
    assert K.aendern(k, {"op": "reisen", "id": "zz"}, gibt) is None     # gibt es nicht
    k = K.aendern(k, {"op": "reisen", "id": "a"}, gibt)                 # zurück nach a
    assert k["route"] == ["a", "b", "c", "a"] and len(k["orte"]) == 3


def test_zurueck_setzen_weg():
    gibt = lambda nid: True
    k = K.aendern(K.leer(), {"op": "reisen", "id": "a"}, gibt)
    k = K.aendern(k, {"op": "reisen", "id": "b"}, gibt)
    k = K.aendern(k, {"op": "setzen", "id": "b", "x": 200, "y": 150}, gibt)
    assert k["orte"]["b"] == [200, 150]
    k = K.aendern(k, {"op": "zurueck"}, gibt)
    assert k["route"] == ["a"] and "b" in k["orte"]                     # bleibt auf der Karte
    k = K.aendern(k, {"op": "reisen", "id": "b"}, gibt)
    k = K.aendern(k, {"op": "reisen", "id": "a"}, gibt)
    k = K.aendern(k, {"op": "weg", "id": "b"}, gibt)
    assert k["route"] == ["a"] and "b" not in k["orte"]                 # a, a -> ein Halt
    assert K.aendern(K.leer(), {"op": "zurueck"}, gibt) is None
    assert K.aendern(k, {"op": "quatsch"}, gibt) is None


def test_neuer_ort_vom_sl_wird_orte_notiz(fresh_game):
    g = fresh_game
    g.resume_available = True
    g.apply({"type": "karte", "op": "neu", "name": "  Sturmrast "})
    assert g.resume_available and not g._history          # keine „erste Aktion", kein Undo
    ort = g.gruppen_notizen[0]
    assert ort["text"] == "Sturmrast" and ort["thema"] == "Orte"
    assert g.karte["route"] == [ort["id"]] and ort["id"] in g.karte["orte"]
    # gleicher Name nochmal -> kein zweiter Eintrag, kein doppelter Halt
    g.apply({"type": "karte", "op": "neu", "name": "sturmrast"})
    assert len(g.gruppen_notizen) == 1 and len(g.karte["route"]) == 1
    # Nur Orte-Notizen kommen auf die Karte
    g.gruppen_notizen.append({"id": "x1", "text": "Einkaufen", "thema": "Offen", "erledigt": False})
    g.apply({"type": "karte", "op": "reisen", "id": "x1"})
    assert g.karte["route"] == [ort["id"]]
    snap = g.snapshot(fuer_spieler=True, player_id=None)
    assert snap["karte"]["route"] == [ort["id"]]
    from server import game as gmod
    neu = gmod.Game()
    assert neu.karte == g.karte
    daten = g.export_data()
    neu.karte = K.leer()
    neu.import_data(daten)
    assert neu.karte["route"] == [ort["id"]]
