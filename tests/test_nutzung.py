"""Nutzungs-Zähler: zählt Schlüssel, ignoriert Müll, schreibt lokal."""
import json

from server import nutzung


def test_zaehlt_und_schreibt(tmp_path, monkeypatch):
    import server.game as gmod
    monkeypatch.setattr(gmod, "DATA_DIR", tmp_path)
    monkeypatch.setattr(nutzung, "_geladen_aus", None)
    monkeypatch.setattr(nutzung, "_zaehler", {})
    nutzung.zaehle("aktion:new_round", "gm")
    nutzung.zaehle("aktion:new_round", "gm")
    nutzung.zaehle("klick:sl:btn zonen", "gm")
    for muell in (None, 5, "ohne doppelpunkt", {"a": 1}, "x" * 500, "aktion:<script>"):
        nutzung.zaehle(muell)
    nutzung.speichern()
    d = json.loads((tmp_path / "nutzung.json").read_text(encoding="utf-8"))
    assert d["aktion:new_round"]["n"] == 2
    assert d["aktion:new_round"]["rollen"] == {"gm": 2}
    assert set(d) == {"aktion:new_round", "klick:sl:btn zonen"}
