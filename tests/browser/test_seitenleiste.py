"""SL-Seitenleiste mit Schubladen (Kalle 04.12.2026, Variante B dunkel):
selten gebrauchte Panels liegen als Knopf links, ein Klick öffnet sie an der
Stelle der linken Spalte – der Kampf bleibt, wo und wie er ist."""
from hilfe import voller_tisch


def _kampf_box(sl):
    return sl.js("() => { const r = document.querySelector('.grid2 details.section[data-sec=combat]').getBoundingClientRect();"
                 " return [Math.round(r.left), Math.round(r.top), Math.round(r.width)]; }")


def test_schublade_auf_zu_und_anheften(tisch):
    sl, hs = voller_tisch(tisch)
    sl.page.set_viewport_size({"width": 1400, "height": 900})
    # Standard-Anordnung (conftest holt sonst alles in die Spalte).
    sl.js("() => { localStorage.setItem('panelAnordnung', JSON.stringify(STANDARD_ANORDNUNG)); render(); }")
    sl.warte_bis("() => !!document.querySelector('.seitenleiste .sl-knopf[data-sec=geld]')")
    # Standard: Leiste hält Geld, Schiff, Bibliothek, Beitritt, Aufnahme, Chronik;
    # in der Spalte stehen nur noch Zonen und Nachricht.
    knoepfe = sl.js("() => [...document.querySelectorAll('.sl-knopf')].map(b => b.dataset.sec)")
    assert knoepfe == ["geld", "schiff", "bibliothek", "connect", "aufnahme", "protokolle"]
    links = sl.js("() => [...document.querySelectorAll('.sp1 > details.section')].map(d => d.dataset.sec)")
    assert links == ["zones", "message"]
    vorher = _kampf_box(sl)

    # Geld auf: Schublade an der Stelle der linken Spalte, Kampf unverändert.
    sl.klick(".sl-knopf[data-sec=geld]")
    sl.warte_bis("() => !!document.querySelector('.sp1 .schublade[data-schublade=geld] .panel-body')")
    assert sl.js("() => document.querySelector('.sl-knopf[data-sec=geld]').classList.contains('an')")
    assert not sl.js("() => !!document.querySelector('.sp1 > details.section[data-sec=zones]')")
    assert _kampf_box(sl) == vorher
    # Zweiter Klick auf denselben Knopf schließt, × auch.
    sl.klick(".sl-knopf[data-sec=geld]")
    sl.warte_bis("() => !document.querySelector('.schublade')")
    sl.klick(".sl-knopf[data-sec=schiff]")
    sl.warte_bis("() => !!document.querySelector('.schublade[data-schublade=schiff] .ls-sl')")
    sl.klick("[data-act=schublade-zu]")
    sl.warte_bis("() => !document.querySelector('.schublade') && !!document.querySelector('.sp1 > details[data-sec=zones]')")

    # Anheften: Panel wandert in die Spalte (offen), Knopf verschwindet.
    sl.klick(".sl-knopf[data-sec=bibliothek]")
    sl.klick("[data-act=schublade-anheften]")
    sl.warte_bis("() => !!document.querySelector('.sp1 > details.section[data-sec=bibliothek][open]')")
    assert not sl.js("() => !!document.querySelector('.sl-knopf[data-sec=bibliothek]')")
    gespeichert = sl.js("() => JSON.parse(localStorage.getItem('panelAnordnung'))")
    assert "bibliothek" in gespeichert["links"] and "bibliothek" not in gespeichert["leiste"]
    # Zurücksetzen bringt den Standard.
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
    assert links == ["message", "zones"]          # eigene Reihenfolge bleibt
    assert sl.js("() => document.querySelectorAll('.sl-knopf').length") == 6
    # Kampf & Initiative lässt sich nicht in die Leiste legen.
    sl.js("() => panelVerschieben('combat', 'leiste', null)")
    assert sl.js("() => !!document.querySelector('.grid2 details.section[data-sec=combat]')")
    assert not sl.fehler, sl.fehler
