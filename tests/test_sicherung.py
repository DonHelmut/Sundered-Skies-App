"""Sicherung als Zip mit Bildern (server/sicherung.py)."""

import io
import json
import zipfile

import pytest

from server import game as G
from server import sicherung

BILD = "0123456789abcdef0123456789abcdef.png"


def _daten():
    return {
        "type": "sundered-skies-backup", "version": 1,
        "roster": [{"id": "c1", "name": "Tessa", "image": f"/uploads/{BILD}"}],
        "bestiary": [{"id": "n1", "name": "Ork", "image": "/uploads/fehlt0000000000000000000000000000.png"}],
        "allies": [], "encounters": [],
    }


def test_zip_hin_und_zurueck_mit_bild(tmp_path):
    quelle = tmp_path / "alt"
    quelle.mkdir()
    (quelle / BILD).write_bytes(b"\x89PNG-bilddaten")
    roh, anzahl = sicherung.baue_zip(_daten(), quelle)
    assert anzahl == 1                                   # fehlendes Bild still übersprungen

    ziel = tmp_path / "neu"
    daten, neu = sicherung.lies_sicherung(roh, ziel)
    assert daten["roster"][0]["name"] == "Tessa"
    assert neu == 1 and (ziel / BILD).read_bytes() == b"\x89PNG-bilddaten"

    _, nochmal = sicherung.lies_sicherung(roh, ziel)     # zweiter Import: nichts doppelt
    assert nochmal == 0


def test_alte_json_sicherung_geht_weiter(tmp_path):
    roh = json.dumps(_daten()).encode("utf-8")
    daten, neu = sicherung.lies_sicherung(roh, tmp_path)
    assert daten["roster"][0]["name"] == "Tessa" and neu == 0


def test_manipulierte_zip_schreibt_nichts_ausserhalb(tmp_path):
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        z.writestr(sicherung.JSON_NAME, json.dumps(_daten()))
        z.writestr("uploads/../../boese.png", b"x")
        z.writestr("uploads/boese.exe", b"x")
        z.writestr(f"andere/{BILD}", b"x")
    ziel = tmp_path / "uploads"
    _, neu = sicherung.lies_sicherung(puffer.getvalue(), ziel)
    assert neu == 0
    assert not (tmp_path / "boese.png").exists()
    assert list(ziel.iterdir()) == []


def test_unbrauchbare_datei_meldet_fehler(tmp_path):
    with pytest.raises(ValueError):
        sicherung.lies_sicherung(b"das ist nichts", tmp_path)
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        z.writestr("irgendwas.txt", "x")
    with pytest.raises(ValueError):
        sicherung.lies_sicherung(puffer.getvalue(), tmp_path)


def test_eigene_rueckseite_kommt_mit_in_die_sicherung():
    rs = "fedcba9876543210fedcba9876543210.jpg"
    daten = {"roster": [{"id": "c1", "name": "Korgo", "image": f"/uploads/{BILD}", "rueckseite": f"/uploads/{rs}"}]}
    assert sicherung.bilder_der_sicherung(daten) == {BILD, rs}


def test_zwei_sicherungen_gleichzeitig(tmp_path):
    """Stündliche Sicherung (Nebenfaden) und „Abend beenden"/„Zurückholen"
    zur selben Minute: vorher gleicher Name + gleiche .tmp - eine ging
    verloren, die andere warf FileNotFoundError (Nachttest 09.12.2026)."""
    import threading
    up = tmp_path / "up"
    up.mkdir()
    for runde in range(10):
        ordner = tmp_path / f"s{runde}"
        start = threading.Barrier(2)
        erg = []

        def lauf(i):
            start.wait()
            try:
                erg.append(sicherung.auto_sichern({"roster": [{"name": "x" * 200000}], "i": i},
                                                  up, ordner, immer=True))
            except Exception as e:  # noqa: BLE001
                erg.append(e)

        faeden = [threading.Thread(target=lauf, args=(i,)) for i in range(2)]
        for f in faeden:
            f.start()
        for f in faeden:
            f.join()
        assert not [e for e in erg if isinstance(e, Exception)], erg
        assert len(list(ordner.glob("*.zip"))) == 2


def test_rueckgaengig_nimmt_die_eingespielte_sicherung_nicht_weg(fresh_game):
    """Nachtlauf 11.12.2026: Sicherung zurückgeholt, dann ↶ für den letzten
    Kampfschritt - die Charakterliste und Bibliotheken von VOR dem Einspielen
    kamen zurück (auch auf die Platte), Notizen/Kasse aber blieben aus der
    Sicherung. Das ↶ soll nur den Kampfschritt zurücknehmen."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Mira", "isWildCard": True})
    g.apply({"type": "bestiary_upsert", "name": "Pirat"})
    g.apply({"type": "set_timer", "seconds": 20})
    sich = json.loads(json.dumps(g.export_data()))
    g.apply({"type": "roster_upsert", "name": "Neu", "isWildCard": True})
    g.apply({"type": "bestiary_upsert", "name": "Hai"})
    g.apply({"type": "set_timer", "seconds": 45})
    g.apply({"type": "add_npc", "name": "Möwe", "count": 1})
    g.apply({"type": "add_npc", "name": "Krähe", "count": 1})
    assert g.import_data(sich)["ok"]
    g.apply({"type": "undo"})
    assert [r["name"] for r in g.roster] == ["Mira"]
    assert [b["name"] for b in g.bestiary] == ["Pirat"]
    assert g.timer_seconds == 20
    assert [c["name"] for c in g.combatants] == ["Möwe"]      # Kampfschritt zurück
    gespeichert = json.loads(G.ROSTER_FILE.read_text(encoding="utf-8"))
    assert [r["name"] for r in gespeichert] == ["Mira"]


def test_sicherungsliste_zeigt_inhalt_und_abend(tmp_path):
    """Kalle 11.12.2026: die Liste zählt, was in jeder Sicherung steckt, und
    merkt sich die von „🌙 Abend beenden"."""
    daten = {"roster": [{"id": "a", "name": "Flix", "notizen": [{"id": "n"}, {"id": "m"}],
                         "geld": {"fater": 2}},
                        {"id": "b", "name": "Korgo", "geld": {"fater": True}}],
             "gruppenNotizen": [{"id": "g"}], "encounters": [{"id": "e"}], "protokolle": [],
             "gruppenkasse": {"stand": {"fater": 1}}}
    assert sicherung.inhalt(daten) == {"charaktere": ["Flix", "Korgo"], "notizen": 3,
                                       "kaempfe": 1, "protokolle": 0, "fater": 3}
    ordner = tmp_path / "sich"
    sicherung.auto_sichern(daten, tmp_path, ordner)
    sicherung.als_abend_merken(ordner)
    sicherung.als_abend_merken(ordner)                      # zweimal: nur einmal gemerkt
    sicherung.auto_sichern({**daten, "encounters": []}, tmp_path, ordner)
    (ordner / "auto-2000-01-01_00-00.zip").write_bytes(b"kaputt")
    liste = sicherung.auto_liste_mit_inhalt(ordner)
    neu, alt = [e for e in liste if e["inhalt"]]
    assert (neu["inhalt"]["kaempfe"], neu["abend"]) == (0, False)
    assert (alt["inhalt"]["kaempfe"], alt["abend"]) == (1, True)
    assert [e for e in liste if e["inhalt"] is None][0]["name"] == "auto-2000-01-01_00-00.zip"
    assert sicherung.inhalt([]) == {} and sicherung.inhalt({"roster": "x"})["charaktere"] == []
