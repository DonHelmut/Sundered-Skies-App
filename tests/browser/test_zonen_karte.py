"""Zonen-Karte am SL-Laptop (Kalle 20.12.2026, 2.0.78): Entfernung nach rechts,
Gegner oben, Helden unten; ab 4 Figuren in einer Zelle runde Marken mit Zahl.
Mit BILDER=<ordner> legt der Test Screenshots ab (für Kalle)."""
import os
from pathlib import Path

from hilfe import KONTRAST_JS, voller_tisch

BILDER = os.environ.get("BILDER")


def _bild(h, name):
    if BILDER:
        Path(BILDER).mkdir(parents=True, exist_ok=True)
        h.screenshot(path=str(Path(BILDER) / name))


def test_karte_klein_und_gross(tisch):
    sl, _ = voller_tisch(tisch)
    g = tisch.gm
    sl.page.set_viewport_size({"width": 1400, "height": 1000})
    # Grundaufbau: 10 Zellen als Ablageziele, keine alten Bahnen.
    sl.warte_bis("() => !!document.querySelector('.zkt')")
    assert sl.js("() => document.querySelectorAll('.zkt-zelle[data-zone]').length") == 10
    assert sl.js("() => document.querySelectorAll('.zones-target .zone-band').length") == 0

    # Großer Kampf: 10 Gegner in einer Zone, alle Helden in einer anderen.
    pirat = next(b for b in sl.state()["bestiary"] if b["name"] == "Pirat")
    g({"type": "add_npc_from_bestiary", "id": pirat["id"], "count": 10})
    sl.warte_bis("() => App.state.combatants.filter(c => c.kind === 'npc').length >= 10")
    for c in sl.state()["combatants"]:
        g({"type": "set_zone", "id": c["id"], "zone": 2 if c["kind"] == "npc" else 1})
    sl.warte_bis("() => App.state.combatants.every(c => c.zone === (c.kind === 'npc' ? 2 : 1))")
    sl.warte_bis("() => !!document.querySelector('.zkt-zelle.npc.kompakt[data-zone=\"2\"]')", frist=8000)
    zahl = sl.js("""() => { const z = document.querySelector('.zkt-zelle.npc.kompakt[data-zone="2"]');
      return z && { n: z.querySelectorAll('.zone-token').length, zahl: z.querySelector('.zkt-zahl').textContent,
                    name: getComputedStyle(z.querySelector('.tname')).display, titel: z.querySelector('.zone-token').title }; }""")
    assert zahl and zahl["n"] >= 10 and zahl["zahl"] == str(zahl["n"]) and zahl["name"] == "none" and zahl["titel"]
    # Die volle Spalte ist breiter als eine leere.
    breiten = sl.js("""() => [...document.querySelectorAll('.zkt-kopf')].slice(2).map(k => Math.round(k.getBoundingClientRect().width))""")
    assert breiten[1] > breiten[0] * 1.4, breiten
    # Nichts läuft über den Rand.
    assert sl.js("() => { const k = document.querySelector('.zkt'); return k.scrollWidth - k.clientWidth; }") <= 1
    funde = sl.js(KONTRAST_JS, ".zkt")
    assert not funde, funde
    _bild(sl, "karte_grosser_kampf.png")

    # Ziehen auf eine Zelle verschiebt (Ablageziel wie früher die Bahn).
    sl.js("""() => { window._dt = new DataTransfer();
      const t = [...document.querySelectorAll('.zones-target .zone-token')].find(t => t.title === 'Pirat 1');
      t.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
      document.querySelector('.zkt-zelle[data-zone="3"]').dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer: window._dt})); }""")
    assert sl.js("() => !!document.querySelector('.zkt-zelle.ablage-aktiv')")
    sl.js("""() => { document.querySelector('.zkt-zelle.ablage-aktiv').dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: window._dt}));
      document.dispatchEvent(new DragEvent('dragend', {bubbles: true})); }""")
    sl.warte_bis("() => App.state.combatants.find(c => c.name === 'Pirat 1').zone === 3")
