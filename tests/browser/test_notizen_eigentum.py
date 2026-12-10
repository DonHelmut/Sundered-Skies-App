"""Notizen-Themen Aufträge/Beute/Eigentum/Schiff + 👥 Unser Eigentum im
Gruppe-Reiter (Kalle 06.12.2026, Variante B + Auftragsbrett aus C)."""
import os
import time

BILDER = os.environ.get("EIG_BILDER")   # gesetzt: Screenshots für Kalle


def _bild(h, name, sel):
    if BILDER:
        time.sleep(0.4)
        h.page.locator(sel).first.screenshot(path=os.path.join(BILDER, name))


def test_auftragsbrett_beute_ins_eigentum_und_truhe(tisch):
    sl = tisch.sl()
    sl.js("() => gmAction({type: 'schiff', werte: {name: 'Sturmkrähe', art: 'Leichter Kreuzer', robustheit: 14, tempo: 12, crew: 6, crewMax: 8}})")
    sl.js("() => gmAction({type: 'geld', was: 'geben', ziele: ['gruppe'], art: 'dreher', anzahl: 37})")
    h = tisch.handy("Korgo")
    h.js("""() => {
      gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: {id: 'a1', text: 'Fracht nach Jetzt\\n12 Kisten Uhrwerke. Nicht öffnen!',
        thema: 'Aufträge', felder: [['Auftraggeber', 'Vela'], ['Wo', 'Jetzt'], ['Lohn', '40 Dreher']]}});
      gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: {id: 'a2', text: 'Kopfgeld: Kapitän Rusk', thema: 'Aufträge',
        felder: [['Auftraggeber', 'Hafenwache'], ['Lohn', '1 Schicksal']]}});
      gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: {id: 'e1', text: 'Lagerhalle', thema: 'Eigentum',
        felder: [['Wert', '2 Dreher im Monat'], ['Wo ist es', 'Hier']]}});
      gmAction({type: 'notizen_setzen', eintraege: [{id: 'b1', text: 'Seelenstein-Splitter\\nGlüht nachts.', thema: 'Beute',
        erledigt: false, felder: [['Wert', '~3 Splitter'], ["Wer hat's", 'Korgo']]}]});
    }""")
    h.warte_bis("() => (App.state.gruppenNotizen || []).length === 3 && (App.state.meineNotizen || []).length === 1")
    h.reiter("notizen")
    # Feste Reiter für die neuen Themen.
    reiter = h.js("[...document.querySelectorAll('.notiz-reiter')].map(r => r.textContent.replace(/\\s*\\d+$/, '').trim())")
    for t in ("Aufträge", "Beute", "Eigentum", "Schiff"):
        assert t in reiter, reiter
    _bild(h, "1_alle.png", ".panel.notizen")

    # Auftragsbrett: Zettel mit Lohn-Siegel, Stand per Knopf.
    h.klick(".notiz-kachel[data-thema='Aufträge']")
    h.warte_bis("() => document.querySelectorAll('.ab-zettel').length === 2")
    assert "40 Dreher" in h.page.locator(".ab-zettel[data-id=a1] .ab-lohn").inner_text()
    h.klick(".ab-zettel[data-id=a1] [data-act=notiz-stand][data-wert=an]")
    h.warte_bis("() => !!document.querySelector('.ab-zettel[data-id=a1] .ab-stempel')")
    assert h.js("App.state.gruppenNotizen.find(e => e.id === 'a1').felder.some(f => f[0] === 'Stand')")
    _bild(h, "2_auftragsbrett.png", ".panel.notizen")
    # Tipp auf den Zettel = bearbeiten; „Stand" ist dort kein Textfeld.
    h.klick(".ab-zettel[data-id=a1] .ab-blatt")
    h.warte_bis("() => !!document.querySelector('.zeile.bearbeiten')")
    labels = h.js("[...document.querySelectorAll('.zeile.bearbeiten .nk-label')].map(l => l.textContent)")
    assert "Stand" not in labels and "Lohn" in labels
    h.klick("[data-act=notiz-abbrechen]")
    h.klick(".ab-zettel[data-id=a2] [data-act=notiz-stand][data-wert=fertig]")
    h.warte_bis("() => App.state.gruppenNotizen.find(e => e.id === 'a2').erledigt && !document.querySelector('.ab-zettel[data-id=a2]')")

    # Eigene Beute mit einem Tipp in unser Eigentum (wird 👥 Notiz).
    h.klick(".notiz-reiter[data-thema=Beute]")
    h.klick("li.karte[data-id=b1] .zt")
    _bild(h, "3_beute.png", ".panel.notizen")
    h.klick("li.karte[data-id=b1] [data-act=notiz-eigentum]")
    h.warte_bis("""() => { const e = App.state.gruppenNotizen.find(x => x.id === 'b1');
      return e && e.thema === 'Eigentum' && e.felder.some(f => f[0] === 'Wo ist es' && f[1] === 'Korgo')
        && !(App.state.meineNotizen || []).some(x => x.id === 'b1'); }""")
    h.warte_bis("() => App.notizFilter === 'Eigentum' && !!document.querySelector('li.karte.auf[data-id=b1]')")

    # Gruppe-Reiter: Truhe mit Kasse + Besitz, Am Schiff mit ＋.
    h.reiter("gruppe")
    truhe = h.page.locator(".eig-truhe").inner_text()
    assert "Lagerhalle" in truhe and "Seelenstein-Splitter" in truhe and "37" in truhe
    h.klick("[data-act=eig-neu][data-thema=Schiff]")
    h.warte_bis("() => App.handyReiter === 'notizen' && App.notizEdit && App.notizEdit.thema === 'Schiff' && App.notizEdit.gruppe")
    h.page.locator("#notiz-edit-titel").fill("Hülle")
    h.page.locator("#notiz-edit").fill("Kaputt beim Parken in Hier")
    h.klick("[data-act=notiz-fertig]")
    h.warte_bis("() => App.state.gruppenNotizen.some(e => e.thema === 'Schiff' && e.text.startsWith('Hülle'))")
    h.reiter("gruppe")
    assert "Kaputt beim Parken" in h.page.locator(".eig-am-schiff").inner_text()
    _bild(h, "4_gruppe.png", ".gruppe")
    h.klick(".eig-ding")
    h.warte_bis("() => App.handyReiter === 'notizen' && App.notizFilter === 'Eigentum'")
    h.reiter("gruppe")
    h.klick("[data-act=eig-kasse]")
    h.warte_bis("() => App.handyReiter === 'geld' && App.geld.konto === 'gruppe'")
    h.kein_waagrechtes_scrollen("Geld")


def test_auftrag_bearbeiten_behaelt_stand_vom_anderen_handy(tisch):
    """Nachtlauf 10.12.2026: Tessa bearbeitet einen Auftrag, Korgo tippt
    derweil „Angenommen". Tessas Speichern löschte das wieder (das Formular
    schickte den Stand vom Öffnen mit)."""
    tisch.sl()
    a, b = tisch.handy("Tessa"), tisch.handy("Korgo", "klein")
    a.js("""() => gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: {id: 'a1', text: 'Fracht nach Jetzt',
        thema: 'Aufträge', felder: [['Lohn', '40 Dreher']]}})""")
    for h in (a, b):
        h.warte_bis("() => (App.state.gruppenNotizen || []).length === 1")
        h.reiter("notizen")
        h.klick(".notiz-kachel[data-thema='Aufträge']")
        h.warte_bis("() => !!document.querySelector('.ab-zettel[data-id=a1]')")
    a.klick(".ab-zettel[data-id=a1] .ab-blatt")
    a.warte_bis("() => !!document.querySelector('.zeile.bearbeiten')")
    b.klick(".ab-zettel[data-id=a1] [data-act=notiz-stand][data-wert=an]")
    a.warte_bis("() => App.state.gruppenNotizen[0].felder.some(f => f[0] === 'Stand')")
    a.page.locator(".zeile.bearbeiten .notiz-feld-in").first.fill("50 Dreher")
    a.klick("[data-act=notiz-fertig]")
    b.warte_bis("() => App.state.gruppenNotizen[0].felder.some(f => f[1] === '50 Dreher')")
    felder = b.js("App.state.gruppenNotizen[0].felder")
    assert ["Stand", "Angenommen"] in felder, felder
    assert not tisch.alle_fehler()
