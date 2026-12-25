"""SL-Seitenleiste mit Schubladen (Kalle 04.12.2026, Variante B dunkel):
selten gebrauchte Panels liegen als Knopf links, ein Klick öffnet sie an der
Stelle der linken Spalte – der Kampf bleibt, wo und wie er ist."""
from hilfe import voller_tisch


# Im Kampf füllen die Kampfzonen den leeren Platz (seit 2.0.84), ohne ×.
NUR_ZONEN = """() => [...document.querySelectorAll('.schublade')].map(e => e.dataset.schublade).join() === 'zones'
  && !document.querySelector('[data-act=schublade-zu]')"""


def _kampf_box(sl):
    return sl.js("() => { const r = document.querySelector('.grid2 details.section[data-sec=combat]').getBoundingClientRect();"
                 " return [Math.round(r.left), Math.round(r.top), Math.round(r.width)]; }")


def test_schublade_auf_zu_und_anheften(tisch):
    sl, hs = voller_tisch(tisch)
    sl.page.set_viewport_size({"width": 1400, "height": 900})
    # Standard-Anordnung (conftest holt sonst alles in die Spalte).
    sl.js("() => { localStorage.setItem('panelAnordnung', JSON.stringify(STANDARD_ANORDNUNG)); render(); }")
    sl.warte_bis("() => !!document.querySelector('.seitenleiste .sl-knopf[data-sec=geld]')")
    # Standard: alles außer dem Kampf liegt als Knopf in der Leiste – auch
    # Zonen und Nachricht (fehlten in 2.0.41–2.0.43).
    knoepfe = sl.js("() => [...document.querySelectorAll('.sl-knopf')].map(b => b.dataset.sec)")
    assert knoepfe == ["zones", "message", "geld", "schiff", "karte", "bibliothek", "connect", "aufnahme", "protokolle"]
    links = sl.js("() => [...document.querySelectorAll('.sp1 > details.section')].map(d => d.dataset.sec)")
    assert links == []
    vorher = _kampf_box(sl)

    # Geld auf: Schublade an der Stelle der linken Spalte, Kampf unverändert.
    sl.klick(".sl-knopf[data-sec=geld]")
    sl.warte_bis("() => !!document.querySelector('.sp1 .schublade[data-schublade=geld] .panel-body')")
    assert sl.js("() => document.querySelector('.sl-knopf[data-sec=geld]').classList.contains('an')")
    assert _kampf_box(sl) == vorher
    # Zweiter Klick auf denselben Knopf schließt, × auch.
    sl.klick(".sl-knopf[data-sec=geld]")
    sl.warte_bis(NUR_ZONEN)
    sl.klick(".sl-knopf[data-sec=schiff]")
    sl.warte_bis("() => !!document.querySelector('.schublade[data-schublade=schiff] .ls-sl')")
    sl.klick("[data-act=schublade-zu]")
    sl.warte_bis(NUR_ZONEN)
    # Nachricht öffnet wie die anderen als Schublade.
    sl.klick(".sl-knopf[data-sec=message]")
    sl.warte_bis("() => !!document.querySelector('.sp1 .schublade[data-schublade=message] .panel-body')")
    assert _kampf_box(sl) == vorher
    sl.klick("[data-act=schublade-zu]")

    # Anheften: Panel wandert in die Spalte (offen), Knopf verschwindet.
    sl.klick(".sl-knopf[data-sec=bibliothek]")
    sl.klick("[data-act=schublade-anheften]")
    sl.warte_bis("() => !!document.querySelector('.sp1 > details.section[data-sec=bibliothek][open]')")
    assert not sl.js("() => !!document.querySelector('.sl-knopf[data-sec=bibliothek]')")
    gespeichert = sl.js("() => JSON.parse(localStorage.getItem('panelAnordnung'))")
    assert "bibliothek" in gespeichert["links"] and "bibliothek" not in gespeichert["leiste"]
    # Zurücksetzen bringt den Standard.
    sl.klick(".kopf-menue summary")
    sl.klick("[data-act=anordnung-zuruecksetzen]")
    sl.warte_bis("() => !!document.querySelector('.sl-knopf[data-sec=bibliothek]')")
    assert not sl.fehler, sl.fehler


def test_alte_anordnung_wandert_in_die_leiste(tisch):
    sl, hs = voller_tisch(tisch)
    # Stand von vor der Seitenleiste: alles links, eigene Reihenfolge.
    sl.js("""() => localStorage.setItem('panelAnordnung', JSON.stringify({
      links: ['message', 'geld', 'zones', 'bibliothek', 'connect', 'aufnahme', 'protokolle', 'schiff'],
      rechts: ['combat'] }))""")
    sl.page.reload()
    sl.warte_bis("() => !!document.querySelector('.seitenleiste .sl-knopf')", frist=10000)
    links = sl.js("() => [...document.querySelectorAll('.sp1 > details.section')].map(d => d.dataset.sec)")
    assert links == []
    assert sl.js("() => document.querySelectorAll('.sl-knopf').length") == 9
    # Kampf & Initiative lässt sich nicht in die Leiste legen.
    sl.js("() => panelVerschieben('combat', 'leiste', null)")
    assert sl.js("() => !!document.querySelector('.grid2 details.section[data-sec=combat]')")
    assert not sl.fehler, sl.fehler


def test_anordnung_aus_2041_bekommt_zonen_und_nachricht(tisch):
    """Mit 2.0.41–2.0.43 gemerkt: Zonen/Nachricht in der Spalte, Leiste ohne
    sie. Nach dem Update liegen beide einmal vorn in der Leiste – wer sie
    danach wieder anheftet, behält das."""
    sl, hs = voller_tisch(tisch)
    sl.js("""() => localStorage.setItem('panelAnordnung', JSON.stringify({
      links: ['requests', 'zones', 'message'], rechts: ['combat'],
      leiste: ['schiff', 'geld', 'bibliothek', 'connect', 'aufnahme', 'protokolle'] }))""")
    sl.page.reload()
    sl.warte_bis("() => !!document.querySelector('.seitenleiste .sl-knopf')", frist=10000)
    knoepfe = sl.js("() => [...document.querySelectorAll('.sl-knopf')].map(b => b.dataset.sec)")
    assert knoepfe == ["zones", "message", "schiff", "geld", "bibliothek", "connect", "aufnahme", "protokolle", "karte"]
    # Wieder anheften bleibt auch nach dem Neuladen.
    sl.js("() => panelVerschieben('zones', 'links', null)")
    sl.page.reload()
    sl.warte_bis("() => !!document.querySelector('.sp1 > details.section[data-sec=zones]')", frist=10000)
    assert not sl.js("() => !!document.querySelector('.sl-knopf[data-sec=zones]')")
    assert not sl.fehler, sl.fehler


def test_zonen_in_spalte_bleiben_bei_offener_schublade_sichtbar(tisch):
    """Kalle 25.12.2026: Zonen in die linke Spalte gezogen, Bibliothek offen ->
    Panel und Leistenknopf waren beide weg (Spalte zeigte nur die Schublade)."""
    sl, hs = voller_tisch(tisch)
    sl.page.set_viewport_size({"width": 1400, "height": 900})
    sl.js("() => { localStorage.setItem('panelAnordnung', JSON.stringify(STANDARD_ANORDNUNG)); render(); }")
    sl.warte_bis("() => !!document.querySelector('.seitenleiste .sl-knopf[data-sec=bibliothek]')")
    sl.klick(".sl-knopf[data-sec=bibliothek]")
    sl.warte_bis("() => !!document.querySelector('.sp1 .schublade[data-schublade=bibliothek]')")
    sl.js("() => panelVerschieben('zones', 'links', null)")
    sl.warte_bis("() => !!document.querySelector('.sp1 details.section[data-sec=zones]')")
    assert sl.js("() => !!document.querySelector('.sp1 .schublade[data-schublade=bibliothek]')")
    assert not sl.fehler, sl.fehler
