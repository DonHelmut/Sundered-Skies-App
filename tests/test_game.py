"""Kern-Spielregeln über Game.apply – mit isoliertem Datenverzeichnis."""

import json


def _add_npc(g, name="Gegner", zone=None, wildcard=False):
    a = {"type": "add_npc", "name": name, "isWildCard": wildcard}
    if zone is not None:
        a["zone"] = zone
    g.apply(a)
    return g.combatants[-1]


def test_add_npc_defaults(fresh_game):
    c = _add_npc(fresh_game, "Skree")
    assert c["kind"] == "npc"
    assert c["ally"] is False
    assert c["benched"] is False
    assert c["zone"] == 4                 # DEFAULT_ZONE_NPC


def test_add_npc_with_zone(fresh_game):
    c = _add_npc(fresh_game, "Skree", zone=2)
    assert c["zone"] == 2


def test_deal_gives_everyone_a_card(fresh_game):
    _add_npc(fresh_game, "A")
    _add_npc(fresh_game, "B")
    fresh_game.apply({"type": "new_round"})
    assert all(c["card"] for c in fresh_game.combatants)
    assert fresh_game.round == 1


def test_benched_gets_no_card_and_unbench_restores(fresh_game):
    a = _add_npc(fresh_game, "A")
    b = _add_npc(fresh_game, "B")
    fresh_game.apply({"type": "new_round"})
    fresh_game.apply({"type": "bench", "id": a["id"], "on": True})
    a = fresh_game._combatant(a["id"])
    assert a["benched"] is True and a["card"] is None
    # Nächste Runde: pausiert -> keine Karte, der andere schon.
    fresh_game.apply({"type": "new_round"})
    assert fresh_game._combatant(a["id"])["card"] is None
    assert fresh_game._combatant(b["id"])["card"] is not None
    # Wieder rein -> bekommt nächste Runde wieder eine Karte.
    fresh_game.apply({"type": "bench", "id": a["id"], "on": False})
    fresh_game.apply({"type": "new_round"})
    assert fresh_game._combatant(a["id"])["card"] is not None


def test_wounds_clamped(fresh_game):
    c = _add_npc(fresh_game, "WC", wildcard=True)
    fresh_game.apply({"type": "set_status", "id": c["id"], "wounds": 99})
    assert fresh_game._combatant(c["id"])["status"]["wounds"] == 3
    fresh_game.apply({"type": "set_status", "id": c["id"], "wounds": -5})
    assert fresh_game._combatant(c["id"])["status"]["wounds"] == 0


def test_auto_incap_on_fourth_wound(fresh_game):
    c = _add_npc(fresh_game, "Boss", wildcard=True)
    assert fresh_game.auto_incap is True
    fresh_game.apply({"type": "set_status", "id": c["id"], "wounds": 4})
    st = fresh_game._combatant(c["id"])["status"]
    assert st["wounds"] == 3 and st["out"] is True


def test_auto_incap_off_clamps_without_out(fresh_game):
    c = _add_npc(fresh_game, "Boss", wildcard=True)
    fresh_game.apply({"type": "set_auto_incap", "on": False})
    fresh_game.apply({"type": "set_status", "id": c["id"], "wounds": 4})
    st = fresh_game._combatant(c["id"])["status"]
    assert st["wounds"] == 3 and st["out"] is False


def test_apply_hit_shaken_then_wound_then_out(fresh_game):
    c = _add_npc(fresh_game, "Ork", wildcard=True)
    cid = c["id"]
    fresh_game.apply({"type": "apply_hit", "id": cid})   # 1. Treffer -> Angeschlagen
    assert fresh_game._combatant(cid)["status"]["shaken"] is True
    assert fresh_game._combatant(cid)["status"]["wounds"] == 0
    for _ in range(3):
        fresh_game.apply({"type": "apply_hit", "id": cid})  # je +1 Wunde -> 3 Wunden
    st = fresh_game._combatant(cid)["status"]
    assert st["wounds"] == 3 and st["out"] is False
    fresh_game.apply({"type": "apply_hit", "id": cid})      # 4. Wunde -> K.O.
    st = fresh_game._combatant(cid)["status"]
    assert st["wounds"] == 3 and st["out"] is True


def test_apply_heal_reverses_hit_chain(fresh_game):
    c = _add_npc(fresh_game, "Ork", wildcard=True)
    cid = c["id"]
    for _ in range(5):                       # bis K.O. (1x shaken + 4 Wunden)
        fresh_game.apply({"type": "apply_hit", "id": cid})
    assert fresh_game._combatant(cid)["status"]["out"] is True
    fresh_game.apply({"type": "apply_heal", "id": cid})     # erst wieder wach
    st = fresh_game._combatant(cid)["status"]
    assert st["out"] is False and st["wounds"] == 3
    for _ in range(3):
        fresh_game.apply({"type": "apply_heal", "id": cid})  # Wunden abbauen
    st = fresh_game._combatant(cid)["status"]
    assert st["wounds"] == 0 and st["shaken"] is True
    fresh_game.apply({"type": "apply_heal", "id": cid})      # zuletzt Angeschlagen
    assert fresh_game._combatant(cid)["status"]["shaken"] is False


def test_player_benny_moves_to_gm_pool_when_enabled(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    c = fresh_game.combatants[-1]
    assert fresh_game.benny_to_gm is True
    pool0 = fresh_game.sl_bennies
    fresh_game.apply({"type": "benny_adjust", "id": c["id"], "delta": -1})
    assert fresh_game.sl_bennies == pool0 + 1        # Benny landet beim SL

    fresh_game.apply({"type": "set_benny_to_gm", "on": False})
    pool1 = fresh_game.sl_bennies
    fresh_game.apply({"type": "benny_adjust", "id": c["id"], "delta": -1})
    assert fresh_game.sl_bennies == pool1            # aus -> kein Transfer


def test_npc_benny_does_not_feed_gm_pool(fresh_game):
    c = _add_npc(fresh_game, "Boss", wildcard=True)
    pool0 = fresh_game.sl_bennies
    fresh_game.apply({"type": "benny_adjust", "id": c["id"], "delta": -1})
    assert fresh_game.sl_bennies == pool0            # SL-eigene NSCs zählen nicht


def test_recover_free_clears_shaken_only(fresh_game):
    c = _add_npc(fresh_game, "Ork", wildcard=True)
    cid = c["id"]
    fresh_game.apply({"type": "set_status", "id": cid, "shaken": True})
    b0 = fresh_game._combatant(cid)["bennies"]
    fresh_game.apply({"type": "recover", "id": cid})         # frei, ohne Benny
    assert fresh_game._combatant(cid)["status"]["shaken"] is False
    assert fresh_game._combatant(cid)["bennies"] == b0       # kein Benny verbraucht


def test_recover_with_benny_spends_one(fresh_game):
    """Verbündete (und Spieler) zahlen aus dem eigenen Vorrat."""
    fresh_game.apply({"type": "add_npc", "name": "Held", "isWildCard": True, "ally": True})
    cid = fresh_game.combatants[-1]["id"]
    fresh_game.apply({"type": "set_status", "id": cid, "shaken": True})
    b0 = fresh_game._combatant(cid)["bennies"]
    fresh_game.apply({"type": "recover", "id": cid, "benny": True})
    assert fresh_game._combatant(cid)["status"]["shaken"] is False
    assert fresh_game._combatant(cid)["bennies"] == b0 - 1


def test_recover_gegner_wildcard_zahlt_aus_sl_pool(fresh_game):
    c = _add_npc(fresh_game, "Boss", wildcard=True)
    cid = c["id"]
    fresh_game.apply({"type": "set_status", "id": cid, "shaken": True})
    b0 = fresh_game._combatant(cid)["bennies"]
    fresh_game.sl_bennies = 2
    fresh_game.apply({"type": "recover", "id": cid, "benny": True})
    assert fresh_game._combatant(cid)["status"]["shaken"] is False
    assert fresh_game.sl_bennies == 1 and fresh_game._combatant(cid)["bennies"] == b0


def test_recover_benny_nur_mit_vorrat_und_nur_wildcards(fresh_game):
    boss = _add_npc(fresh_game, "Boss", wildcard=True)
    fresh_game.apply({"type": "set_status", "id": boss["id"], "shaken": True})
    fresh_game.sl_bennies = 0
    fresh_game.apply({"type": "recover", "id": boss["id"], "benny": True})
    assert fresh_game._combatant(boss["id"])["status"]["shaken"] is True    # Pool leer
    ork = _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "set_status", "id": ork["id"], "shaken": True})
    fresh_game.sl_bennies = 3
    fresh_game.apply({"type": "recover", "id": ork["id"], "benny": True})
    assert fresh_game._combatant(ork["id"])["status"]["shaken"] is True     # Statist: keine Bennies
    assert fresh_game.sl_bennies == 3
    fresh_game.apply({"type": "recover", "id": ork["id"]})                   # Willenskraft geschafft
    assert fresh_game._combatant(ork["id"])["status"]["shaken"] is False


def test_kampfwerte_von_vorlage_bis_begegnung(fresh_game):
    fresh_game.apply({"type": "bestiary_upsert", "name": "Ork", "parade": "6", "robustheit": 8, "panzer": "2"})
    vorlage = fresh_game.bestiary[-1]
    assert (vorlage["parade"], vorlage["robustheit"], vorlage["panzer"]) == (6, 8, 2)
    fresh_game.apply({"type": "add_npc_from_bestiary", "id": vorlage["id"], "count": 2})
    ork = fresh_game.combatants[-1]
    assert (ork["parade"], ork["robustheit"], ork["panzer"]) == (6, 8, 2)
    fresh_game.apply({"type": "save_encounter", "name": "Hinterhalt"})
    assert fresh_game.encounters[-1]["members"][0]["robustheit"] == 8
    fresh_game.apply({"type": "edit_combatant", "id": ork["id"], "robustheit": "", "parade": "quatsch"})
    assert fresh_game._combatant(ork["id"])["robustheit"] is None
    assert fresh_game._combatant(ork["id"])["parade"] is None


def test_spielwerte_reisen_mit_und_bleiben_beim_sl(fresh_game):
    text = "Attribute: GE W6, ST W8\n• Axt: St+W8"
    fresh_game.apply({"type": "bestiary_upsert", "name": "Ork", "spielwerte": text})
    vorlage = fresh_game.bestiary[-1]
    assert vorlage["spielwerte"] == text
    fresh_game.apply({"type": "add_npc_from_bestiary", "id": vorlage["id"]})
    ork = fresh_game.combatants[-1]
    assert ork["spielwerte"] == text
    # Handys bekommen Gegner-Spielwerte nicht - der SL schon.
    assert all("spielwerte" not in c for c in fresh_game.snapshot(fuer_spieler=True)["combatants"])
    assert fresh_game.snapshot()["combatants"][-1]["spielwerte"] == text
    # Vorbereiteter Kampf holt sie frisch aus der Bibliothek (Vorlage später ergänzt).
    fresh_game.apply({"type": "encounter_upsert", "name": "Hinterhalt",
                      "members": [{"name": "Ork", "vorlage": vorlage["id"], "zone": 3}]})
    fresh_game.apply({"type": "bestiary_upsert", "id": vorlage["id"], "name": "Ork", "spielwerte": "neu"})
    fresh_game.apply({"type": "add_encounter", "id": fresh_game.encounters[-1]["id"]})
    assert fresh_game.combatants[-1]["spielwerte"] == "neu"
    # Leeren beim Bearbeiten entfernt das Feld; Länge gedeckelt.
    fresh_game.apply({"type": "edit_combatant", "id": ork["id"], "spielwerte": ""})
    assert "spielwerte" not in fresh_game._combatant(ork["id"])
    fresh_game.apply({"type": "edit_combatant", "id": ork["id"], "spielwerte": "x" * 5000})
    assert len(fresh_game._combatant(ork["id"])["spielwerte"]) == 3000


def test_kampfhilfen_schalter_bleiben(fresh_game):
    assert fresh_game.snapshot()["schadenRechnen"] is False
    for name in ("schadenRechnen", "gruppenKarte"):
        fresh_game.apply({"type": "set_kampfhilfe", "name": name, "on": True})
    snap = fresh_game.snapshot()
    assert snap["schadenRechnen"] and snap["gruppenKarte"]
    fresh_game.apply({"type": "set_kampfhilfe", "name": "spielerSchaden", "on": True})    # gibt es nicht mehr
    assert "spielerSchaden" not in fresh_game.snapshot()
    fresh_game.apply({"type": "set_kampfhilfe", "name": "unsinn", "on": True})   # ignoriert


def test_gruppenkarte_gleiche_statisten_eine_karte(fresh_game):
    fresh_game.apply({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    for _ in range(3):
        _add_npc(fresh_game, "Ork")
    boss = _add_npc(fresh_game, "Ork-Boss", wildcard=True)
    fresh_game.apply({"type": "new_round"})
    orks = [c for c in fresh_game.combatants if c["name"].startswith("Ork ") or c["name"] == "Ork"]
    assert len(orks) == 3
    assert len({c["card"]["id"] for c in orks}) == 1                 # eine Karte für alle
    assert fresh_game._combatant(boss["id"])["card"]["id"] != orks[0]["card"]["id"]
    # In der Reihenfolge direkt hintereinander
    pos = [fresh_game.combatants.index(c) for c in orks]
    assert pos == list(range(pos[0], pos[0] + 3))
    # Zug beenden: die ganze Gruppe ist fertig
    fresh_game.active_id = orks[0]["id"]
    fresh_game.apply({"type": "confirm_turn"})
    assert all(fresh_game._combatant(c["id"])["done"] for c in orks)
    assert fresh_game.active_id not in {c["id"] for c in orks}
    # Neue Runde: die Karte liegt nur EINMAL auf dem Ablagestapel
    alle = len(fresh_game.deck) + len(fresh_game.discard) + sum(1 for c in fresh_game.combatants if c.get("card") and not c.get("karteGeteilt"))
    fresh_game.apply({"type": "new_round"})
    alle2 = len(fresh_game.deck) + len(fresh_game.discard) + sum(1 for c in fresh_game.combatants if c.get("card") and not c.get("karteGeteilt"))
    assert alle == alle2 == 54


def test_gruppenkarte_aus_jeder_eigene_karte(fresh_game):
    for _ in range(3):
        _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "new_round"})
    assert len({c["card"]["id"] for c in fresh_game.combatants}) == 3


def test_gruppenkarte_neu_ziehen_loest_aus_gruppe(fresh_game):
    fresh_game.apply({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    for _ in range(3):
        _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "new_round"})
    zweiter = [c for c in fresh_game.combatants if c.get("karteGeteilt")][0]
    fresh_game.apply({"type": "redraw", "id": zweiter["id"]})
    c = fresh_game._combatant(zweiter["id"])
    assert c["karteGeteilt"] is False
    assert len(fresh_game.kartengruppe(c)) == 1


def test_note_set_via_edit(fresh_game):
    c = _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "edit_combatant", "id": c["id"], "note": "flieht bei 2 Wunden"})
    assert fresh_game._combatant(c["id"])["note"] == "flieht bei 2 Wunden"


def test_encounter_save_and_redeploy(fresh_game):
    fresh_game.apply({"type": "add_npc", "name": "Pirat", "isWildCard": False, "zone": 2})
    fresh_game.apply({"type": "ally_upsert", "name": "Gardist"})
    fresh_game.apply({"type": "add_ally_from_library", "id": fresh_game.allies[-1]["id"], "zone": 1})
    fresh_game.apply({"type": "save_encounter", "name": "Überfall"})
    assert len(fresh_game.encounters) == 1
    assert len(fresh_game.encounters[0]["members"]) == 2
    # Kampf leeren, dann Begegnung komplett wieder einsetzen.
    fresh_game.combatants.clear()
    fresh_game.apply({"type": "add_encounter", "id": fresh_game.encounters[0]["id"]})
    names = sorted(c["name"] for c in fresh_game.combatants)
    assert names == ["Gardist", "Pirat"]
    assert next(c for c in fresh_game.combatants if c["name"] == "Gardist")["ally"] is True
    assert next(c for c in fresh_game.combatants if c["name"] == "Pirat")["zone"] == 2


def test_export_import_roundtrip(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "bestiary_upsert", "name": "Goblin"})
    data = fresh_game.export_data()
    fresh_game.roster = []
    fresh_game.bestiary = []
    bericht = fresh_game.import_data(data)
    assert bericht["ok"] is True
    assert bericht["verworfen"] == 0
    assert [r["name"] for r in fresh_game.roster] == ["Held"]
    assert [b["name"] for b in fresh_game.bestiary] == ["Goblin"]


def test_import_sortiert_muell_aus(fresh_game):
    """Eine kaputte Datei darf die Charakterliste nicht mit Muell fuellen -
    Importieren ERSETZT sie ja."""
    bericht = fresh_game.import_data({
        "roster": [{"name": "Held"}, {"kein": "name"}, "Text statt Objekt", None],
    })
    assert bericht["ok"] is True
    assert bericht["uebernommen"]["Charaktere"] == 1
    assert bericht["verworfen"] == 3
    assert [r["name"] for r in fresh_game.roster] == ["Held"]


def test_import_lehnt_fremde_datei_ab(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    bericht = fresh_game.import_data({"irgendwas": 123})
    assert bericht["ok"] is False
    assert bericht["fehler"]
    assert [r["name"] for r in fresh_game.roster] == ["Held"]   # nichts angefasst


def test_import_lehnt_nicht_json_objekt_ab(fresh_game):
    bericht = fresh_game.import_data(["Liste statt Objekt"])
    assert bericht["ok"] is False
    assert "keine Sicherungsdatei" in bericht["fehler"]


def test_set_zone_clamped(fresh_game):
    c = _add_npc(fresh_game, "A", zone=1)
    fresh_game.apply({"type": "set_zone", "id": c["id"], "zone": 9})
    assert fresh_game._combatant(c["id"])["zone"] == 4
    fresh_game.apply({"type": "set_zone", "id": c["id"], "zone": -3})
    assert fresh_game._combatant(c["id"])["zone"] == 0


def test_roster_add_with_zone(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    rid = fresh_game.roster[-1]["id"]
    fresh_game.apply({"type": "add_from_roster", "id": rid, "zone": 3})
    c = fresh_game.combatants[-1]
    assert c["kind"] == "player" and c["zone"] == 3


def test_bestiary_and_ally_add_with_zone(fresh_game):
    fresh_game.apply({"type": "bestiary_upsert", "name": "Pirat"})
    fresh_game.apply({"type": "add_npc_from_bestiary", "id": fresh_game.bestiary[-1]["id"], "zone": 2})
    enemy = fresh_game.combatants[-1]
    assert enemy["kind"] == "npc" and enemy["ally"] is False and enemy["zone"] == 2

    fresh_game.apply({"type": "ally_upsert", "name": "Gardist"})
    fresh_game.apply({"type": "add_ally_from_library", "id": fresh_game.allies[-1]["id"], "zone": 0})
    ally = fresh_game.combatants[-1]
    assert ally["ally"] is True and ally["zone"] == 0


def test_npc_verstaerkung_kopiert_werte_und_zaehlt_weiter(fresh_game):
    fresh_game.apply({"type": "add_npc", "name": "Wolkenhai", "zone": 4, "anon": True,
                      "parade": "6", "robustheit": "8", "image": "/uploads/hai.png"})
    hai = fresh_game.combatants[-1]
    fresh_game.apply({"type": "set_status", "id": hai["id"], "shaken": True})
    fresh_game.apply({"type": "npc_verstaerkung", "id": hai["id"], "count": 2})
    haie = [c for c in fresh_game.combatants if c["name"].startswith("Wolkenhai")]
    assert [c["name"] for c in haie] == ["Wolkenhai 1", "Wolkenhai 2", "Wolkenhai 3"]
    neu = haie[-1]
    assert neu["zone"] == 4 and neu["anon"] is True and neu["image"] == "/uploads/hai.png"
    assert neu["parade"] == hai["parade"] and neu["robustheit"] == hai["robustheit"]
    assert not neu["status"]["shaken"]          # Zustand bleibt beim Original


def test_npc_verstaerkung_nicht_fuer_spieler(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    held = fresh_game.combatants[-1]
    fresh_game.apply({"type": "npc_verstaerkung", "id": held["id"]})
    assert len(fresh_game.combatants) == 1


def test_clear_defeated_removes_only_enemies(fresh_game):
    enemy = _add_npc(fresh_game, "Feind")
    fresh_game.apply({"type": "ally_upsert", "name": "Freund"})
    fresh_game.apply({"type": "add_ally_from_library", "id": fresh_game.allies[-1]["id"]})
    ally = fresh_game.combatants[-1]
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    player = fresh_game.combatants[-1]

    for c in (enemy, ally, player):
        fresh_game.apply({"type": "set_status", "id": c["id"], "out": True})
    fresh_game.apply({"type": "clear_defeated"})

    names = [c["name"] for c in fresh_game.combatants]
    assert "Feind" not in names          # Gegner entfernt
    assert "Freund" in names             # Verbündeter bleibt
    assert "Held" in names               # Spieler bleibt


def test_neue_runde_entfernt_ausgeschaltete_gegner(fresh_game):
    """Ausgeschaltete Gegner bekommen keine Karte mehr, sondern verschwinden
    beim Austeilen aus dem Kampf. Verbündete und Spieler bleiben."""
    enemy = _add_npc(fresh_game, "Feind")
    stehend = _add_npc(fresh_game, "Stehend")
    fresh_game.apply({"type": "ally_upsert", "name": "Freund"})
    fresh_game.apply({"type": "add_ally_from_library", "id": fresh_game.allies[-1]["id"]})
    ally = fresh_game.combatants[-1]
    fresh_game.apply({"type": "new_round"})
    for c in (enemy, ally):
        fresh_game.apply({"type": "set_status", "id": c["id"], "out": True})
    # Bis zur nächsten Runde bleiben sie sichtbar.
    assert "Feind" in [c["name"] for c in fresh_game.combatants]

    fresh_game.apply({"type": "new_round"})
    namen = {c["name"]: c for c in fresh_game.combatants}
    assert "Feind" not in namen
    assert namen["Stehend"]["card"] is not None
    assert "Freund" in namen
    # Karten gehen nicht verloren: Deck + Ablage + ausgeteilt = 54.
    ausgeteilt = sum(1 for c in fresh_game.combatants if c.get("card") and not c.get("karteGeteilt"))
    assert len(fresh_game.deck) + len(fresh_game.discard) + ausgeteilt == 54


def test_kampf_beenden_tisch_wie_am_anfang(fresh_game):
    """🏁 Kampf beenden: Gegner/Verbündete weg, Spieler bleiben im Spiel (nicht
    pausiert) - so zeigen die Handys sofort „Gerade kein Kampf"."""
    enemy = _add_npc(fresh_game, "Feind")
    fresh_game.apply({"type": "group_create", "name": "Bande", "ids": [enemy["id"]]})
    fresh_game.apply({"type": "ally_upsert", "name": "Freund"})
    fresh_game.apply({"type": "add_ally_from_library", "id": fresh_game.allies[-1]["id"]})
    for name in ("Held", "Fehlt"):
        fresh_game.apply({"type": "roster_upsert", "name": name, "isWildCard": True})
        fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    held, fehlt = [c for c in fresh_game.combatants if c["kind"] == "player"]
    fresh_game.apply({"type": "bench", "id": fehlt["id"]})
    fresh_game.apply({"type": "new_round"})
    fresh_game.apply({"type": "set_zone", "id": held["id"], "zone": 0})
    fresh_game.apply({"type": "apply_hit", "id": held["id"], "steigerungen": 1})
    wunden = fresh_game._combatant(held["id"])["status"]["wounds"]

    fresh_game.apply({"type": "end_combat"})

    assert sorted(c["name"] for c in fresh_game.combatants) == ["Fehlt", "Held"]
    held, fehlt = fresh_game._combatant(held["id"]), fresh_game._combatant(fehlt["id"])
    assert held["benched"] is False and held["card"] is None
    assert held["zone"] == 1                                   # zurück in der Startzone
    assert held["status"]["wounds"] == wunden                  # Wunden bleiben
    assert fehlt["benched"] is True                            # wer fehlte, fehlt weiter
    assert fresh_game.groups == [] and fresh_game.requests == []
    assert fresh_game.round == 0 and fresh_game.active_id is None
    assert len(fresh_game.deck) == 54 and fresh_game.discard == []

    fresh_game.apply({"type": "undo"})                         # Fehlklick: Kampf ist wieder da
    assert any(c["name"] == "Feind" for c in fresh_game.combatants)
    assert fresh_game.round == 1


def test_clear_all_removes_npcs_and_benches_players(fresh_game):
    enemy = _add_npc(fresh_game, "Feind")
    fresh_game.apply({"type": "group_create", "name": "Bande", "ids": [enemy["id"]]})
    fresh_game.apply({"type": "ally_upsert", "name": "Freund"})
    fresh_game.apply({"type": "add_ally_from_library", "id": fresh_game.allies[-1]["id"]})
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    fresh_game.apply({"type": "new_round"})

    fresh_game.apply({"type": "clear_all"})

    assert [c["name"] for c in fresh_game.combatants] == ["Held"]   # nur der Spieler bleibt
    held = fresh_game.combatants[0]
    assert held["benched"] is True and held["card"] is None      # aus dem Kampf, nicht vom Board
    assert fresh_game.groups == []
    assert fresh_game.round == 0 and fresh_game.active_id is None
    assert len(fresh_game.deck) == 54 and fresh_game.discard == []   # alle Karten zurück

    fresh_game.apply({"type": "unbench_all"})                   # nächster Kampf: alle wieder rein
    assert fresh_game.combatants[0]["benched"] is False
    fresh_game.apply({"type": "undo"})

    fresh_game.apply({"type": "undo"})                          # Versehen? Rückgängig holt alles zurück
    assert {"Feind", "Freund", "Held"} <= {c["name"] for c in fresh_game.combatants}


def test_bennies_are_remembered_on_the_character(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    char_id = fresh_game.roster[-1]["id"]
    fresh_game.apply({"type": "add_from_roster", "id": char_id})
    held = fresh_game.combatants[-1]
    start = held["bennies"]
    fresh_game.apply({"type": "benny_adjust", "id": held["id"], "delta": 2})

    # Figur fliegt raus und kommt neu -> der Stand bleibt, nicht der Startwert.
    fresh_game.apply({"type": "remove_combatant", "id": held["id"]})
    fresh_game.apply({"type": "add_from_roster", "id": char_id})
    assert fresh_game.combatants[-1]["bennies"] == start + 2

    # Charakter bearbeiten verliert den gemerkten Stand nicht.
    fresh_game.apply({"type": "roster_upsert", "id": char_id, "name": "Held II", "isWildCard": True})
    assert fresh_game.roster[-1]["bennies"] == start + 2

    # Auffrischen setzt auch den gemerkten Stand zurück.
    fresh_game.apply({"type": "benny_refresh"})
    assert fresh_game.roster[-1]["bennies"] == start


def test_message_can_carry_bennies(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    tessa_char = fresh_game.roster[-1]["id"]
    fresh_game.apply({"type": "roster_upsert", "name": "Vorn", "isWildCard": True})
    vorn_char = fresh_game.roster[-1]["id"]
    p1 = fresh_game.register_player("P1", tessa_char, None)["id"]
    fresh_game.register_player("P2", vorn_char, None)
    tessa = next(c for c in fresh_game.combatants if c["name"] == "Tessa")
    vorn = next(c for c in fresh_game.combatants if c["name"] == "Vorn")
    t0, v0 = tessa["bennies"], vorn["bennies"]

    fresh_game.apply({"type": "message", "target": p1, "text": "Gut gespielt!", "bennies": 1})
    assert tessa["bennies"] == t0 + 1 and vorn["bennies"] == v0      # nur die Empfängerin
    assert "+1 Benny" in fresh_game.messages[-1]["text"]

    fresh_game.apply({"type": "message", "target": "all", "text": "", "bennies": 2})   # ohne Text geht auch
    assert tessa["bennies"] == t0 + 3 and vorn["bennies"] == v0 + 2
    assert fresh_game.messages[-1]["text"] == "🪙 +2 Bennies"


def test_rejoin_before_resume_keeps_saved_session(fresh_game):
    """Neustart mitten im Abend: Die Handys melden sich automatisch wieder an,
    BEVOR der SL „Fortsetzen" klickt. Das darf den gespeicherten Kampf nicht
    überschreiben, und das Handy muss danach wieder zu seiner Figur passen."""
    from server import game as game_mod
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    pid = fresh_game.register_player("Stefan", char, None)["id"]
    _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "new_round"})          # speichert den Kampf

    neu = game_mod.Game()                            # „Server-Neustart"
    assert neu.resume_available
    neu.register_player("Stefan", char, pid)         # Handy meldet sich sofort wieder
    neu.save_session()                               # (so wie app.py es beim Beitritt tut)
    assert neu.resume_available                      # Fortsetzen ist noch möglich
    assert neu.resume_session()
    namen = {c["name"] for c in neu.combatants}
    assert namen == {"Tessa", "Ork"} and neu.round == 1    # der Kampf ist noch da
    tessa = next(c for c in neu.combatants if c["name"] == "Tessa")
    assert tessa["playerId"] == pid                  # und das Handy passt zu seiner Figur


def test_sheet_is_kept_on_character_and_sanitized(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    pid = fresh_game.register_player("Stefan", char, None)["id"]
    tessa = next(c for c in fresh_game.combatants if c["playerId"] == pid)
    undo_vorher = len(fresh_game._history)

    fresh_game.apply({"type": "sheet_update", "id": tessa["id"], "bogen": {
        "parade": "7", "robustheit": "8", "panzer": "2", "tempo": "6", "rennen": "W6",
        "attribute": {"ge": "W8", "ve": "W99", "hack": "W12"},
        "fertigkeiten": [{"name": "Kämpfen", "wert": "W8"}, {"name": ""}],
        "waffen": [{"name": "Rapier", "schaden": "St+W4", "info": "Parade +1"}],
        "talente": ["Flink", "x" * 500], "handicaps": ["Neugierig"], "ausruestung": ["Heiltrank ×3"],
        "boese": "<script>",
    }})
    bogen = fresh_game.roster[-1]["bogen"]
    assert bogen["attribute"] == {"ge": "W8", "ve": "", "wi": "", "st": "", "ko": ""}   # Unsinn raus
    assert [f["name"] for f in bogen["fertigkeiten"]] == ["Kämpfen"]                   # leere Zeile raus
    assert len(bogen["talente"][1]) == 160 and "boese" not in bogen
    assert len(fresh_game._history) == undo_vorher          # kein Eintrag im Rückgängig des SL

    # Figur fliegt raus, Spieler kommt neu: der Bogen ist wieder da.
    fresh_game.apply({"type": "remove_combatant", "id": tessa["id"]})
    fresh_game.register_player("Stefan", char, None)
    neu = next(c for c in fresh_game.combatants if c.get("characterId") == char)
    assert neu["bogen"]["waffen"][0]["name"] == "Rapier"
    # SL bearbeitet den Charakter -> Bogen bleibt erhalten.
    fresh_game.apply({"type": "roster_upsert", "id": char, "name": "Tessa", "isWildCard": True})
    assert fresh_game.roster[-1]["bogen"]["parade"] == "7"


def test_effects_count_down_each_new_round(fresh_game):
    ork = _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "new_round"})
    fresh_game.apply({"type": "effect_add", "id": ork["id"], "name": "Betäubt", "runden": 2})
    fresh_game.apply({"type": "effect_add", "id": ork["id"], "name": "Brennt", "runden": 0})   # ohne Ablauf
    ork = fresh_game._combatant(ork["id"])

    fresh_game.apply({"type": "deal_current"})          # gleiche Runde neu austeilen: zählt NICHT
    assert [e["runden"] for e in ork["effekte"]] == [2, 0]

    fresh_game.apply({"type": "new_round"})
    assert [e["runden"] for e in ork["effekte"]] == [1, 0]
    fresh_game.apply({"type": "new_round"})
    assert [e["name"] for e in ork["effekte"]] == ["Brennt"]   # Betäubt abgelaufen
    assert "Betäubt bei Ork ist abgelaufen" in fresh_game.effekt_meldungen[-1]["text"]

    brennt = ork["effekte"][0]["id"]
    fresh_game.apply({"type": "effect_remove", "id": ork["id"], "effekt": brennt})
    assert ork["effekte"] == []


def test_effect_adjust_never_drops_to_zero(fresh_game):
    ork = _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "effect_add", "id": ork["id"], "name": "Schutz", "runden": 1})
    eff = fresh_game._combatant(ork["id"])["effekte"][0]
    fresh_game.apply({"type": "effect_adjust", "id": ork["id"], "effekt": eff["id"], "delta": -1})
    assert fresh_game._combatant(ork["id"])["effekte"][0]["runden"] == 1   # Entfernen geht über ✕
    fresh_game.apply({"type": "effect_adjust", "id": ork["id"], "effekt": eff["id"], "delta": 1})
    assert fresh_game._combatant(ork["id"])["effekte"][0]["runden"] == 2


def test_remove_active_advances(fresh_game):
    a = _add_npc(fresh_game, "A")
    b = _add_npc(fresh_game, "B")
    fresh_game.apply({"type": "new_round"})
    active = fresh_game.active_id
    fresh_game.apply({"type": "remove_combatant", "id": active})
    assert fresh_game.active_id != active
    assert active not in [c["id"] for c in fresh_game.combatants]


def test_undo_restores_previous_state(fresh_game):
    _add_npc(fresh_game, "A")
    assert len(fresh_game.combatants) == 1
    _add_npc(fresh_game, "B")
    assert len(fresh_game.combatants) == 2
    fresh_game.apply({"type": "undo"})
    assert len(fresh_game.combatants) == 1


def test_erholen_vom_handy_gilt_sofort(fresh_game):
    """Probe geschafft / Benny: ohne Bestätigung durch den SL, er bekommt nur
    eine Einblendung."""
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    c = fresh_game.combatants[-1]
    c["bennies"] = 2
    fresh_game.apply({"type": "set_status", "id": c["id"], "shaken": True})
    fresh_game.apply({"type": "request", "combatantId": c["id"], "kind": "status", "detail": {"shaken": False}})
    assert c["status"]["shaken"] is False and fresh_game.requests == []
    assert "erholt" in fresh_game.effekt_meldungen[-1]["text"]

    fresh_game.apply({"type": "set_status", "id": c["id"], "shaken": True})
    fresh_game.apply({"type": "request", "combatantId": c["id"], "kind": "recover", "detail": {"benny": True}})
    assert c["status"]["shaken"] is False and c["bennies"] == 1
    assert fresh_game.effekt_meldungen[-1]["icon"] == "🪙"

    # Ohne Benny passiert beim Benny-Weg nichts (und keine Meldung).
    c["bennies"] = 0
    fresh_game.apply({"type": "set_status", "id": c["id"], "shaken": True})
    anzahl = len(fresh_game.effekt_meldungen)
    fresh_game.apply({"type": "request", "combatantId": c["id"], "kind": "recover", "detail": {"benny": True}})
    assert c["status"]["shaken"] is True and len(fresh_game.effekt_meldungen) == anzahl


def test_timer_haelt_bei_angriff(fresh_game):
    """Wer angreift, muss würfeln - die Zug-Uhr hält an. (Erholen: siehe
    test_angeschlagen_uhr_wartet_auf_probe.)"""
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    held = fresh_game.combatants[-1]
    feind = _add_npc(fresh_game, "Feind")
    fresh_game.apply({"type": "new_round"})

    def dran_mit_uhr():
        fresh_game.apply({"type": "set_active", "id": held["id"]})
        fresh_game.apply({"type": "release"})
        assert fresh_game.timer_ends_at is not None

    dran_mit_uhr()
    fresh_game.apply({"type": "timer_halt", "id": held["id"]})
    assert fresh_game.timer_ends_at is None and fresh_game.phase == "running"

    dran_mit_uhr()
    fresh_game.apply({"type": "request", "combatantId": held["id"], "kind": "attack",
                      "detail": {"targetId": feind["id"]}})
    assert fresh_game.timer_ends_at is None

    # Wer NICHT dran ist, hält fremde Uhren nicht an.
    dran_mit_uhr()
    fresh_game.apply({"type": "timer_halt", "id": feind["id"]})
    assert fresh_game.timer_ends_at is not None


def _angeschlagen_dran(g):
    g.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    g.apply({"type": "add_from_roster", "id": g.roster[-1]["id"]})
    held = g.combatants[-1]
    held["bennies"] = 2
    feind = _add_npc(g, "Feind")
    # Ohne Joker im Stapel: sonst zahlte der Joker-Lohn ab und zu einen Benny
    # dazu und „bennies == 1" nach dem Erholen-Benny war zufällig rot.
    g.deck = [k for k in g.deck if "joker" not in str(k.get("id", ""))]
    g.apply({"type": "new_round"})

    def dran():
        g.apply({"type": "set_status", "id": held["id"], "shaken": True})
        g.apply({"type": "set_active", "id": held["id"]})
        g.apply({"type": "release"})
    return held, feind, dran


def test_angeschlagen_uhr_wartet_auf_probe(fresh_game):
    """Kalle, 25.11.2026: Angeschlagen zu Zugbeginn - die Uhr startet erst,
    wenn die Probe entschieden ist (geschafft, Benny oder verpatzt)."""
    g = fresh_game
    held, _, dran = _angeschlagen_dran(g)

    # Geschafft (vom Handy)
    dran()
    assert g.phase == "running" and g.timer_ends_at is None
    assert g.snapshot()["probeWartet"] == held["id"]
    g.apply({"type": "request", "combatantId": held["id"], "kind": "status", "detail": {"shaken": False}})
    assert g.timer_ends_at is not None and g.probe_wartet_id is None

    # Benny (vom Handy)
    dran()
    assert g.timer_ends_at is None
    # Vorher zählen: zieht jemand beim Austeilen einen Joker, gibt der
    # Joker-Lohn (seit 2.0.68) allen +1 – sonst wackelt der Test zufällig.
    vorher = held["bennies"]
    g.apply({"type": "request", "combatantId": held["id"], "kind": "recover", "detail": {"benny": True}})
    assert g.timer_ends_at is not None and held["bennies"] == vorher - 1

    # Erholt per SL-Leiste
    dran()
    g.apply({"type": "recover", "id": held["id"]})
    assert g.timer_ends_at is not None

    # Verpatzt: bleibt angeschlagen, Uhr läuft, Zug geht weiter
    dran()
    g.apply({"type": "probe_verpatzt", "id": held["id"]})
    assert held["status"]["shaken"] is True
    assert g.timer_ends_at is not None and g.active_id == held["id"] and g.phase == "running"
    assert g.snapshot()["probeVerpatzt"] == held["id"]


def test_probe_verpatzt_vor_freigabe_und_naechster_zug(fresh_game):
    g = fresh_game
    held, feind, dran = _angeschlagen_dran(g)
    # Schon vor der Freigabe verpatzt -> Freigabe startet die Uhr sofort.
    g.apply({"type": "set_status", "id": held["id"], "shaken": True})
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "probe_verpatzt", "id": held["id"]})
    g.apply({"type": "release"})
    assert g.timer_ends_at is not None
    # Nächster Zug räumt den Merker ab; wer nicht dran ist, kann nicht verpatzen.
    g.apply({"type": "confirm_turn"})
    assert g.probe_verpatzt_id is None
    g.apply({"type": "probe_verpatzt", "id": held["id"]})
    assert g.probe_verpatzt_id is None


def test_nicht_angeschlagen_uhr_wie_immer(fresh_game):
    g = fresh_game
    held, _, _ = _angeschlagen_dran(g)
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    assert g.timer_ends_at is not None and g.probe_wartet_id is None
    # Wunden-Funktion aus: kein Warten, auch wenn angeschlagen.
    g.apply({"type": "set_status", "id": held["id"], "shaken": True})
    g.funktionen["wunden"] = False
    g.apply({"type": "set_active", "id": held["id"]})
    g.apply({"type": "release"})
    assert g.timer_ends_at is not None


def test_spieler_angriff_eigener_schalter(fresh_game):
    """Angreifen hat einen eigenen Schalter - unabhängig von den Anfragen.
    Erholen geht immer (keine Anfrage mehr)."""
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    held = fresh_game.combatants[-1]
    feind = _add_npc(fresh_game, "Feind")
    angriff = {"type": "request", "combatantId": held["id"], "kind": "attack", "detail": {"targetId": feind["id"]}}

    fresh_game.apply({"type": "set_requests_enabled", "on": False})
    assert fresh_game.snapshot()["spielerAngriff"] is True
    fresh_game.apply(angriff)
    assert [r["kind"] for r in fresh_game.requests] == ["attack"]   # trotz Anfragen aus

    fresh_game.apply({"type": "set_status", "id": held["id"], "shaken": True})
    fresh_game.apply({"type": "request", "combatantId": held["id"], "kind": "status", "detail": {"shaken": False}})
    assert held["status"]["shaken"] is False                        # Erholen geht immer

    fresh_game.apply({"type": "set_kampfhilfe", "name": "spielerAngriff", "on": False})
    assert fresh_game.requests == []                                # offener Angriff weg
    fresh_game.apply(angriff)
    assert fresh_game.requests == []                                # und kein neuer


def test_status_request_wounds_delta_applies(fresh_game):
    # Spieler mit Anfrage „Wunde +1" -> nach Freigabe genau +1.
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    c = fresh_game.combatants[-1]
    fresh_game.requests.append({
        "id": "req1", "combatantId": c["id"], "kind": "status",
        "detail": {"woundsDelta": 1}, "name": c["name"],
    })
    fresh_game.apply({"type": "resolve_request", "id": "req1", "apply": True})
    assert fresh_game._combatant(c["id"])["status"]["wounds"] == 1
    assert fresh_game.requests == []


def test_undo_restores_and_persists_libraries(fresh_game, tmp_path):
    """Undo muss Bibliotheken zurückholen UND die Dateien mitziehen –
    sonst steht nach einem Neustart wieder der rückgängig gemachte Stand da."""
    from server import game as gmod
    import json

    fresh_game.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    fresh_game.apply({"type": "bestiary_upsert", "name": "Goblin"})
    fresh_game.apply({"type": "ally_upsert", "name": "Gardist"})

    # Versehentlich alles löschen ...
    fresh_game.apply({"type": "roster_delete", "id": fresh_game.roster[-1]["id"]})
    fresh_game.apply({"type": "bestiary_delete", "id": fresh_game.bestiary[-1]["id"]})
    fresh_game.apply({"type": "ally_delete", "id": fresh_game.allies[-1]["id"]})
    assert fresh_game.roster == [] and fresh_game.bestiary == [] and fresh_game.allies == []

    # ... und dreimal rückgängig machen.
    for _ in range(3):
        fresh_game.apply({"type": "undo"})

    assert [r["name"] for r in fresh_game.roster] == ["Korgo"]
    assert [b["name"] for b in fresh_game.bestiary] == ["Goblin"]
    assert [a["name"] for a in fresh_game.allies] == ["Gardist"]

    # Und die Dateien auf Platte müssen dazu passen (sonst ist es nach dem
    # nächsten Start wieder weg).
    assert json.loads(gmod.ROSTER_FILE.read_text(encoding="utf-8"))[0]["name"] == "Korgo"
    assert json.loads(gmod.BESTIARY_FILE.read_text(encoding="utf-8"))[0]["name"] == "Goblin"
    assert json.loads(gmod.ALLIES_FILE.read_text(encoding="utf-8"))[0]["name"] == "Gardist"


def test_extra_has_two_wounds_max(fresh_game):
    """Hausregel 3: Statisten vertragen 2 Wunden, die dritte schaltet aus (Wild Cards: 3)."""
    fresh_game.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    extra = _add_npc(fresh_game, "Statist", wildcard=False)
    fresh_game.apply({"type": "set_status", "id": extra["id"], "wounds": 2})
    st = fresh_game._combatant(extra["id"])["status"]
    assert st["wounds"] == 2 and st["out"] is False
    fresh_game.apply({"type": "set_status", "id": extra["id"], "wounds": 3})
    st = fresh_game._combatant(extra["id"])["status"]
    assert st["wounds"] == 2 and st["out"] is True     # dritte Wunde -> K.O.

    wc = _add_npc(fresh_game, "Boss", wildcard=True)
    fresh_game.apply({"type": "set_status", "id": wc["id"], "wounds": 3})
    st = fresh_game._combatant(wc["id"])["status"]
    assert st["wounds"] == 3 and st["out"] is False     # Wild Card haelt 3 aus


def test_apply_hit_chain_for_extra(fresh_game):
    fresh_game.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    c = _add_npc(fresh_game, "Statist", wildcard=False)
    cid = c["id"]
    fresh_game.apply({"type": "apply_hit", "id": cid})          # angeschlagen
    assert fresh_game._combatant(cid)["status"]["shaken"] is True
    fresh_game.apply({"type": "apply_hit", "id": cid})          # 1. Wunde
    fresh_game.apply({"type": "apply_hit", "id": cid})          # 2. Wunde
    st = fresh_game._combatant(cid)["status"]
    assert st["wounds"] == 2 and st["out"] is False
    fresh_game.apply({"type": "apply_hit", "id": cid})          # 3. -> ausgeschaltet
    st = fresh_game._combatant(cid)["status"]
    assert st["wounds"] == 2 and st["out"] is True


def test_apply_hit_mit_steigerungen(fresh_game):
    """Steigerung beim Schaden: angeschlagen UND je Steigerung eine Wunde -
    auch wenn die Figur vorher unversehrt war."""
    c = _add_npc(fresh_game, "Boss", wildcard=True)
    cid = c["id"]
    fresh_game.apply({"type": "apply_hit", "id": cid, "steigerungen": 1})
    st = fresh_game._combatant(cid)["status"]
    assert st["shaken"] is True and st["wounds"] == 1
    fresh_game.apply({"type": "apply_hit", "id": cid, "steigerungen": 2})
    st = fresh_game._combatant(cid)["status"]
    assert st["wounds"] == 3 and st["out"] is False     # Wild Card hält 3 aus


def test_apply_hit_steigerungen_hausregel_und_unsinn(fresh_game):
    c = _add_npc(fresh_game, "Statist", wildcard=False)
    cid = c["id"]
    fresh_game.apply({"type": "apply_hit", "id": cid, "steigerungen": 3})   # 3. Wunde -> raus
    assert fresh_game._combatant(cid)["status"]["out"] is True
    d = _add_npc(fresh_game, "Statist2", wildcard=False)
    fresh_game.apply({"type": "apply_hit", "id": d["id"], "steigerungen": "quatsch"})
    st = fresh_game._combatant(d["id"])["status"]
    assert st["shaken"] is True and st["wounds"] == 0    # wie ein normaler Erfolg


def test_hold_allowed_for_everyone(fresh_game):
    """In Savage Worlds darf JEDE Figur abwarten – nicht nur Joker-Halter."""
    a = _add_npc(fresh_game, "Ohne Joker")
    fresh_game.apply({"type": "new_round"})
    assert fresh_game._combatant(a["id"])["card"] is not None
    fresh_game.apply({"type": "hold", "id": a["id"]})
    assert fresh_game._combatant(a["id"])["held"] is True
    fresh_game.apply({"type": "intervene", "id": a["id"]})
    assert fresh_game._combatant(a["id"])["held"] is False
    assert fresh_game.active_id == a["id"]


# --- Zugfolge (Szenarien aus dem Spieltest 11.10.2026) ----------------------

def _runde_mit(g, *namen):
    for n in namen:
        _add_npc(g, n)
    g.apply({"type": "new_round"})
    return [c["id"] for c in g.combatants]     # in Initiative-Reihenfolge


def _zug(g):
    g.apply({"type": "release"})
    g.apply({"type": "confirm_turn"})


def test_nach_eingreifen_kein_zweiter_zug_fuer_fertige(fresh_game):
    """A handelt, B wartet ab, C handelt, D ist dran - B greift ein. Danach
    ist D dran (nicht der schon fertige C, der bekam sonst zwei Züge)."""
    g = fresh_game
    a, b, c, d = _runde_mit(g, "A", "B", "C", "D")
    _zug(g)                                   # A
    g.apply({"type": "hold", "id": b})
    assert g.active_id == c
    _zug(g)                                   # C
    assert g.active_id == d
    g.apply({"type": "intervene", "id": b})
    g.apply({"type": "confirm_turn"})
    assert g.active_id == d


def test_zug_ueberspringt_ko_pausierte_und_abwartende(fresh_game):
    g = fresh_game
    a, b, c, d = _runde_mit(g, "A", "B", "C", "D")
    g.apply({"type": "set_status", "id": b, "out": True})
    g.apply({"type": "bench", "id": c, "on": True})
    _zug(g)
    assert g.active_id == d
    # Rundenende: niemand mehr dran -> die Leertaste teilt neu aus.
    _zug(g)
    assert g.active_id is None


def test_abwartender_bekommt_den_zug_nicht_automatisch(fresh_game):
    g = fresh_game
    a, b, c = _runde_mit(g, "A", "B", "C")
    g.apply({"type": "hold", "id": a})
    assert g.active_id == b
    g.apply({"type": "intervene", "id": a})
    g.apply({"type": "hold", "id": b})        # B wartet seinerseits ab
    g.apply({"type": "confirm_turn"})          # A fertig
    assert g.active_id == c


def test_nachzuegler_ohne_karte_ist_nicht_dran(fresh_game):
    """Mitten in der Runde dazugekommen (Handy tritt bei): keine Karte, also
    auch kein Zug - die Runde endet nach den anderen."""
    g = fresh_game
    a, b = _runde_mit(g, "A", "B")
    _add_npc(g, "Spät")
    _zug(g)
    _zug(g)
    assert g.active_id is None


def test_freigeben_nach_rundenende_faengt_nicht_von_vorn_an(fresh_game):
    g = fresh_game
    a, b = _runde_mit(g, "A", "B")
    _zug(g)
    _zug(g)
    g.apply({"type": "release"})
    assert g.active_id is None and g.phase != "running"


def test_ko_figur_kann_nicht_abwarten(fresh_game):
    g = fresh_game
    (a,) = _runde_mit(g, "A")
    g.apply({"type": "set_status", "id": a, "out": True})
    g.apply({"type": "hold", "id": a})
    assert g._combatant(a)["held"] is False


def test_aktiven_entfernen_springt_zum_naechsten_der_handeln_darf(fresh_game):
    g = fresh_game
    a, b, c = _runde_mit(g, "A", "B", "C")
    g.apply({"type": "set_status", "id": b, "out": True})
    g.apply({"type": "remove_combatant", "id": a})
    assert g.active_id == c


def test_conditions_toggle_is_reported_and_saved(fresh_game):
    """Der Zustaende-Schalter muss im Snapshot stehen (sonst springt die Checkbox
    in der Oberflaeche sofort zurueck) UND in den Einstellungen landen."""
    from server import game as gmod
    import json

    snap = fresh_game.snapshot()
    assert snap["conditionsEnabled"] is True
    assert snap["conditions"]                      # Zustaende sichtbar

    fresh_game.apply({"type": "set_conditions_enabled", "on": False})
    snap = fresh_game.snapshot()
    assert snap["conditionsEnabled"] is False      # <- das fehlte und war der Bug
    assert snap["conditions"] == {}                # ueberall ausgeblendet

    # Dauerhaft: steht in settings.json und ueberlebt einen Neustart
    saved = json.loads(gmod.SETTINGS_FILE.read_text(encoding="utf-8"))
    assert saved["conditionsEnabled"] is False

    fresh_game.apply({"type": "set_conditions_enabled", "on": True})
    assert fresh_game.snapshot()["conditionsEnabled"] is True


def test_requests_can_be_switched_off(fresh_game):
    """Der SL kann Anfragen ganz abschalten: Schalter wird gemeldet+gespeichert,
    offene Anfragen verschwinden, und neue werden serverseitig abgewiesen."""
    from server import game as gmod
    import json

    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    cid = fresh_game.combatants[-1]["id"]

    assert fresh_game.snapshot()["requestsEnabled"] is True
    fresh_game.apply({"type": "request", "combatantId": cid, "kind": "status",
                      "detail": {"shaken": True}, "label": "Angeschlagen"})
    assert len(fresh_game.requests) == 1

    fresh_game.apply({"type": "set_requests_enabled", "on": False})
    assert fresh_game.snapshot()["requestsEnabled"] is False
    assert fresh_game.requests == []                     # offene weggeraeumt
    assert json.loads(gmod.SETTINGS_FILE.read_text(encoding="utf-8"))["requestsEnabled"] is False

    # Ein veralteter Client darf nichts durchdruecken
    fresh_game.apply({"type": "request", "combatantId": cid, "kind": "status",
                      "detail": {"shaken": True}, "label": "Angeschlagen"})
    assert fresh_game.requests == []

    fresh_game.apply({"type": "set_requests_enabled", "on": True})
    fresh_game.apply({"type": "request", "combatantId": cid, "kind": "status",
                      "detail": {"shaken": True}, "label": "Angeschlagen"})
    assert len(fresh_game.requests) == 1


def test_datenordner_weicht_aus_statt_abzustuerzen(tmp_path, monkeypatch):
    r"""Nicht beschreibbarer Ort (App in C:\Programme / direkt aus dem Zip):
    die App muss ausweichen, nicht abstuerzen - sonst gibt es nicht mal ein Log."""
    from server import game
    gesperrt = tmp_path / "gesperrt"
    monkeypatch.setattr(game, "_dir_beschreibbar",
                        lambda p: "gesperrt" not in str(p))
    monkeypatch.setenv("SWI_DATA_DIR", str(gesperrt))
    ordner, ausgewichen = game._waehle_data_dir()

    assert "gesperrt" not in str(ordner)          # nicht der gesperrte Ort
    assert ausgewichen == str(gesperrt)           # und der Grund ist vermerkt


def test_datenordner_normal_ohne_hinweis(tmp_path, monkeypatch):
    """Beschreibbarer Ort: genau der wird genommen, ohne Ausweich-Hinweis."""
    from server import game
    monkeypatch.setenv("SWI_DATA_DIR", str(tmp_path / "daten"))
    ordner, ausgewichen = game._waehle_data_dir()

    assert ordner == tmp_path / "daten"
    assert ausgewichen is None


def _korgio(g):
    g.apply({"type": "roster_upsert", "name": "Korgio", "isWildCard": True})
    return g.roster[-1]["id"]


def test_wiederbeitritt_uebernimmt_figur_statt_zu_verdoppeln(fresh_game):
    """Kalle fliegt raus und waehlt Korgio erneut: Korgio darf NICHT zweimal
    auf dem Feld stehen - die vorhandene Figur wird uebernommen."""
    g = fresh_game
    cid = _korgio(g)
    erster = g.register_player("Kalle", character_id=cid, existing_player_id=None)
    figur = next(c for c in g.combatants if c.get("characterId") == cid)
    figur["wounds"] = 2                      # im Kampf schon Schaden kassiert
    g.set_player_connected(erster["id"], False)

    # Neuer Beitritt OHNE bekannte Spieler-ID (Speicher weg / rausgeflogen)
    zweiter = g.register_player("Kalle", character_id=cid, existing_player_id=None)

    figuren = [c for c in g.combatants if c.get("characterId") == cid]
    assert len(figuren) == 1                 # nicht verdoppelt
    assert figuren[0]["id"] == figur["id"]   # dieselbe Figur ...
    assert figuren[0]["wounds"] == 2         # ... mitsamt ihrem Zustand
    assert figuren[0]["playerId"] == zweiter["id"]
    assert erster["id"] not in [p["id"] for p in g.players]   # Karteileiche weg


def test_wiederbeitritt_nimmt_niemandem_die_figur_weg(fresh_game):
    """Ist der alte Spieler noch verbunden, bleibt sein Eintrag bestehen."""
    g = fresh_game
    cid = _korgio(g)
    erster = g.register_player("Kalle", character_id=cid, existing_player_id=None)

    g.register_player("Kalle (Zweitgeraet)", character_id=cid, existing_player_id=None)

    assert erster["id"] in [p["id"] for p in g.players]
    assert len([c for c in g.combatants if c.get("characterId") == cid]) == 1


def test_ohne_charakter_kein_gast_mehr(fresh_game):
    """Ohne Charakter entsteht kein „Gast", der als Figur ueberall mitspielt."""
    g = fresh_game
    assert g.register_player("Gast A", character_id=None, existing_player_id=None) is None
    assert g.register_player("Gast B", character_id=None, existing_player_id="plr-x") is None
    assert g.combatants == [] and g.players == []


def test_gleiche_gegner_werden_durchnummeriert(fresh_game):
    """Drei Orks sollen 'Ork 1', 'Ork 2', 'Ork 3' heissen - auch der erste."""
    g = fresh_game
    _add_npc(g, "Ork")
    assert g.combatants[-1]["name"] == "Ork"          # allein: keine Nummer
    _add_npc(g, "Ork")
    _add_npc(g, "Ork")
    namen = [c["name"] for c in g.combatants]
    assert namen == ["Ork 1", "Ork 2", "Ork 3"]       # der erste zieht nach


def test_nummerierung_stoert_andere_namen_nicht(fresh_game):
    g = fresh_game
    _add_npc(g, "Ork"); _add_npc(g, "Skree"); _add_npc(g, "Ork")
    assert [c["name"] for c in g.combatants] == ["Ork 1", "Skree", "Ork 2"]


def test_nummerierung_zaehlt_nach_dem_entfernen_weiter(fresh_game):
    """Ork 2 stirbt, der naechste wird Ork 3 - keine doppelten Nummern."""
    g = fresh_game
    for _ in range(3):
        _add_npc(g, "Ork")
    zweiter = next(c for c in g.combatants if c["name"] == "Ork 2")
    g.apply({"type": "remove_combatant", "id": zweiter["id"]})
    _add_npc(g, "Ork")
    namen = sorted(c["name"] for c in g.combatants)
    assert namen == ["Ork 1", "Ork 3", "Ork 4"]


def test_mehrere_gegner_auf_einmal(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "count": 3})
    assert [c["name"] for c in g.combatants] == ["Ork 1", "Ork 2", "Ork 3"]


def test_verdeckter_gegner_versteckt_den_namen_vor_spielern(fresh_game):
    """Der SL markiert einen Gegner als verdeckt - Spieler sehen einen
    Tarnnamen, und der echte Name verlaesst den Laptop gar nicht erst."""
    g = fresh_game
    _add_npc(g, "Schreckenswurm")
    g.apply({"type": "set_anon", "id": g.combatants[0]["id"], "on": True})

    sl = g.snapshot()
    spieler = g.snapshot(fuer_spieler=True)

    assert sl["combatants"][0]["name"] == "Schreckenswurm"
    getarnt = spieler["combatants"][0]
    assert getarnt["name"] != "Schreckenswurm"
    assert getarnt["anon"] is True
    assert "Schreckenswurm" not in json.dumps(spieler)


def test_verdeckt_gilt_nur_fuer_den_markierten_gegner(fresh_game):
    g = fresh_game
    _add_npc(g, "Ork")
    _add_npc(g, "Schattenkralle")
    g.apply({"type": "set_anon", "id": g.combatants[1]["id"], "on": True})

    namen = [c["name"] for c in g.snapshot(fuer_spieler=True)["combatants"]]
    assert namen[0] == "Ork"                    # bleibt sichtbar
    assert namen[1] != "Schattenkralle"         # ist verdeckt


def test_verdeckt_beim_anlegen_waehlbar(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Etwas Grosses", "anon": True})
    assert g.combatants[0]["anon"] is True
    assert "Etwas Grosses" not in json.dumps(g.snapshot(fuer_spieler=True))


def test_wieder_aufdecken(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "anon": True})
    g.apply({"type": "set_anon", "id": g.combatants[0]["id"], "on": False})
    assert g.snapshot(fuer_spieler=True)["combatants"][0]["name"] == "Ork"


def test_tarnname_bleibt_gleich(fresh_game):
    """Sonst flackert die Zeile bei jeder Aktualisierung."""
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "anon": True})
    assert g.snapshot(fuer_spieler=True)["combatants"][0]["name"] ==            g.snapshot(fuer_spieler=True)["combatants"][0]["name"]


def test_spieler_bekommen_das_bestiarium_nie(fresh_game):
    """Sonst stuenden die echten Namen dort weiterhin drin."""
    g = fresh_game
    g.apply({"type": "bestiary_upsert", "name": "Schreckenswurm"})
    assert g.snapshot(fuer_spieler=True)["bestiary"] == []
    assert g.snapshot()["bestiary"][0]["name"] == "Schreckenswurm"


def test_ohne_markierung_bleiben_namen_sichtbar(fresh_game):
    g = fresh_game
    _add_npc(g, "Ork")
    assert g.snapshot(fuer_spieler=True)["combatants"][0]["name"] == "Ork"


# --- Gruppen: mehrere Figuren gemeinsam bewegen ----------------------------

def _drei_orks(g):
    g.apply({"type": "add_npc", "name": "Ork", "count": 3, "zone": 4})
    return [c["id"] for c in g.combatants]


def test_gruppe_anlegen_und_gemeinsam_bewegen(fresh_game):
    g = fresh_game
    ids = _drei_orks(g)
    g.apply({"type": "group_create", "name": "Ork-Trupp", "ids": ids})
    gid = g.groups[0]["id"]

    g.apply({"type": "group_move", "group": gid, "zone": 2})

    assert [c["zone"] for c in g.combatants] == [2, 2, 2]
    assert g.groups[0]["name"] == "Ork-Trupp"


def test_gruppe_bewegt_nur_ihre_mitglieder(fresh_game):
    g = fresh_game
    ids = _drei_orks(g)
    _add_npc(g, "Einzelgaenger", zone=4)
    g.apply({"type": "group_create", "ids": ids[:2]})
    gid = g.groups[0]["id"]

    g.apply({"type": "group_move", "group": gid, "zone": 1})

    zonen = [c["zone"] for c in g.combatants]
    assert zonen == [1, 1, 4, 4]          # dritter Ork und Einzelgaenger bleiben


def test_pausierte_bleiben_beim_gruppenzug_stehen(fresh_game):
    g = fresh_game
    ids = _drei_orks(g)
    g.apply({"type": "group_create", "ids": ids})
    gid = g.groups[0]["id"]
    g.apply({"type": "bench", "id": ids[1], "on": True})

    g.apply({"type": "group_move", "group": gid, "zone": 0})

    assert [c["zone"] for c in g.combatants] == [0, 4, 0]


def test_figur_ist_immer_nur_in_EINER_gruppe(fresh_game):
    g = fresh_game
    ids = _drei_orks(g)
    g.apply({"type": "group_create", "name": "A", "ids": [ids[0]]})
    g.apply({"type": "group_create", "name": "B"})
    a, b = g.groups[0]["id"], g.groups[1]["id"]

    g.apply({"type": "group_assign", "id": ids[0], "group": b})

    assert g._mitglieder(a) == []
    assert [c["id"] for c in g._mitglieder(b)] == [ids[0]]


def test_gruppe_aufloesen_laesst_die_figuren_im_kampf(fresh_game):
    g = fresh_game
    ids = _drei_orks(g)
    g.apply({"type": "group_create", "ids": ids})
    gid = g.groups[0]["id"]

    g.apply({"type": "group_delete", "group": gid})

    assert g.groups == []
    assert len(g.combatants) == 3
    assert all(c.get("groupId") is None for c in g.combatants)


def test_gruppen_ueberleben_neustart_und_undo(fresh_game):
    g = fresh_game
    ids = _drei_orks(g)
    g.apply({"type": "group_create", "name": "Ork-Trupp", "ids": ids})
    g.save_session()

    g.groups = []                      # so, als waere die App neu gestartet
    g.combatants = []
    assert g.resume_session()
    assert g.groups[0]["name"] == "Ork-Trupp"
    assert len(g._mitglieder(g.groups[0]["id"])) == 3

    g.apply({"type": "group_delete", "group": g.groups[0]["id"]})
    g.apply({"type": "undo"})
    assert g.groups and g.groups[0]["name"] == "Ork-Trupp"


def test_verwaiste_zuordnung_wird_beim_laden_geloest(fresh_game):
    """Alte Sitzung mit geloeschter Gruppe darf keine Karteileiche hinterlassen."""
    g = fresh_game
    _drei_orks(g)
    for c in g.combatants:
        c["groupId"] = "grp-gibtsnichtmehr"
    g.save_session()
    g.resume_session()
    assert all(c["groupId"] is None for c in g.combatants)


# --- Bilder aufraeumen -----------------------------------------------------

def test_verwaiste_bilder_erkennen(fresh_game, tmp_path, monkeypatch):
    """Nur Bilder loeschen, auf die WIRKLICH nichts mehr zeigt."""
    from server import game as gm
    ordner = tmp_path / "uploads"
    ordner.mkdir()
    monkeypatch.setattr(gm, "UPLOAD_DIR", ordner)
    for name in ["benutzt.png", "im_bestiarium.png", "in_begegnung.png", "verwaist.png"]:
        (ordner / name).write_bytes(b"x" * 10)

    g = fresh_game
    _add_npc(g, "Ork")
    g.combatants[0]["image"] = "/uploads/benutzt.png"
    g.bestiary.append({"id": "b1", "name": "Skree", "image": "/uploads/im_bestiarium.png"})
    g.encounters.append({"id": "e1", "name": "Hinterhalt",
                         "members": [{"name": "Wache", "image": "/uploads/in_begegnung.png"}]})

    verwaist = [p.name for p in g.verwaiste_bilder()]
    assert verwaist == ["verwaist.png"]


def test_aufraeumen_loescht_nur_verwaiste(fresh_game, tmp_path, monkeypatch):
    from server import game as gm
    ordner = tmp_path / "uploads"
    ordner.mkdir()
    monkeypatch.setattr(gm, "UPLOAD_DIR", ordner)
    (ordner / "behalten.png").write_bytes(b"x" * 100)
    (ordner / "weg.png").write_bytes(b"x" * 250)

    g = fresh_game
    _add_npc(g, "Ork")
    g.combatants[0]["image"] = "/uploads/behalten.png"

    ergebnis = g.bilder_aufraeumen()

    assert ergebnis["geloescht"] == 1
    assert ergebnis["bytes"] == 250
    assert (ordner / "behalten.png").exists()
    assert not (ordner / "weg.png").exists()


# --- Zuege automatisch freigeben -------------------------------------------

def test_ohne_auto_freigabe_wartet_die_runde(fresh_game):
    g = fresh_game
    _add_npc(g, "Ork"); _add_npc(g, "Skree")
    g.apply({"type": "deal"})
    g.apply({"type": "release"})
    g.apply({"type": "confirm_turn"})
    assert g.phase == "gate"          # SL muss freigeben
    assert g.timer_ends_at is None


def test_mit_auto_freigabe_laeuft_der_naechste_zug_sofort(fresh_game):
    g = fresh_game
    _add_npc(g, "Ork"); _add_npc(g, "Skree")
    g.apply({"type": "set_auto_release", "on": True})
    g.apply({"type": "deal"})
    g.apply({"type": "release"})
    g.apply({"type": "confirm_turn"})
    assert g.phase == "running"       # kein Klick noetig
    assert g.timer_ends_at is not None


def test_auto_freigabe_stoppt_am_rundenende(fresh_game):
    """Ist niemand mehr dran, darf nicht ins Leere weitergeschaltet werden."""
    g = fresh_game
    _add_npc(g, "Ork")
    g.apply({"type": "set_auto_release", "on": True})
    g.apply({"type": "deal"})
    g.apply({"type": "release"})
    g.apply({"type": "confirm_turn"})
    assert g.active_id is None
    assert g.phase == "gate"


# --- Mehrfachauswahl: mehrere Figuren auf einmal umsetzen -------------------

def test_mehrere_auf_einmal_umsetzen(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "count": 4, "zone": 4})
    ids = [c["id"] for c in g.combatants[:3]]

    g.apply({"type": "set_zone_many", "ids": ids, "zone": 1})

    assert [c["zone"] for c in g.combatants] == [1, 1, 1, 4]


def test_umsetzen_ist_EIN_schritt_fuers_rueckgaengig(fresh_game):
    """Sonst muesste der SL viermal auf Rueckgaengig klicken."""
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "count": 3, "zone": 4})
    ids = [c["id"] for c in g.combatants]

    g.apply({"type": "set_zone_many", "ids": ids, "zone": 0})
    assert [c["zone"] for c in g.combatants] == [0, 0, 0]

    g.apply({"type": "undo"})
    assert [c["zone"] for c in g.combatants] == [4, 4, 4]


def test_pausierte_und_ausgeschaltete_bleiben_stehen(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "count": 3, "zone": 4})
    ids = [c["id"] for c in g.combatants]
    g.apply({"type": "bench", "id": ids[1], "on": True})
    g.apply({"type": "set_status", "id": ids[2], "out": True})

    g.apply({"type": "set_zone_many", "ids": ids, "zone": 0})

    assert [c["zone"] for c in g.combatants] == [0, 4, 4]


def test_unbekannte_ids_stoeren_nicht(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "zone": 4})
    echte = g.combatants[0]["id"]
    g.apply({"type": "set_zone_many", "ids": [echte, "gibtsnicht"], "zone": 2})
    assert g.combatants[0]["zone"] == 2


def test_gruppenzug_laesst_ausgeschaltete_stehen(fresh_game):
    """Deckt den Fehler ab, dass 'out' im Status-Objekt liegt: ausgeschaltete
    Gegner sind beim Gruppenzug mitgewandert."""
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Ork", "count": 3, "zone": 4})
    ids = [c["id"] for c in g.combatants]
    g.apply({"type": "group_create", "ids": ids})
    g.apply({"type": "set_status", "id": ids[2], "out": True})

    g.apply({"type": "group_move", "group": g.groups[0]["id"], "zone": 0})

    assert [c["zone"] for c in g.combatants] == [0, 0, 4]


# --- Charakter darf niemandem weggenommen werden ---------------------------

def test_aktiv_gespielter_charakter_gilt_als_belegt(fresh_game):
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgio", "isWildCard": True})
    cid = g.roster[-1]["id"]
    g.register_player("Kalle", character_id=cid, existing_player_id=None)

    assert g.charakter_aktiv_belegt(cid) == "Korgio"


def test_getrennter_spieler_blockiert_nicht(fresh_game):
    """Genau dafuer ist die Uebernahme da: Verbindung weg oder Speicher leer."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgio", "isWildCard": True})
    cid = g.roster[-1]["id"]
    p = g.register_player("Kalle", character_id=cid, existing_player_id=None)
    g.set_player_connected(p["id"], False)

    assert g.charakter_aktiv_belegt(cid) is None


def test_eigener_wiederbeitritt_blockiert_sich_nicht_selbst(fresh_game):
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgio", "isWildCard": True})
    cid = g.roster[-1]["id"]
    p = g.register_player("Kalle", character_id=cid, existing_player_id=None)

    assert g.charakter_aktiv_belegt(cid, ausser_player_id=p["id"]) is None


def test_freier_charakter_ist_nicht_belegt(fresh_game):
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgio", "isWildCard": True})
    assert g.charakter_aktiv_belegt(g.roster[-1]["id"]) is None


def test_alle_aus_der_bibliothek_bekommen_das_bild(fresh_game):
    """Das Bild wurde frueher NACH dem Anlegen auf combatants[-1] gesetzt -
    bei 'Anzahl 3' bekam damit nur der letzte Gegner ein Portraet."""
    g = fresh_game
    g.apply({"type": "bestiary_upsert", "name": "Ork"})
    g.bestiary[-1]["image"] = "/uploads/ork.png"

    g.apply({"type": "add_npc_from_bestiary", "id": g.bestiary[-1]["id"], "count": 3})

    assert [c["image"] for c in g.combatants] == ["/uploads/ork.png"] * 3
    assert [c["name"] for c in g.combatants] == ["Ork 1", "Ork 2", "Ork 3"]


def test_verbuendeter_behaelt_bild_und_seite(fresh_game):
    g = fresh_game
    g.apply({"type": "ally_upsert", "name": "Wache"})
    g.allies[-1]["image"] = "/uploads/wache.png"

    g.apply({"type": "add_ally_from_library", "id": g.allies[-1]["id"]})

    c = g.combatants[-1]
    assert c["ally"] is True
    assert c["image"] == "/uploads/wache.png"
    assert c["zone"] == 1          # DEFAULT_ZONE_PLAYER


# --- Beitritt mit veralteter Charakter-ID (Stefans Fall "Korgo") -----------

def test_veraltete_charakter_id_wird_abgelehnt_statt_figurlos(fresh_game):
    """Eine ID aus einer frueheren Runde darf keinen Spieler OHNE Figur
    erzeugen - das Handy hing sonst in der Beitrittsschleife."""
    g = fresh_game
    anzahl_vorher = len(g.players)
    ergebnis = g.register_player("Seppl", character_id="char-gibtsnichtmehr",
                                 existing_player_id="plr-vonfrueher")
    assert ergebnis is None
    assert len(g.players) == anzahl_vorher        # keine Karteileiche


def test_nach_ablehnung_klappt_der_richtige_charakter(fresh_game):
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    korgo = g.roster[-1]["id"]
    g.register_player("Seppl", character_id="char-gibtsnichtmehr",
                      existing_player_id="plr-vonfrueher")

    p = g.register_player("Seppl", character_id=korgo, existing_player_id=None)

    meine = [c for c in g.combatants if c.get("playerId") == p["id"]]
    assert [c["name"] for c in meine] == ["Korgo"]


def test_bekannter_spieler_ohne_figur_bekommt_die_gewaehlte(fresh_game):
    """Der zweite Teil des Fehlers: Wer als Spieler bekannt war, aber keine
    Figur hatte, bekam bei erneutem Beitritt die gewaehlte Figur NICHT -
    der Wiederbeitritt kehrte vorher einfach zurueck."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    korgo = g.roster[-1]["id"]
    # Spieler ohne Figur (so, wie ihn der alte Fehler hinterlassen hat)
    g.players.append({"id": "plr-ohne", "name": "Seppl", "connected": True,
                      "characterId": "char-alt"})

    p = g.register_player("Seppl", character_id=korgo, existing_player_id="plr-ohne")

    assert p["id"] == "plr-ohne"                  # derselbe Spieler ...
    meine = [c for c in g.combatants if c.get("playerId") == "plr-ohne"]
    assert [c["name"] for c in meine] == ["Korgo"]  # ... jetzt MIT Figur
    assert p["characterId"] == korgo


def test_wiederbeitritt_mit_figur_bleibt_unveraendert(fresh_game):
    """Gegenprobe: Hat der Spieler schon eine Figur, bleibt alles wie es war."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    korgo = g.roster[-1]["id"]
    p = g.register_player("Seppl", character_id=korgo, existing_player_id=None)
    figur = next(c for c in g.combatants if c.get("playerId") == p["id"])

    p2 = g.register_player("Seppl", character_id=korgo, existing_player_id=p["id"])

    assert p2["id"] == p["id"]
    assert [c["id"] for c in g.combatants if c.get("playerId") == p["id"]] == [figur["id"]]


def test_alte_figur_ohne_charakter_kommt_wieder(fresh_game):
    """Ein Geraet mit Figur im Kampf (z. B. Gast aus einer alten Sitzung) darf
    ohne Charakter-ID wieder beitreten und bekommt keine zweite Figur."""
    g = fresh_game
    g.combatants.append({"id": "cbt-alt", "name": "Gast", "kind": "player",
                         "characterId": None, "playerId": "plr-alt"})
    g.players.append({"id": "plr-alt", "name": "Gast", "connected": False, "characterId": None})
    p = g.register_player("Gast", character_id=None, existing_player_id="plr-alt")
    assert p is not None and p["connected"]
    assert len(g.combatants) == 1


def test_player_sets_own_talents(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    pid = fresh_game.register_player("Stefan", char, None)["id"]
    tessa = next(c for c in fresh_game.combatants if c["playerId"] == pid)
    undo_vorher = len(fresh_game._history)

    fresh_game.apply({"type": "talents_update", "id": tessa["id"],
                      "talents": ["schnell", "kuehler_kopf", "sehr_kuehler_kopf", "gibtsnicht"],
                      "gluck": True, "grosses_gluck": False})
    assert tessa["talents"] == ["schnell", "sehr_kuehler_kopf"]    # Unsinn raus, stärkeres gilt
    assert fresh_game.roster[-1]["talents"] == ["schnell", "sehr_kuehler_kopf"]
    assert fresh_game.roster[-1]["gluck"] is True
    assert len(fresh_game._history) == undo_vorher                  # kein Undo-Eintrag beim SL

    fresh_game.apply({"type": "new_round"})                         # „Schnell" wirkt beim Ziehen
    assert tessa["card"] is not None


def test_house_rule_extra_out_on_third_wound_wildcard_on_fourth(fresh_game):
    fresh_game.apply({"type": "set_statisten_ko", "value": 3})   # Hausregel
    ork = _add_npc(fresh_game, "Ork", wildcard=False)
    boss = _add_npc(fresh_game, "Boss", wildcard=True)
    for c, raus_bei in ((ork, 3), (boss, 4)):
        fresh_game.apply({"type": "apply_hit", "id": c["id"]})          # erst Angeschlagen
        for wunde in range(1, raus_bei + 1):
            fresh_game.apply({"type": "apply_hit", "id": c["id"]})      # je +1 Wunde
            assert fresh_game._combatant(c["id"])["status"]["out"] is (wunde == raus_bei)


def test_statisten_standard_ist_regelbuch(fresh_game):
    """Kalle 29.12.2026: Statisten sind nach Regel bei der 1. Wunde raus."""
    assert fresh_game.snapshot()["statistenKo"] == 1
    ork = _add_npc(fresh_game, "Ork", wildcard=False)
    fresh_game.apply({"type": "apply_hit", "id": ork["id"], "steigerungen": 1})
    assert fresh_game._combatant(ork["id"])["status"]["out"] is True


def test_alte_drei_wird_einmal_zum_regelbuch(fresh_game):
    """Der alte Standard 3 stand in jeder settings.json; eine danach gewählte
    3 (und eine alte bewusste 2) bleibt."""
    aus = fresh_game._statisten_ko_aus
    assert aus({"statistenKo": 3}, 1) == 1
    assert aus({"statistenKo": 2}, 1) == 2
    assert aus({"statistenKo": 3, "statistenStandard": 1}, 1) == 3
    assert aus({}, 2) == 2
    fresh_game.apply({"type": "set_statisten_ko", "value": 3})
    assert aus(fresh_game.export_data()["settings"], 1) == 3


def test_gm_chooses_when_extras_are_out(fresh_game):
    for ko in (1, 2, 3):
        fresh_game.apply({"type": "set_statisten_ko", "value": ko})
        ork = _add_npc(fresh_game, f"Ork{ko}", wildcard=False)
        fresh_game.apply({"type": "apply_hit", "id": ork["id"]})          # Angeschlagen
        for wunde in range(1, ko + 1):
            fresh_game.apply({"type": "apply_hit", "id": ork["id"]})
            assert fresh_game._combatant(ork["id"])["status"]["out"] is (wunde == ko)
    assert fresh_game.snapshot()["statistenKo"] == 3
    # Wild-Card-Gegner bleiben unabhängig davon bei der 4. Wunde.
    fresh_game.apply({"type": "set_statisten_ko", "value": 1})
    boss = _add_npc(fresh_game, "Boss", wildcard=True)
    fresh_game.apply({"type": "set_status", "id": boss["id"], "wounds": 3})
    assert fresh_game._combatant(boss["id"])["status"]["out"] is False


def test_tv_bild_wird_nicht_aufgeraeumt(fresh_game, tmp_path):
    from server import game as gmod
    bild = gmod.UPLOAD_DIR / "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.png"
    bild.write_bytes(b"png")
    fresh_game.apply({"type": "message", "target": "beamer", "text": "", "imageUrl": f"/uploads/{bild.name}"})
    assert bild.name in fresh_game.benutzte_bilder()      # liegt sichtbar auf dem TV
    fresh_game.bilder_aufraeumen()
    assert bild.exists()


def test_spieler_legt_charakter_selbst_an(fresh_game):
    char = fresh_game.charakter_anlegen("  Tessa  ")
    assert char["name"] == "Tessa" and char["isWildCard"] is True
    assert fresh_game.roster[-1]["id"] == char["id"]
    # Gleicher Name (auch anders geschrieben) -> derselbe Charakter, keine Dublette.
    assert fresh_game.charakter_anlegen("tessa")["id"] == char["id"]
    assert len(fresh_game.roster) == 1
    assert fresh_game.charakter_anlegen("   ") is None

    pid = fresh_game.register_player("Stefan", char["id"], None)["id"]
    assert any(c.get("playerId") == pid and c["name"] == "Tessa" for c in fresh_game.combatants)


def test_start_encounter_deals_and_brings_players_back(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Held", "isWildCard": True})
    fresh_game.apply({"type": "add_from_roster", "id": fresh_game.roster[-1]["id"]})
    held = fresh_game.combatants[-1]
    fresh_game.apply({"type": "add_npc", "name": "Pirat", "isWildCard": False, "zone": 2, "count": 2})
    fresh_game.apply({"type": "save_encounter", "name": "Überfall"})
    enc = fresh_game.encounters[-1]["id"]
    for c in [c for c in fresh_game.combatants if c["name"].startswith("Pirat")]:
        fresh_game.apply({"type": "remove_combatant", "id": c["id"]})
    _add_npc(fresh_game, "Alter Gegner")          # steht noch vom letzten Kampf da
    fresh_game.apply({"type": "bench", "id": held["id"], "on": True})     # Spieler pausiert

    fresh_game.apply({"type": "start_encounter", "id": enc, "ersetzen": True})

    namen = [c["name"] for c in fresh_game.combatants]
    assert "Alter Gegner" not in namen                    # alte Gegner ersetzt
    assert "Held" in namen and len([n for n in namen if n.startswith("Pirat")]) == 2
    assert fresh_game._combatant(held["id"])["benched"] is False
    assert all(c["card"] for c in fresh_game.combatants)  # direkt ausgeteilt
    assert fresh_game.round == 1

    # Ohne "ersetzen" kommen die neuen Figuren zu den alten dazu.
    vorher = len(fresh_game.combatants)
    fresh_game.apply({"type": "start_encounter", "id": enc})
    assert len(fresh_game.combatants) == vorher + 2


def test_wuerfelwerte_mit_zuschlag(fresh_game):
    from server.game import wuerfel_wert
    assert wuerfel_wert("W6+2") == "W6+2"
    assert wuerfel_wert(" w8 - 1 ") == "W8-1"          # Schreibweise vereinheitlicht
    assert wuerfel_wert("d10") == "W10"                 # englische Schreibweise
    assert wuerfel_wert("2W6") == ""                    # mehrere Würfel nur beim Schaden
    assert wuerfel_wert("2W6+1", mehrere=True) == "2W6+1"
    assert wuerfel_wert("W7") == "" and wuerfel_wert("Unsinn") == "" and wuerfel_wert("") == ""


def test_bogen_nimmt_zuschlag_und_waffenart(fresh_game):
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    pid = fresh_game.register_player("Stefan", char, None)["id"]
    tessa = next(c for c in fresh_game.combatants if c["playerId"] == pid)
    fresh_game.apply({"type": "sheet_update", "id": tessa["id"], "bogen": {
        "attribute": {"st": "W6+2", "ge": "w8"},
        "fertigkeiten": [{"name": "Kämpfen", "wert": "W8+1"}],
        "waffen": [
            {"name": "Rapier", "art": "nah", "fertigkeit": "Kämpfen", "schaden": "St+W4", "info": "Parade +1"},
            {"name": "Glutpistole", "art": "fern", "schaden": "2W6", "info": "12/24/48"},
        ],
    }})
    bogen = fresh_game.roster[-1]["bogen"]
    assert bogen["attribute"]["st"] == "W6+2" and bogen["attribute"]["ge"] == "W8"
    assert bogen["fertigkeiten"][0]["wert"] == "W8+1"
    assert [w["art"] for w in bogen["waffen"]] == ["nah", "fern"]
    assert bogen["waffen"][0]["fertigkeit"] == "Kämpfen"


def test_wuerfel_ohne_w_getippt(fresh_game):
    from server.game import wuerfel_wert
    assert wuerfel_wert("6") == "W6"          # nur die Zahl reicht
    assert wuerfel_wert("6+2") == "W6+2"
    assert wuerfel_wert("12") == "W12"
    assert wuerfel_wert("26") == ""           # keine gültige Würfelzahl


def test_auswahl_auf_einmal_in_gruppe(fresh_game):
    orks = [_add_npc(fresh_game, f"Ork {i}") for i in range(1, 5)]
    fresh_game.apply({"type": "group_create", "name": "Spähtrupp"})
    gid = fresh_game.groups[-1]["id"]
    ids = [o["id"] for o in orks[:3]]
    fresh_game.apply({"type": "group_assign_many", "ids": ids, "group": gid})
    assert [fresh_game._combatant(i)["groupId"] for i in ids] == [gid] * 3
    assert fresh_game._combatant(orks[3]["id"]).get("groupId") is None
    fresh_game.apply({"type": "undo"})                       # ein Rückgängig holt alle zurück
    assert all(fresh_game._combatant(i).get("groupId") is None for i in ids)
    fresh_game.apply({"type": "group_assign_many", "ids": ids, "group": "gibtsnicht"})
    assert all(fresh_game._combatant(i).get("groupId") is None for i in ids)


def test_ton_und_sl_ansicht_ueberstehen_neustart(fresh_game):
    from server import game as game_mod
    fresh_game.apply({"type": "toggle_sound"})                      # Ton aus
    assert fresh_game.sound_enabled is False
    undo_vorher = len(fresh_game._history)
    fresh_game.apply({"type": "set_sl_ansicht", "werte": {
        "skin": "dark", "panelAnordnung": '{"links":["zones"],"rechts":["combat"]}',
        "boese": "x", "reveal": 123}})
    assert len(fresh_game._history) == undo_vorher                  # kein Rückgängig-Schritt

    neu = game_mod.Game()                                           # „Laptop neu gestartet"
    assert neu.sound_enabled is False
    assert neu.sl_ansicht == {"skin": "dark", "panelAnordnung": '{"links":["zones"],"rechts":["combat"]}'}
    assert neu.snapshot()["slAnsicht"]["skin"] == "dark"
    assert neu.snapshot(fuer_spieler=True)["slAnsicht"] == {}        # Spieler sehen das nicht


def test_sl_ansicht_verwirft_fortsetzen_nicht(fresh_game):
    from server import game as game_mod
    _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "new_round"})                          # Sitzung gespeichert
    neu = game_mod.Game()
    assert neu.resume_available
    neu.apply({"type": "set_sl_ansicht", "werte": {"skin": "dark"}})
    assert neu.resume_available                                     # Fortsetzen geht noch


# --- Angriff der Spieler: SL entscheidet, Spieler sieht nur das Ergebnis -----

def _angriff_melden(g, angreifer, ziel):
    detail = {"targetId": ziel["id"]}
    g.apply({"type": "request", "combatantId": angreifer["id"], "kind": "attack", "detail": detail,
             "label": "greift an"})
    return g.requests[-1]


def _held(g):
    g.apply({"type": "add_npc", "name": "Held", "isWildCard": True, "ally": True})
    h = g.combatants[-1]
    h["playerId"] = "plr-test"      # wie ein Spieler (bekommt die Meldung)
    return h


def test_angriff_treffer_mit_steigerung_und_zugende(fresh_game):
    g = fresh_game
    held = _held(g)
    ork = _add_npc(g, "Ork", wildcard=True)
    g.apply({"type": "new_round"})
    g.active_id = held["id"]
    req = _angriff_melden(g, held, ork)
    g.apply({"type": "resolve_attack", "id": req["id"], "ergebnis": "treffer", "steigerungen": 1, "zugEnde": True})
    st = g._combatant(ork["id"])["status"]
    assert st["shaken"] is True and st["wounds"] == 1
    assert not g.requests
    msg = g.messages[-1]
    assert msg["target"] == "plr-test" and msg["sender"] == "kampf"
    assert "Ork" in msg["text"] and "1 Wunde" in msg["text"]
    assert g._combatant(held["id"])["done"] is True and g.active_id != held["id"]


def test_angriff_daneben_und_verdeckter_name(fresh_game):
    g = fresh_game
    held = _held(g)
    ork = _add_npc(g, "Geheimer Boss")
    g.apply({"type": "set_anon", "id": ork["id"], "on": True})
    req = _angriff_melden(g, held, ork)
    g.apply({"type": "resolve_attack", "id": req["id"], "ergebnis": "daneben"})
    st = g._combatant(ork["id"])["status"]
    assert st["shaken"] is False and st["wounds"] == 0
    assert "Daneben" in g.messages[-1]["text"]
    assert "Geheimer Boss" not in g.messages[-1]["text"]     # nur Tarnname


def test_angriff_kein_schaden_und_statist_raus(fresh_game):
    g = fresh_game
    held = _held(g)
    a = _add_npc(g, "Ork")
    req = _angriff_melden(g, held, a)
    g.apply({"type": "resolve_attack", "id": req["id"], "ergebnis": "kein_schaden"})
    assert g._combatant(a["id"])["status"]["shaken"] is False
    req = _angriff_melden(g, held, a)
    g.apply({"type": "resolve_attack", "id": req["id"], "ergebnis": "treffer", "steigerungen": 3})
    assert g._combatant(a["id"])["status"]["out"] is True
    assert "ausgeschaltet" in g.messages[-1]["text"]


def test_gruppenkarte_kopie_entfernen_verdoppelt_keine_karte(fresh_game):
    """Mitglieder einer Gruppenkarte tragen nur eine Kopie. Fällt so ein Ork
    (und wird beim Austeilen weggeräumt) oder wird er entfernt, darf die Karte
    nicht ein zweites Mal auf den Ablagestapel - sonst ist sie doppelt im Deck."""
    g = fresh_game
    g.apply({"type": "set_kampfhilfe", "name": "gruppenKarte", "on": True})
    for _ in range(4):
        _add_npc(g, "Ork")
    g.apply({"type": "new_round"})

    def karten_gesamt():
        im_spiel = [c["card"]["id"] for c in g.combatants if c.get("card") and not c.get("karteGeteilt")]
        alle = [k["id"] for k in g.deck] + [k["id"] for k in g.discard] + im_spiel
        return len(alle), len(set(alle))

    assert karten_gesamt() == (54, 54)
    kopien = [c for c in g.combatants if c.get("karteGeteilt")]
    g.apply({"type": "set_status", "id": kopien[0]["id"], "out": True})
    g.apply({"type": "new_round"})                    # räumt den Ausgeschalteten weg
    assert karten_gesamt() == (54, 54)
    kopie = [c for c in g.combatants if c.get("karteGeteilt")][0]
    g.apply({"type": "remove_combatant", "id": kopie["id"]})
    g.apply({"type": "new_round"})
    assert karten_gesamt() == (54, 54)


def test_spieler_stand_verraet_keine_sl_vorbereitung(fresh_game):
    """Begegnungen und Verbündeten-Bibliothek sind SL-Vorbereitung - im Stand
    für die Handys stehen sie nicht (sonst: geplante Kämpfe und echte Namen
    verdeckter Gegner lesbar)."""
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Geheimboss", "isWildCard": True, "anon": True})
    g.apply({"type": "ally_upsert", "name": "Doppelagent"})
    g.apply({"type": "save_encounter", "name": "Hinterhalt"})
    import json
    spieler = json.dumps(g.snapshot(fuer_spieler=True), ensure_ascii=False)
    assert "Geheimboss" not in spieler and "Doppelagent" not in spieler and "Hinterhalt" not in spieler
    sl = g.snapshot()
    assert sl["encounters"] and sl["allies"]


def test_begegnung_merkt_verdeckt_und_ersetzen_raeumt_gruppen(fresh_game):
    g = fresh_game
    g.apply({"type": "add_npc", "name": "Geheimboss", "isWildCard": True, "anon": True})
    g.apply({"type": "add_npc", "name": "Ork"})
    g.apply({"type": "save_encounter", "name": "Hinterhalt"})
    enc = g.encounters[-1]["id"]
    g.apply({"type": "roster_upsert", "name": "Kumpel", "isWildCard": True})
    held = g.add_combatant_from_character(g.roster[-1], "plr-1", "Kumpel")
    g.apply({"type": "group_create", "name": "Wir", "ids": [held["id"]]})
    g.apply({"type": "start_encounter", "id": enc, "ersetzen": True})
    boss = next(c for c in g.combatants if c["name"].startswith("Geheimboss"))
    assert boss["anon"] is True                                   # bleibt verdeckt
    assert g._combatant(held["id"])["groupId"] is None            # kein Verweis ins Leere
    assert not g.groups


def test_deck_heilt_sich_nach_zu_vielen_figuren(fresh_game):
    """Mehr Figuren als Karten: ein zweites Deck wird angebrochen. Sind die
    Figuren wieder weg, spielt die nächste Runde mit genau 54 Karten weiter."""
    g = fresh_game
    for _ in range(3):
        g.apply({"type": "add_npc", "name": "Ork", "count": 20})
    g.apply({"type": "new_round"})                      # 60 Figuren -> zweites Deck
    for c in [c for c in g.combatants][:50]:
        g.apply({"type": "remove_combatant", "id": c["id"]})
    g.apply({"type": "new_round"})
    im_spiel = [c["card"]["id"] for c in g.combatants if c.get("card") and not c.get("karteGeteilt")]
    alle = [k["id"] for k in g.deck] + [k["id"] for k in g.discard] + im_spiel
    assert len(alle) == 54 and len(set(alle)) == 54


def test_undo_ueber_wiederbeitritt_sperrt_spieler_nicht_aus(fresh_game):
    """Handy verliert seine Spieler-ID, tritt mit neuer ID wieder bei, dann macht
    der SL Undo bis vor den Wiederbeitritt. Früher kam die ALTE ID samt
    „verbunden" zurück - der Spieler sah seinen Charakter als „wird gespielt"
    und kam nicht mehr hinein."""
    fresh_game.apply({"type": "roster_upsert", "name": "Kumpel", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    alt = fresh_game.register_player("Kumpel", char, None)["id"]
    _add_npc(fresh_game, "Ork")
    fresh_game.apply({"type": "new_round"})              # Stand mit alter ID
    fresh_game.set_player_connected(alt, False)          # Handy weg ...
    neu = fresh_game.register_player("Kumpel", char, None)["id"]   # ... neue ID
    assert neu != alt
    fresh_game.apply({"type": "undo"})                    # vor die Runde zurück

    assert fresh_game.charakter_aktiv_belegt(char, neu) is None   # darf übernehmen
    assert next(p for p in fresh_game.players if p["id"] == neu)["connected"]
    fresh_game.register_player("Kumpel", char, neu)
    kumpel = [c for c in fresh_game.combatants if c.get("characterId") == char]
    assert len(kumpel) == 1 and kumpel[0]["playerId"] == neu


def test_fortsetzen_behaelt_schon_verbundene_handys(fresh_game):
    """Handy meldet sich nach dem Neustart VOR dem „Fortsetzen" wieder an - es
    muss danach weiter als verbunden gelten (sonst könnte ein anderes Gerät
    den Charakter übernehmen)."""
    from server import game as game_mod
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    char = fresh_game.roster[-1]["id"]
    pid = fresh_game.register_player("Stefan", char, None)["id"]
    fresh_game.apply({"type": "new_round"})
    neu = game_mod.Game()
    neu.register_player("Stefan", char, pid)
    assert neu.resume_session()
    assert next(p for p in neu.players if p["id"] == pid)["connected"]
    assert neu.charakter_aktiv_belegt(char, "plr-fremd") == "Tessa"


def test_rueckseitenbild_bleibt_und_gilt_als_benutzt(fresh_game):
    """Eigenes Rückseitenbild: wird gespeichert, geht an alle Geräte und wird
    beim Aufräumen nicht als verwaist gelöscht. Nur /uploads/ zulässig."""
    from server import game as gmod
    import json
    fresh_game.apply({"type": "set_rueckseite", "url": "/uploads/abc.jpg"})
    assert fresh_game.snapshot()["rueckseiteBild"] == "/uploads/abc.jpg"
    assert fresh_game.snapshot(fuer_spieler=True)["rueckseiteBild"] == "/uploads/abc.jpg"
    assert json.loads(gmod.SETTINGS_FILE.read_text(encoding="utf-8"))["rueckseiteBild"] == "/uploads/abc.jpg"
    assert "abc.jpg" in fresh_game.benutzte_bilder()
    fresh_game.apply({"type": "set_rueckseite", "url": "https://fremd.example/x.jpg"})
    assert fresh_game.rueckseite_bild is None
    # „gruen" = schlichte Rückseite; None = mitgelieferte Standard-Illustration.
    fresh_game.apply({"type": "set_rueckseite", "url": "gruen"})
    assert fresh_game.snapshot()["rueckseiteBild"] == "gruen"
    fresh_game.apply({"type": "set_rueckseite", "url": None})
    assert fresh_game.snapshot()["rueckseiteBild"] is None


def test_kampf_vorbereiten_mit_charakteren_und_starten(fresh_game):
    """Vorbereiteter Kampf: Gegner aus der Bibliothek + Charaktere mit Startzone,
    ohne den laufenden Kampf anzufassen. Beim Start rückt ein anwesender
    Charakter an seine Zone, ein fehlender wird eingesetzt und später vom
    Spieler übernommen."""
    fresh_game.apply({"type": "roster_upsert", "name": "Tessa", "isWildCard": True})
    fresh_game.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    tessa, korgo = fresh_game.roster[-2], fresh_game.roster[-1]
    fresh_game.apply({"type": "add_from_roster", "id": tessa["id"], "zone": 1})   # Tessa ist schon da

    fresh_game.apply({"type": "encounter_upsert", "name": "Skree-Überfall", "note": "Boss verdeckt",
                      "members": [{"name": "Skree", "zone": 3, "vorlage": "b1"}] * 3
                               + [{"name": "Boss", "zone": 2, "anon": True, "isWildCard": True},
                                  {"name": "Gardist", "zone": 0, "ally": True, "anon": True}],
                      "charaktere": [{"characterId": tessa["id"], "zone": 0},
                                     {"characterId": korgo["id"], "zone": 2},
                                     {"characterId": "gibt-es-nicht", "zone": 1}]})
    enc = fresh_game.encounters[-1]
    assert [c["name"] for c in fresh_game.combatants] == ["Tessa"]           # laufender Kampf unberührt
    assert len(enc["members"]) == 5 and len(enc["charaktere"]) == 2         # Unbekannter Charakter verworfen
    assert enc["members"][4]["anon"] is False                                # Verbündete nie verdeckt

    fresh_game.apply({"type": "start_encounter", "id": enc["id"]})
    namen = {c["name"]: c for c in fresh_game.combatants}
    assert namen["Tessa"]["zone"] == 0                                       # rückt an die Startzone
    assert namen["Korgo"]["zone"] == 2 and not namen["Korgo"].get("playerId")
    assert sum(1 for c in fresh_game.combatants if c["name"].startswith("Skree")) == 3
    assert all(c.get("card") for c in fresh_game.combatants)                 # ausgeteilt

    # Spieler tritt später bei -> übernimmt die eingesetzte Figur statt einer zweiten
    fresh_game.register_player("Stefan", korgo["id"], None)
    assert sum(1 for c in fresh_game.combatants if c.get("characterId") == korgo["id"]) == 1

    # Bearbeiten (gleiche id) ersetzt, Kopieren legt neu an
    fresh_game.apply({"type": "encounter_upsert", "id": enc["id"], "name": "Skree-Überfall",
                      "members": [{"name": "Skree", "zone": 4}], "charaktere": []})
    assert len(fresh_game.encounters) == 1 and len(fresh_game.encounters[0]["members"]) == 1
    fresh_game.apply({"type": "encounter_copy", "id": enc["id"]})
    assert [e["name"] for e in fresh_game.encounters] == ["Skree-Überfall", "Skree-Überfall (Kopie)"]


def test_spieler_waehlt_eigene_kartenrueckseite(fresh_game):
    """Rückseite pro Figur: Standard (None), Profil oder eigenes Bild. Wird am
    Charakter gemerkt, überlebt Bearbeiten im Roster und Wiederbeitreten, ist
    kein Rückgängig-Schritt, und das eigene Bild wird nicht aufgeräumt."""
    fresh_game.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    char = fresh_game.roster[-1]
    c = fresh_game.add_combatant_from_character(char, "plr-1")
    assert c["rueckseite"] is None                         # automatisch (Profilbild oder Inseln)
    fresh_game.apply({"type": "set_figur_rueckseite", "id": c["id"], "wert": "standard"})
    assert c["rueckseite"] == "standard"                   # bewusst die Inseln, auch mit Profilbild
    schritte = len(fresh_game._history)

    fresh_game.apply({"type": "set_figur_rueckseite", "id": c["id"], "wert": "profil"})
    assert c["rueckseite"] == "profil" and char["rueckseite"] == "profil"
    assert len(fresh_game._history) == schritte           # reine Optik, kein ↶-Ziel

    fresh_game.apply({"type": "set_figur_rueckseite", "id": c["id"], "wert": "/uploads/eigen.png"})
    assert char["rueckseite"] == "/uploads/eigen.png"
    assert "eigen.png" in fresh_game.benutzte_bilder()
    fresh_game.apply({"type": "set_figur_rueckseite", "id": c["id"], "wert": "https://fremd.example/x.png"})
    assert c["rueckseite"] is None                         # fremde Adressen -> automatisch

    fresh_game.apply({"type": "set_figur_rueckseite", "id": c["id"], "wert": "/uploads/eigen.png"})
    fresh_game.apply({"type": "roster_upsert", "id": char["id"], "name": "Korgo der Große", "isWildCard": True})
    assert fresh_game.roster[-1]["rueckseite"] == "/uploads/eigen.png"
    fresh_game.apply({"type": "remove_combatant", "id": c["id"]})
    wieder = fresh_game.add_combatant_from_character(fresh_game.roster[-1], "plr-1")
    assert wieder["rueckseite"] == "/uploads/eigen.png"


def _spieler_mit_figur(g, name="Tessa"):
    g.apply({"type": "roster_upsert", "name": name})
    p = g.register_player(name=name, character_id=g.roster[-1]["id"], existing_player_id=None)
    c = next(c for c in g.combatants if c.get("playerId") == p["id"])
    return p, c


def test_verbundener_spieler_deckt_selbst_auf(fresh_game):
    p, c = _spieler_mit_figur(fresh_game)
    fresh_game.apply({"type": "new_round"})
    fresh_game.apply({"type": "set_active", "id": c["id"]})
    assert fresh_game._combatant(c["id"])["revealed"] is False


def test_getrennter_spieler_karte_wird_aufgedeckt_wenn_dran(fresh_game):
    # Handy weg (Akku, WLAN): sonst blieb die Karte den ganzen Zug verdeckt.
    p, c = _spieler_mit_figur(fresh_game)
    fresh_game.apply({"type": "new_round"})
    fresh_game.set_player_connected(p["id"], False)
    fresh_game.apply({"type": "set_active", "id": c["id"]})
    assert fresh_game._combatant(c["id"])["revealed"] is True


def test_spieler_trennt_sich_waehrend_er_dran_ist(fresh_game):
    p, c = _spieler_mit_figur(fresh_game)
    fresh_game.apply({"type": "new_round"})
    fresh_game.apply({"type": "set_active", "id": c["id"]})
    assert fresh_game._combatant(c["id"])["revealed"] is False
    fresh_game.set_player_connected(p["id"], False)
    assert fresh_game._combatant(c["id"])["revealed"] is True


def test_gefluestertes_nur_beim_empfaenger(fresh_game):
    """SL schreibt EINEM Spieler: die anderen Handys bekommen die Nachricht gar
    nicht erst geschickt (nicht nur ausgeblendet)."""
    g = fresh_game
    g.apply({"type": "message", "target": "all", "text": "Alle herhören"})
    g.apply({"type": "message", "target": "plr-a", "text": "Psst, nur du"})
    texte = lambda snap: [m["text"] for m in snap["messages"]]
    assert texte(g.snapshot(fuer_spieler=True, player_id="plr-a")) == ["Alle herhören", "Psst, nur du"]
    assert texte(g.snapshot(fuer_spieler=True, player_id="plr-b")) == ["Alle herhören"]
    assert texte(g.snapshot(fuer_spieler=True)) == ["Alle herhören"]       # TV / noch nicht beigetreten
    assert texte(g.snapshot()) == ["Alle herhören", "Psst, nur du"]       # SL sieht alles


def test_fluestern_an_mehrere(fresh_game):
    """Liste als Ziel: genau die genannten Handys bekommen es, Bennies auch nur sie."""
    g = fresh_game
    pids, figuren = [], []
    for n in ("Aya", "Bo", "Cid"):
        g.apply({"type": "roster_upsert", "name": n, "isWildCard": True})
        pids.append(g.register_player(n, g.roster[-1]["id"], None)["id"])
        figuren.append(next(c for c in g.combatants if c["name"] == n))
    a, b, c = pids
    vorher = [f["bennies"] for f in figuren]
    g.apply({"type": "message", "target": [a, b, a], "text": "Ihr zwei", "bennies": 1})
    assert g.messages[-1]["target"] == [a, b]          # doppelt raus
    sieht = lambda pid: any(m["text"].startswith("Ihr zwei") for m in g.snapshot(fuer_spieler=True, player_id=pid)["messages"])
    assert sieht(a) and sieht(b) and not sieht(c)
    assert [f["bennies"] - v for f, v in zip(figuren, vorher)] == [1, 1, 0]
    # Liste mit einem Eintrag = normale Einzel-Nachricht; leere Liste = nichts.
    g.apply({"type": "message", "target": [c], "text": "Nur C"})
    assert g.messages[-1]["target"] == c
    n = len(g.messages)
    g.apply({"type": "message", "target": [], "text": "Niemand"})
    assert len(g.messages) == n


def test_treffer_und_ko_sehen_auch_die_anderen(fresh_game):
    """Trifft ein Spieler oder schaltet er wen aus, bekommen die übrigen Spieler
    eine kurze Meldung - daneben bleibt beim Angreifer."""
    g = fresh_game
    held = _held(g)
    g.players = [{"id": "plr-test", "name": "Ich"}, {"id": "plr-b", "name": "B"}]
    ork = _add_npc(g, "Ork")
    sieht_b = lambda: [m["text"] for m in g.snapshot(fuer_spieler=True, player_id="plr-b")["messages"]]
    g.apply({"type": "resolve_attack", "id": _angriff_melden(g, held, ork)["id"], "ergebnis": "daneben"})
    assert sieht_b() == []
    g.apply({"type": "resolve_attack", "id": _angriff_melden(g, held, ork)["id"], "ergebnis": "treffer", "steigerungen": 3})
    assert sieht_b() == ["☠ Held schaltet Ork aus"]
    # Der Angreifer bekommt nur seine eigene Meldung, nicht doppelt.
    eigene = [m["text"] for m in g.snapshot(fuer_spieler=True, player_id="plr-test")["messages"]]
    assert len(eigene) == 2 and "ausgeschaltet" in eigene[-1]


def test_getroffener_spieler_bekommt_meldung(fresh_game):
    """Trägt der SL einen Treffer gegen einen Spieler ein, erfährt der es am
    Handy - mit Angreifer, Wunden und Abzug (Kalle, 30.10.2026)."""
    g = fresh_game
    p, c = _spieler_mit_figur(g)
    ork = _add_npc(g, "Ork")
    g.apply({"type": "set_active", "id": ork["id"]})
    meldungen = lambda: [m for m in g.snapshot(fuer_spieler=True, player_id=p["id"])["messages"]
                         if m["sender"] == "kampf"]
    g.apply({"type": "apply_hit", "id": c["id"]})
    m = meldungen()[-1]
    assert m["art"] == "getroffen" and m["text"].startswith("😵 Ork trifft dich – du bist angeschlagen")
    g.apply({"type": "apply_hit", "id": c["id"], "steigerungen": 2})
    assert meldungen()[-1]["text"] == "🩸 Ork trifft dich – 2 Wunden\nJetzt 2 Wunden · −2 auf Proben"
    g.apply({"type": "apply_hit", "id": c["id"], "steigerungen": 3})
    assert meldungen()[-1]["text"].startswith("☠ Ork trifft dich – du bist außer Gefecht")
    # Heilen meldet sich auch, Schritt für Schritt.
    g.apply({"type": "apply_heal", "id": c["id"]})
    assert meldungen()[-1]["text"] == "🩹 Du bist wieder bei Bewusstsein"
    assert meldungen()[-1]["art"] == "geweckt"     # Handy: WIEDER AUF DEN BEINEN
    g.apply({"type": "apply_heal", "id": c["id"]})
    assert meldungen()[-1]["art"] == "geheilt" and "Noch 2 Wunden" in meldungen()[-1]["text"]
    # Treffer auf Gegner: keine Meldung an Spieler.
    n = len(meldungen())
    g.apply({"type": "apply_hit", "id": ork["id"]})
    assert len(meldungen()) == n


def test_treffer_meldung_verraet_verdeckten_gegner_nicht(fresh_game):
    g = fresh_game
    p, c = _spieler_mit_figur(g)
    ork = _add_npc(g, "Ork")
    ork["anon"] = True
    g.apply({"type": "set_active", "id": ork["id"]})
    g.apply({"type": "apply_hit", "id": c["id"]})
    text = g.snapshot(fuer_spieler=True, player_id=p["id"])["messages"][-1]["text"]
    assert "Ork" not in text and "trifft dich" in text


def test_spieler_gegen_spieler_keine_doppelte_meldung(fresh_game):
    g = fresh_game
    held = _held(g)
    p, tessa = _spieler_mit_figur(g)
    g.players.append({"id": "plr-test", "name": "Ich"})
    g.apply({"type": "resolve_attack", "id": _angriff_melden(g, held, tessa)["id"],
             "ergebnis": "treffer", "steigerungen": 1})
    an_tessa = [m["text"] for m in g.snapshot(fuer_spieler=True, player_id=p["id"])["messages"]]
    assert an_tessa == ["🩸 Held trifft dich – 1 Wunde\nJetzt 1 Wunde · −1 auf Proben · angeschlagen"]


def test_alle_spieler_heilen(fresh_game):
    """Kampfende: ein Klick macht alle Spieler ganz heil, Gegner bleiben."""
    g = fresh_game
    p, tessa = _spieler_mit_figur(g)
    _, korgo = _spieler_mit_figur(g, "Korgo")
    ork = _add_npc(g, "Ork")
    g.apply({"type": "apply_hit", "id": tessa["id"], "steigerungen": 4})
    g.apply({"type": "apply_hit", "id": korgo["id"]})
    g.apply({"type": "apply_hit", "id": ork["id"]})
    korgo["benched"] = True          # pausiert zählt mit
    g.apply({"type": "heal_players"})
    for c in (tessa, korgo):
        st = g._combatant(c["id"])["status"]
        assert not st["out"] and st["wounds"] == 0 and not st["shaken"]
    assert g._combatant(ork["id"])["status"]["shaken"]
    m = g.snapshot(fuer_spieler=True, player_id=p["id"])["messages"][-1]
    assert m["art"] == "geweckt" and "heilt euch" in m["text"]   # Tessa war K.O.
    g.apply({"type": "undo"})
    assert g._combatant(tessa["id"])["status"]["out"]


def test_zieh_talente_bleiben_bei_der_karte(fresh_game):
    """Die Schilder der Aufdeck-Animation richten sich nach den Talenten beim
    Ziehen, nicht nach den aktuellen: wer nach dem Austeilen Zögerlich
    abwählte, sah sonst „Schnell – 5 oder weniger" auf einem verworfenen Ass
    (Nachtlauf 2, 20.12.2026)."""
    g = fresh_game
    g.apply({"type": "roster_upsert", "name": "Korgo", "isWildCard": True})
    pid = g.register_player("Korgo", g.roster[-1]["id"], None)["id"]
    korgo = next(c for c in g.combatants if c["playerId"] == pid)
    g.apply({"type": "talents_update", "id": korgo["id"], "talents": ["zoegerlich", "schnell"],
             "gluck": False, "grosses_gluck": False})
    g.apply({"type": "new_round"})
    assert len(korgo["draw"]) >= 2
    assert korgo["drawTalente"] == ["zoegerlich", "schnell"]
    g.apply({"type": "talents_update", "id": korgo["id"], "talents": [],
             "gluck": False, "grosses_gluck": False})
    assert korgo["drawTalente"] == ["zoegerlich", "schnell"]     # gilt für die gezogene Karte
    g.apply({"type": "redraw", "id": korgo["id"]})               # neu gezogen: ohne Talente
    assert korgo["draw"] is None and korgo["drawTalente"] is None
