"""Werktags-Vorschlag B (Kalle 04.12.2026): Abgelenkt/Verwundbar enden nach
SWADE am Ende des nächsten Zugs der Figur, Betäubt bekommt die
Konstitutions-Probe zu Beginn des Zugs."""
from server.game import default_status


def _tisch(g):
    g.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    g.apply({"type": "add_from_roster", "id": g.roster[-1]["id"]})
    held = g.combatants[-1]
    g.apply({"type": "add_npc", "name": "Feind", "count": 1})
    feind = next(c for c in g.combatants if c["name"] == "Feind")
    g.apply({"type": "new_round"})
    return held, feind


def _zug(g, c):
    """c bekommt seinen Zug und beendet ihn."""
    g.apply({"type": "set_active", "id": c["id"]})
    g.apply({"type": "release"})
    g.apply({"type": "confirm_turn"})


def test_verwundbar_endet_nach_naechstem_zug(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    # Im Zug des Helden wird der Feind verwundbar + abgelenkt.
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    g.apply({"type": "set_status", "id": feind["id"], "vulnerable": True, "distracted": True})
    g.apply({"type": "confirm_turn"})
    assert feind["status"]["vulnerable"] and feind["status"]["distracted"]
    # Nächster Zug des Feindes: danach ist beides weg.
    _zug(g, feind)
    assert not feind["status"]["vulnerable"] and not feind["status"]["distracted"]
    assert feind["status"]["bis"] == {}


def test_im_eigenen_zug_erlitten_haelt_bis_zum_folgenden(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    g.apply({"type": "set_status", "id": held["id"], "vulnerable": True})
    g.apply({"type": "confirm_turn"})
    assert held["status"]["vulnerable"]           # eigener Zug zählt nicht
    g.apply({"type": "new_round"})
    _zug(g, held)
    assert not held["status"]["vulnerable"]


def test_von_hand_weg_und_andere_zustaende_bleiben(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    g.apply({"type": "set_status", "id": feind["id"], "vulnerable": True, "prone": True})
    g.apply({"type": "set_status", "id": feind["id"], "vulnerable": False})
    assert "vulnerable" not in feind["status"]["bis"]
    _zug(g, feind)
    assert feind["status"]["prone"]               # Am Boden läuft nicht ab


def test_alte_sitzung_ohne_bis(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    feind["status"] = {**default_status(), "vulnerable": True}   # Stand vor 2.0.38
    _zug(g, feind)
    assert feind["status"]["vulnerable"]          # nichts Unbekanntes löschen


def test_betaeubt_probe(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    g.apply({"type": "set_status", "id": held["id"], "stunned": True})
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    assert g.timer_ends_at is None and g.probe_wartet_id == held["id"]
    g.apply({"type": "betaeubt_probe", "id": held["id"], "geschafft": True})
    st = held["status"]
    assert not st["stunned"] and st["vulnerable"]
    assert g.timer_ends_at is not None             # Uhr läuft jetzt
    g.apply({"type": "confirm_turn"})
    assert st["vulnerable"]                        # bis Ende des NÄCHSTEN Zugs
    g.apply({"type": "new_round"})
    _zug(g, held)
    assert not st["vulnerable"]


def test_betaeubt_nicht_geschafft_beendet_zug(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    g.apply({"type": "set_status", "id": held["id"], "stunned": True})
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    g.apply({"type": "betaeubt_probe", "id": held["id"], "geschafft": False})
    assert held["status"]["stunned"] and held["done"]
    assert g.active_id != held["id"]
    # Wer nicht dran ist, würfelt nicht.
    g.apply({"type": "betaeubt_probe", "id": held["id"], "geschafft": True})
    assert held["status"]["stunned"]


def _abwarten(g, c):
    g.apply({"type": "set_active", "id": c["id"]})
    g.apply({"type": "release"})
    g.apply({"type": "hold", "id": c["id"]})
    assert c["held"]


def test_ausgeschaltet_oder_pausiert_beendet_abwarten(fresh_game):
    """Nachtlauf 2 (11.12.2026): Wer beim Abwarten K.O. ging oder pausiert
    wurde, behielt „held" - am Handy stand weiter „Jetzt eingreifen!", und
    ein Tipp gab der Figur einen Zug (pausiert sogar ohne Karte)."""
    g = fresh_game
    held, feind = _tisch(g)
    _abwarten(g, held)
    g.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 4})
    assert held["status"]["out"] and not held["held"]
    g.apply({"type": "intervene", "id": held["id"]})
    assert g.active_id != held["id"]

    g.apply({"type": "set_status", "id": held["id"], "out": False, "wounds": 0, "shaken": False})
    g.apply({"type": "new_round"})
    _abwarten(g, held)
    g.apply({"type": "bench", "id": held["id"], "on": True})
    assert not held["held"]
    g.apply({"type": "intervene", "id": held["id"]})
    assert g.active_id != held["id"] and g.phase != "running"


def test_eingreifen_nur_mit_karte_und_im_kampf(fresh_game):
    g = fresh_game
    held, feind = _tisch(g)
    held["held"] = True                 # z. B. alter Stand aus einer Sicherung
    held["status"]["out"] = True
    g.apply({"type": "intervene", "id": held["id"]})
    assert g.phase != "running"
