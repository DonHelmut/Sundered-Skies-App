"""Rundgang Nachtlauf 1 (21.12.2026): die neue Zonen-Karte (2.0.78) am SL-Laptop
unter Zufall - bis 14 Figuren (lange/seltsame Namen, pausierte, Besiegte,
Gruppen), Zonen per set_zone/set_zone_many/move_zone gewürfelt, drei
Fensterbreiten. Jede nicht pausierte Figur muss genau einmal als Marke auf
der Karte stehen, die Karte darf nicht überlaufen, keine JS-Fehler."""
import random

from hilfe import KONTRAST_JS

NAMEN = ["Pirat", "Möwe", "Ä" * 40, "<b>x</b>", "Kapitän Lange-Namens-Träger von Jendrichingen",
         "😀", "a b c d e f g h i j k l m n o p", "Ñandú", "0", "Pirat"]


def _pruefe(sl, zu_erwarten):
    sl.warte_bis("() => !!document.querySelector('.zkt')")
    try:
        sl.warte_bis("n => document.querySelectorAll('.zkt .zone-token').length === n", zu_erwarten, frist=10000)
    except Exception:  # noqa: BLE001
        pass
    n = sl.js("() => document.querySelectorAll('.zkt .zone-token').length")
    assert n == zu_erwarten, (n, zu_erwarten, sl.js("() => [App.state.combatants.length, App.revealLockUntil - Date.now(), App.pendingRender, App.bogenWartet]"),
                              sl.js("() => [...document.querySelectorAll('.zkt-zelle')].map(z => z.dataset.zone + z.className.includes('npc') + ':' + z.querySelectorAll('.zone-token').length).join()"),
                              sl.js("() => [...document.querySelectorAll('.zkt .zone-token')].map(t => t.title)"))
    ueber = sl.js("() => { const k = document.querySelector('.zkt'); return k.scrollWidth - k.clientWidth; }")
    assert ueber <= 1, (ueber, sl.js("() => [innerWidth, document.querySelector('.zkt').clientWidth, [...document.querySelectorAll('.zkt-zelle')].map(z => z.dataset.zone + (z.className.includes('npc') ? 'n' : 'h') + ':' + z.querySelectorAll('.zone-token').length + ':' + Math.round(z.getBoundingClientRect().width)).join()]"))
    assert sl.js("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
    # Zelle, in der die Figur steht, passt zu ihrer Zone.
    falsch = sl.js("""() => App.state.combatants.filter(c => !c.benched).filter(c => {
      const t = [...document.querySelectorAll('.zkt .zone-token')].filter(t => t.dataset.id === c.id || t.dataset.cid === c.id);
      return t.length > 1; }).length""")
    assert falsch == 0


def test_zonen_karte_zufall(tisch):
    sl = tisch.sl(1400, 1000)
    g = tisch.gm
    rnd = random.Random(2112)
    for i in range(14):
        g({"type": "add_npc", "name": rnd.choice(NAMEN), "count": 1})
    sl.warte_bis("() => App.state.combatants.length >= 14")
    g({"type": "new_round", "runde": sl.state()["round"]})
    for breite in (1100, 1400, 1920):
        sl.page.set_viewport_size({"width": breite, "height": 1000})
        for schritt in range(40):
            ids = [c["id"] for c in sl.state()["combatants"]]
            a = rnd.choice(("set_zone", "many", "move", "bench", "gruppe", "weg"))
            if a == "set_zone":
                g({"type": "set_zone", "id": rnd.choice(ids), "zone": rnd.randint(-2, 7)})
            elif a == "many":
                g({"type": "set_zone_many", "ids": rnd.sample(ids, min(len(ids), rnd.randint(1, 8))),
                   "zone": rnd.randint(0, 4)})
            elif a == "move":
                g({"type": "move_zone", "id": rnd.choice(ids), "dir": rnd.choice((-1, 1)), "run": rnd.random() < .3})
            elif a == "bench":
                g({"type": "bench", "id": rnd.choice(ids)})
            elif a == "gruppe":
                g({"type": "group_create", "name": rnd.choice(NAMEN)})
            elif a == "weg" and len(ids) > 6:
                g({"type": "remove_combatant", "id": rnd.choice(ids)})
            if schritt % 8 == 7:
                sl.page.wait_for_timeout(700)
                erwartet = sum(1 for c in sl.state()["combatants"] if not c.get("benched"))
                _pruefe(sl, erwartet)
        assert not sl.js(KONTRAST_JS, ".zkt")
    assert not tisch.alle_fehler(), tisch.alle_fehler()
