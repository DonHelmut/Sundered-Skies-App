"""Gruppe-Reiter (23.12.2026): ab 5 Figuren drei Spalten, sonst zwei."""
from hilfe import voller_tisch

JS = """(n) => { const echt = window.gruppeFiguren;
  window.gruppeFiguren = () => Array.from({length: n}, (_, i) => ({id: 'x' + i, name: 'F' + i, kind: 'player'}));
  try { const d = document.createElement('div'); d.innerHTML = gruppeSeiteHtml(null);
        return getComputedStyleCols(d); } finally { window.gruppeFiguren = echt; }
  function getComputedStyleCols(d) { const g = d.querySelector('.gr-grid'); return g.className; } }"""


def test_gruppe_spalten(tisch):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "klein"),))
    h = hs[0]
    assert "drei" not in h.js(JS, 4)
    assert "drei" in h.js(JS, 5)
    assert "drei" in h.js(JS, 7)
