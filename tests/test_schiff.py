"""👥 Unser Schiff: SL stellt ein, Spieler sehen es, alles dauerhaft."""
from server import schiff as S


def test_standard_und_sauber():
    s = S.sauber(None)
    assert s["haelt"] == 3 and s["schaden"] == 0 and s["name"] == ""
    assert s["teile"] == {"huelle": "heil", "gondel": "heil", "antrieb": "heil", "steuer": "heil"}
    # Müll wird verworfen, Zahlen geklemmt, Texte gekürzt
    s = S.sauber({"robustheit": "x", "tempo": 10**9, "name": "  Sturm   krähe " + "x" * 80,
                  "haelt": 0, "schaden": 99, "bild": "http://boese", "teile": {"huelle": "kaputt", "steuer": "zerstoert"},
                  "crew": True})
    assert s["robustheit"] == 0 and s["tempo"] == 9999 and s["name"].startswith("Sturm krähe") and len(s["name"]) == 40
    assert s["haelt"] == 1 and s["schaden"] == 2          # haelt + 1 = Wrack
    assert s["bild"] is None and s["crew"] == 0
    assert s["teile"]["huelle"] == "heil" and s["teile"]["steuer"] == "zerstoert"


def test_aendern():
    s = S.sauber({})
    assert S.aendern(s, {"type": "schiff"}) is None
    s = S.aendern(s, {"werte": {"name": "Sturmkrähe", "robustheit": 18, "panzer": 5}})
    assert s["name"] == "Sturmkrähe" and s["robustheit"] == 18
    s = S.aendern(s, {"feld": "schaden", "plus": 10})
    assert s["schaden"] == 4                               # 3 + Wrack, nicht mehr
    s = S.aendern(s, {"feld": "haelt", "plus": -1})
    assert s["haelt"] == 2 and s["schaden"] == 3          # Schaden rutscht mit
    assert S.aendern(s, {"feld": "proviant", "plus": -5}) is None   # bleibt 0
    s = S.aendern(s, {"teil": "antrieb", "zustand": "beschaedigt"})
    assert s["teile"]["antrieb"] == "beschaedigt"
    assert S.aendern(s, {"teil": "segel", "zustand": "heil"}) is None
    s = S.aendern(s, {"bild": "/uploads/" + "a" * 32 + ".png"})
    assert s["bild"].endswith(".png")
    s = S.aendern(s, {"bild": None})
    assert s["bild"] is None


def test_game_speichert_und_zeigt(fresh_game):
    g = fresh_game
    g.resume_available = True
    g.apply({"type": "schiff", "werte": {"name": "Sturmkrähe", "tempo": 30}})
    assert g.resume_available            # keine „erste Aktion"
    assert not g._history                # kein Rückgängig-Schritt
    snap = g.snapshot(fuer_spieler=True, player_id=None)
    assert snap["schiff"]["name"] == "Sturmkrähe" and snap["schiff"]["tempo"] == 30
    from server import game as gmod
    neu = gmod.Game()
    assert neu.schiff["name"] == "Sturmkrähe"
    # Sicherung: raus und wieder rein
    daten = g.export_data()
    assert daten["schiff"]["tempo"] == 30
    neu.schiff = S.sauber(None)
    neu.import_data(daten)
    assert neu.schiff["name"] == "Sturmkrähe"


def test_bild_zaehlt_als_benutzt(fresh_game):
    g = fresh_game
    url = "/uploads/" + "b" * 32 + ".png"
    g.apply({"type": "schiff", "bild": url})
    assert url.rsplit("/", 1)[-1] in g.benutzte_bilder()
