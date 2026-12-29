"""Spickzettel und Bogen zeigen denselben Regelsatz (29.12.2026)."""


def test_spickzettel_und_bogen_gleich(tisch):
    tisch.sl()
    h = tisch.handy("Tessa", "klein")
    h.js("() => { REGEL_ABSCHNITTE.forEach(([k]) => Regeln.auf.add(k)); regelnOeffnen(); }")
    h.warte_bis("() => document.querySelectorAll('.regel-text').length === 8")
    spick = h.js("[...document.querySelectorAll('.regel-text li')].map(l => l.textContent)")
    assert len(spick) == h.js("Object.keys(REGEL_TEXTE).length") and all(spick)
    h.kein_waagrechtes_scrollen("Spickzettel")
    bogen = h.js("() => { const d = document.createElement('div');"
                 "d.innerHTML = regelTipp(bogenVon(myCombatant()));"
                 "return [...d.querySelectorAll('li')].map(l => l.textContent); }")
    wild = [z for z in spick if z.startswith("Wilder Angriff")]
    assert len(wild) == 1 and wild[0] in bogen
