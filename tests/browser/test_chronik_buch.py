"""Chronik als Buch (2.0.54): neuester Abend offen als Kapitel, ältere als
Medaillon mit erstem Satz, Titel nicht doppelt."""
from hilfe import voller_tisch

ABEND2 = ("# Abend 2: Die Kupferklippe\nWir landeten im Regen. Korgo stritt mit dem Hafenmeister.\n\n"
          "Dann kam der Sturm.")


def test_chronik_als_buch(tisch):
    sl, hs = voller_tisch(tisch)
    tisch.gm({"type": "protokoll_speichern", "text": ABEND2, "freigegeben": True})
    h = hs[0]
    h.warte_bis("() => App.state.protokolle.length === 2")
    h.js("() => { Prot.offen = true; Prot.auf = new Set(); protokollOeffnen(); render(); }")
    # Neuester Abend liegt offen: Kapitel II, Titel ohne „Abend 2:", Text da.
    h.warte_bis("() => document.querySelector('.buch-offen .buch-text p')")
    assert "Kapitel II" in h.js("document.querySelector('.buch-offen .buch-nr').textContent")
    assert h.js("document.querySelector('.buch-offen .buch-titel').textContent") == "Die Kupferklippe"
    assert h.js("document.querySelectorAll('.buch-offen .buch-band').length") == 1
    # Überschrift „# Abend 2: …" nicht noch einmal im Text.
    assert "Kupferklippe" not in h.js("document.querySelector('.buch-offen .buch-text').textContent")
    # Älterer Abend: Medaillon „I" + erster Satz, antippen klappt auf.
    h.warte_bis("() => /Alles begann im Nebel/.test(document.querySelector('.buch-zu small').textContent)")
    assert h.js("document.querySelector('.buch-zu .buch-roem').textContent") == "I"
    h.klick(".buch-zu .buch-zeile")
    h.warte_bis("() => document.querySelectorAll('.buch-offen').length === 2")
    # Zuklappen über den Kapitelkopf.
    h.klick(".buch-offen .buch-kopf")
    h.warte_bis("() => document.querySelectorAll('.buch-offen').length === 1")
    h.kein_waagrechtes_scrollen("Chronik")
    # „Alles am Stück" gibt es weiter.
    h.klick("[data-act=prot-chronik]")
    h.warte_bis("() => document.querySelector('.chronik')")
    assert not tisch.alle_fehler()


def test_roemisch(tisch):
    sl = tisch.sl()
    assert sl.js("[1, 4, 9, 14, 40, 2026].map(roemisch).join(' ')") == "I IV IX XIV XL MMXXVI"
    assert sl.js("kapitelTitel('Abend 3 – Sturm')") == "Sturm"
    assert sl.js("kapitelTitel('Abend 3')") == "Abend 3"
