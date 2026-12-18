"""Neustart mitten im Abend, zufällig (Nachtlauf 3, 18.12.2026): nach einer
Folge gültiger SL-Aktionen (test_zufallsablaeufe) speichert die App, eine
NEUE Game-Instanz holt die Sitzung mit „Fortsetzen" zurück. Danach muss der
Stand derselbe sein (bis auf das, was ein Neustart bewusst zurücksetzt: Uhr,
Verbindungen, Rückgängig, laufender Zug → wartet auf Freigabe), und es muss
mit weiteren Aktionen sauber weitergehen. Fand nichts - sichert ab, dass neue
Felder an der Figur oder im Spiel nicht beim Speichern verloren gehen."""
import json
import random

import pytest

from tests.test_zufallsablaeufe import inv, neu, schritt

# Was ein Neustart absichtlich nicht mitnimmt oder neu berechnet.
FLUECHTIG = {"timerEndsAt", "connected", "resumeAvailable", "effektMeldungen",
             "jokerFlash", "jokerLohn", "canUndo", "serverNow", "phase"}


def _ohne(o):
    if isinstance(o, dict):
        return {k: _ohne(v) for k, v in o.items() if k not in FLUECHTIG}
    if isinstance(o, list):
        return [_ohne(x) for x in o]
    return o


@pytest.mark.parametrize("seed", range(30))
def test_neustart_mitten_im_ablauf(fresh_game, seed):
    from server import game as gmod
    rnd = random.Random(seed)
    random.seed(seed)
    g = neu(fresh_game)
    for r in list(g.roster):
        g.apply({"type": "add_from_roster", "id": r["id"]})
    for _ in range(rnd.randint(5, 200)):
        schritt(g, rnd)
    g.save_session()
    vor = _ohne(g.snapshot())

    g2 = gmod.Game()
    assert g2.resume_available and g2.resume_session()
    nach = _ohne(g2.snapshot())
    for k in set(vor) | set(nach):
        if k == "combatants":
            assert len(vor[k]) == len(nach[k])
            for a, b in zip(vor[k], nach[k]):
                for f in set(a) | set(b):
                    # Fehlende Felder füllt das Fortsetzen mit dem Standard auf.
                    assert a.get(f) == b.get(f) or not (a.get(f) or b.get(f)), \
                        f"seed {seed}: {a['name']}.{f} {a.get(f)!r} → {b.get(f)!r}"
        else:
            assert vor.get(k) == nach.get(k), \
                f"seed {seed}: {k} {json.dumps(vor.get(k))[:200]} → {json.dumps(nach.get(k))[:200]}"
    for i in range(80):
        schritt(g2, rnd)
        inv(g2, i)
