"""Nachrichten-Verlauf (Nachtlauf 2, 17.12.2026): Kampf-Meldungen und
Flüstern an EINEN Spieler drückten vorher alle SL-Nachrichten der anderen
aus dem gemeinsamen 50er-Topf - nach einem längeren Kampf war ✉ leer."""
from server.game import MAX_MELDUNGEN, MAX_MESSAGES, _nachrichten_kuerzen


def _texte(g, pid):
    return [m["text"] for m in g.nachrichten_fuer(pid) if m.get("sender") == "gm"]


def test_kampfmeldungen_druecken_sl_nachrichten_nicht_raus(fresh_game):
    g = fresh_game
    g.apply({"type": "message", "target": "all", "text": "Der Himmel reißt auf."})
    g.apply({"type": "message", "target": "p1", "text": "Nur für Tessa"})
    for i in range(120):
        g.apply({"type": "message", "target": "p1", "sender": "kampf", "text": f"⚔ Treffer {i}"})
        g.apply({"type": "message", "target": "all", "sender": "mimi", "text": f"Mimi {i}"})
    assert _texte(g, "p1") == ["Der Himmel reißt auf.", "Nur für Tessa"]
    assert sum(m["sender"] != "gm" for m in g.messages) == MAX_MELDUNGEN
    # Die neuesten Meldungen bleiben (Toast am Handy braucht nur die).
    assert g.messages[-1]["text"] == "Mimi 119"


def test_fluestern_an_einen_loescht_nicht_den_verlauf_der_anderen(fresh_game):
    g = fresh_game
    g.apply({"type": "message", "target": ["p1", "p2"], "text": "Geheim für Tessa und Korgo"})
    for i in range(80):
        g.apply({"type": "message", "target": "p3", "text": f"Naxor {i}"})
    assert _texte(g, "p1") == ["Geheim für Tessa und Korgo"]
    assert len(_texte(g, "p3")) == MAX_MESSAGES
    assert _texte(g, "p3")[-1] == "Naxor 79"


def test_an_alle_bleibt_auf_50_begrenzt(fresh_game):
    g = fresh_game
    for i in range(70):
        g.apply({"type": "message", "target": "all", "text": f"A {i}"})
    assert len(g.messages) == MAX_MESSAGES
    # Ein Flüstern, das 50 neuere „an alle" hinter sich hat, sieht keiner mehr.
    alt = [{"sender": "gm", "target": "p1", "text": "alt"}] + [
        {"sender": "gm", "target": "all", "text": str(i)} for i in range(MAX_MESSAGES)]
    assert [m["text"] for m in _nachrichten_kuerzen(alt)][0] == "0"


def test_kaputte_eintraege_aus_der_datei(fresh_game):
    assert _nachrichten_kuerzen(None) == []
    assert _nachrichten_kuerzen(["x", 3, {"target": "all", "text": "ok"}]) == [{"target": "all", "text": "ok"}]
