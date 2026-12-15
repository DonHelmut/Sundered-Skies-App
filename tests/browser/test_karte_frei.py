"""Karte frei (Kalle, 09.12.2026, Variante C): Joker/Talente stehen als
Buchliste UNTER der eigenen Karte statt als Pillen darauf, und
„Außer Reichweite" bricht in den Kampfzonen am Handy nicht mehr um."""

# Den Joker legt der Test am Handy selbst hin: das Deck lässt sich von außen
# nicht steuern, geprüft wird hier nur, wie die Seite ihn zeigt.
JOKER_HIN = """() => {
  const s = App.state; const me = s.combatants.find(c => c.playerId === App.myPlayerId);
  me.card = { id: 'jx', suit: 'joker', rank: 'JOKER', jokerColor: 'red' };
  me.revealed = true;
  me.talents = ['maechtiger_hieb', 'volltreffer', 'energieschub'];
  App.revealed.add(me.id + ':jx');
  render();
}"""

LAGE = """() => {
  const karte = document.querySelector('#bigcard').getBoundingClientRect();
  const liste = document.querySelector('.karten-buch');
  const zeilen = [...document.querySelectorAll('.kbuch-zeile')];
  return { oben: liste && liste.getBoundingClientRect().top, karteUnten: karte.bottom,
           texte: zeilen.map(z => z.innerText.replace(/\\s+/g, ' ').trim()),
           ueber: zeilen.map(z => z.scrollWidth - z.clientWidth),
           pillen: document.querySelectorAll('.karten-hinweise').length };
}"""

ZONEN = """() => [...document.querySelectorAll('.zone-band')].map(b => {
  const n = b.querySelector('.zb-name'); const l = b.querySelector('.zb-label');
  return { name: n.textContent, hoch: n.getBoundingClientRect().height,
           zeile: parseFloat(getComputedStyle(n).lineHeight) || 20,
           breite: Math.round(l.getBoundingClientRect().width),
           oben: !!b.closest('.zd-an') && !b.classList.contains('empty') };
})"""


def _tisch(tisch, groesse):
    tisch.sl()
    h = tisch.handy("Korgo", groesse)
    tisch.gm({"type": "add_npc", "name": "Rambo"})
    tisch.gm({"type": "new_round", "runde": 0})
    h.warte_bis("() => !!document.querySelector('#bigcard')", frist=8000)
    h.page.wait_for_timeout(500)
    h.js(JOKER_HIN)
    h.warte_bis("() => !!document.querySelector('.karten-buch')")
    return h


def test_talente_unter_der_karte(tisch):
    h = _tisch(tisch, "iphone")
    lage = h.js(LAGE)
    assert lage["pillen"] == 0
    assert lage["oben"] >= lage["karteUnten"] - 1, "Liste liegt auf der Karte"
    assert [t.split(" ")[1] for t in lage["texte"]] == ["Joker", "Mächtiger", "Volltreffer", "Energieschub"]
    assert lage["texte"][0].endswith("+2 auf alles")
    assert all(u <= 1 for u in lage["ueber"]), lage
    assert not tisch.alle_fehler()


def test_kleines_handy_sehr_gross(tisch):
    h = _tisch(tisch, "klein")
    for schrift in ("gross", "sehrgross"):
        for skin in ("pergament", "dark"):
            h.js("([k, w]) => { applySkin(k); applySchrift(w); render(); }", [skin, schrift])
            h.page.wait_for_timeout(200)
            lage = h.js(LAGE)
            assert all(u <= 1 for u in lage["ueber"]), (skin, schrift, lage)
            h.kein_waagrechtes_scrollen(f"{skin}/{schrift}")
            zonen = h.js(ZONEN)
            # Jede Zonen-Beschriftung einzeilig, alle Spalten gleich breit.
            assert all(z["hoch"] < z["zeile"] * 1.6 for z in zonen), (skin, schrift, zonen)
            # Seit „Zonen dicht" (15.12.2026) steht der Name besetzter Zonen am
            # Handy oben über die ganze Breite - gleich breit sind nur noch
            # die Spalten der Ziel-Bänder, die den Namen links tragen.
            seitlich = [z for z in zonen if not z["oben"]]
            assert len({z["breite"] for z in seitlich}) <= 1, (skin, schrift, zonen)
    assert not tisch.alle_fehler()


def test_sl_zeile_nur_kurzer_wert(tisch):
    h = _tisch(tisch, "iphone")
    tags = h.js("""() => [...document.querySelectorAll('.combatant .tag[title]')]
        .filter(t => t.title.includes(':')).map(t => t.textContent)""")
    assert "Nahkampf ×2" in tags and not any(":" in t for t in tags), tags
