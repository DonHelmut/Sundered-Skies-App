"""Joker-Prachtkarte (2.0.54): alle 12 Stile im Spiel, Messingrahmen,
Foil-Glanz, Bild ohne Lichtschleier, alte Auswahl (4 Stile) = alle."""

ALLE = ["riss", "siegel", "glyphen", "orbit", "ritual", "zerrissen", "entladung",
        "blitz", "splitter", "aura", "schwingen", "astrolab"]


def test_alle_stile_im_spiel(tisch):
    sl = tisch.sl()
    assert sl.js("Cards.JOKER_STILE") == ALLE
    ergebnis = sl.js("""(alle) => alle.map((st) => {
      Cards.setJokerStil(st);
      const box = document.createElement('div');
      box.innerHTML = Cards.renderCardSVG({ id: 'j', suit: 'joker', rank: 'JOKER', jokerColor: 'red' }, '/static/icon-192.png');
      document.body.appendChild(box);
      const r = { stil: st, foil: !!box.querySelector('.joker-foil'), bild: !!box.querySelector('image'),
                  plakette: [...box.querySelectorAll('text')].some((t) => t.textContent === 'JOKER') };
      box.remove();
      return r;
    })""", ALLE)
    sl.js("Cards.setJokerStil(null)")
    for r in ergebnis:
        assert r["foil"] and r["bild"] and r["plakette"], r
    assert not tisch.alle_fehler()


def test_bild_ohne_lichtschleier(tisch):
    sl = tisch.sl()
    svg = sl.js("""() => { Cards.setJokerStil('riss');
      const s = Cards.renderCardSVG({ id: 'j', suit: 'joker', rank: 'JOKER', jokerColor: 'black' }, '/static/icon-192.png');
      Cards.setJokerStil(null); return s; }""")
    # Mit Bild: Rand-Verlauf dunkel (Vignette), nicht in der Glow-Farbe.
    rand = svg[svg.index('rand"'):svg.index("</radialGradient>", svg.index('rand"'))]
    assert "#000" in rand and "#5fe0a8" not in rand


def test_alte_auswahl_heisst_alle(tisch):
    sl = tisch.sl()
    assert sl.js("Cards.jokerAuswahlErweitern(['riss', 'siegel', 'glyphen', 'orbit']).length") == len(ALLE)
    assert sl.js("Cards.jokerAuswahlErweitern(['riss', 'orbit'])") == ["riss", "orbit"]
