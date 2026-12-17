"""Zufalls-Abläufe mit Handys (Nachtlauf 3, 17.12.2026): Beitreten,
Verlassen, Verbindung weg/da, Kick, Charakter löschen/umbenennen, neuer
Charakter am Handy - gemischt mit gültigen SL-Aktionen mitten im Kampf.
Nach jedem Schritt gelten die Grundregeln aus test_zufallsablaeufe plus:
jede Figur hat höchstens ein Gerät, jeder Charakter steht höchstens einmal
am Tisch, Spieler-IDs sind eindeutig."""
import random

import pytest

from test_zufallsablaeufe import inv, neu, schritt


def beitreten(g, rnd, pid, char_id):
    """Wie server/app.py beim „join“: belegt? -> abgelehnt, sonst anmelden."""
    if g.charakter_aktiv_belegt(char_id, ausser_player_id=pid):
        return None
    return g.register_player(name=rnd.choice(["Stefan", "Jo", ""]) or "Spieler",
                             character_id=char_id, existing_player_id=pid)


def verlassen(g, pid):
    own = next((c for c in g.combatants if c.get("playerId") == pid), None)
    if own:
        g.apply({"type": "remove_combatant", "id": own["id"]})
    else:
        g.set_player_connected(pid, False)


def handy_schritt(g, rnd, geraete):
    """Ein Handy tut etwas. ``geraete`` = gemerkte Spieler-IDs der Handys."""
    T = rnd.choice
    was = T(["join", "join", "join_neu", "leave", "weg", "da", "kick", "loeschen",
             "umbenennen", "fremd_id"])
    if was == "join" and g.roster:
        p = beitreten(g, rnd, T(geraete + [None]), T(g.roster)["id"])
        if p and p["id"] not in geraete:
            geraete.append(p["id"])
    elif was == "join_neu":
        ch = g.charakter_anlegen(T(["Tessa", "tessa ", "Gast", "Neu" + str(rnd.randint(1, 3))]))
        p = beitreten(g, rnd, T(geraete + [None]), ch["id"])
        if p and p["id"] not in geraete:
            geraete.append(p["id"])
    elif was == "leave" and geraete:
        verlassen(g, T(geraete))
    elif was == "weg" and geraete:
        g.set_player_connected(T(geraete), False)
    elif was == "da" and geraete:
        pid = T(geraete)
        if g.hat_eigene_figur(pid):
            g.register_player(name="Wieder", character_id=None, existing_player_id=pid)
    elif was == "kick":
        sp = [c for c in g.combatants if c.get("playerId")]
        if sp:
            g.apply({"type": "remove_combatant", "id": T(sp)["id"]})
    elif was == "loeschen" and len(g.roster) > 1:   # schritt() braucht einen
        g.apply({"type": "roster_delete", "id": T(g.roster)["id"]})
    elif was == "umbenennen" and g.roster:
        r = T(g.roster)
        g.apply({"type": "roster_upsert", "id": r["id"], "name": T(["Tessa", "Korgo", "Zed"]),
                 "isWildCard": True})
    elif was == "fremd_id" and g.roster:
        # Gerät mit unbekannter, alter ID (anderer Abend)
        beitreten(g, rnd, "plr-alt" + str(rnd.randint(1, 3)), T(g.roster)["id"])
    return was


def inv_handys(g):
    ids = [p["id"] for p in g.players]
    assert len(ids) == len(set(ids)), "Spieler doppelt"
    chars = [c["characterId"] for c in g.combatants if c.get("characterId")]
    assert len(chars) == len(set(chars)), f"Charakter doppelt am Tisch {chars}"
    geraete = [c["playerId"] for c in g.combatants if c.get("playerId")]
    assert len(geraete) == len(set(geraete)), "ein Gerät, zwei Figuren"


@pytest.mark.parametrize("seed", range(20))
def test_beitritt_zufall(fresh_game, seed):
    rnd = random.Random(seed)
    random.seed(seed)
    g = neu(fresh_game)
    geraete = [p["id"] for p in g.players]
    verlauf = []
    for i in range(300):
        if rnd.random() < 0.4:
            a = handy_schritt(g, rnd, geraete)
        else:
            a = schritt(g, rnd)["type"]
        verlauf.append(a)
        try:
            inv(g, i)
            inv_handys(g)
        except AssertionError as e:
            raise AssertionError(f"Schritt {i} nach {verlauf[-8:]}: {e}") from None
