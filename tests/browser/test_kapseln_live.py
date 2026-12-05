"""Kapseln live (Kalle 04.12.2026, Variante B+C): während der Aufnahme groß
das Connex von oben im Panel, klein als Ring oben in der Aufnahme-Pille; das
Viertel der lautesten Kapsel leuchtet gold."""
from test_aufnahme_pause import FAKE_MIKRO, _aufnahme_panel_auf

# Server tut so, als höre das Connex mit; Pegel stellt der Test selbst ein.
FAKE_CONNEX = """() => {
  window._pegel = [0.1, 0.9, 0.2, 0.05];
  const echt = window.fetch.bind(window);
  window.fetch = async (url, opt) => {
    const u = String(url);
    if (u.startsWith('/api/aufnahme/kapseln')) return new Response(JSON.stringify({ pegel: window._pegel }));
    const r = await echt(url, opt);
    if (u === '/api/aufnahme') {
      const j = await r.json();
      j.sprache = j.sprache || {};
      j.sprache.richtung = { laeuft: true, geraet: 'SSL CONNEX', einrichtung: { connex: true, kapseln: true } };
      return new Response(JSON.stringify(j));
    }
    return r;
  };
}"""

LAUT = """(sel) => [...document.querySelectorAll(sel + ' .kr-seg')].map(e => e.classList.contains('laut'))"""


def test_kapseln_leuchten_im_panel_und_oben(tisch):
    sl = tisch.sl(1400, 900)
    sl.js(FAKE_MIKRO)
    sl.js(FAKE_CONNEX)
    _aufnahme_panel_auf(sl)
    sl.klick("[data-act=aufn-start]")
    sl.warte_bis("() => Aufn.rec && Aufn.rec.state === 'recording'")
    sl.js("() => aufnStatusLaden()")
    sl.warte_bis("() => document.querySelector('.aufn-kapseln .kapsel-ring') && document.querySelector('.aufn-kopf .kapsel-ring.mini')")
    sl.warte_bis("() => document.querySelector('.aufn-kapseln .kr-seg.laut')")
    assert sl.js(LAUT, ".aufn-kapseln") == [False, True, False, False]
    assert sl.js(LAUT, ".aufn-kopf") == [False, True, False, False]
    # Sprecher wechselt: Kapsel 4 wird laut.
    sl.js("() => { window._pegel = [0.1, 0.2, 0.1, 0.8]; }")
    sl.warte_bis("() => document.querySelectorAll('.aufn-kapseln .kr-seg')[3].classList.contains('laut')")
    assert sl.js(LAUT, ".aufn-kopf") == [False, False, False, True]
    # Alle leise: nichts gold.
    sl.js("() => { window._pegel = [0.05, 0.1, 0.08, 0.02]; }")
    sl.warte_bis("() => !document.querySelector('.kapsel-ring .kr-seg.laut')")
    assert "Sitzplatz-Erkennung an (4 Kapseln)" not in sl.js("() => document.body.textContent")
    sl.js("() => aufnahmeBeenden()")
    sl.warte_bis("() => !Aufn.rec")
    sl.warte_bis("() => !document.querySelector('.kapsel-ring')")
