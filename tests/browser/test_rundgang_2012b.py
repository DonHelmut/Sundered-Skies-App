"""Rundgang Nachtlauf 2 (20.12.2026): Talente beim Austeilen mit 3 Handys -
Schnell/Kühler Kopf/Zögerlich, Talente zwischen Austeilen und Aufdecken
umgestellt, Neu ziehen, Abwarten, 14 Runden. Gefunden: das Schild auf einer
verworfenen Karte („Zögerlich – stärkere fliegt") richtete sich nach den
AKTUELLEN Talenten. Wer nach dem Austeilen noch umstellte, sah auf einem
verworfenen Ass „Schnell – 5 oder weniger"."""

MEIN = "App.state.combatants.find(c => c.playerId === App.myPlayerId)"


def test_schild_nach_talenten_beim_ziehen(tisch):
    sl = tisch.sl()
    korgo = tisch.handy("Korgo", "klein")
    tisch.gm({"type": "add_npc", "name": "Möwe", "count": 1})
    cid = korgo.js(MEIN + ".id")
    korgo.js(f"() => gmAction({{type: 'talents_update', id: {MEIN}.id, talents: ['zoegerlich'],"
             " gluck: false, grosses_gluck: false})")
    korgo.warte_bis(f"() => {MEIN}.talents.includes('zoegerlich')")
    # Zögerlich zieht zwei und behält die schwächere - außer bei einem Joker.
    # So lange austeilen, bis der Zug wirklich zwei normale Karten hat.
    for _ in range(30):
        tisch.gm({"type": "new_round", "runde": sl.state()["round"]})
        korgo.warte_bis(f"() => !!{MEIN}.card")
        draw = korgo.js(f"{MEIN}.draw")
        if draw and len(draw) == 2 and not any(k["rank"] == "JOKER" for k in draw):
            break
    else:
        raise AssertionError("nie zwei normale Karten gezogen")
    # Nach dem Austeilen Zögerlich wieder raus (Spieler hatte sich vertippt).
    korgo.js(f"() => gmAction({{type: 'talents_update', id: {MEIN}.id, talents: [],"
             " gluck: false, grosses_gluck: false})")
    korgo.warte_bis(f"() => {MEIN}.talents.length === 0")
    korgo.warte_bis("() => !(App.revealLockUntil > Date.now()) && !!document.querySelector('.flip.await-tap')",
                    frist=8000)
    korgo.klick(".flip.await-tap")
    # Seit dem Talent-Fächer (20.12.2026) nennt die Messing-Plakette das Talent.
    korgo.warte_bis("() => !!document.querySelector('.tf-plakette')", frist=6000)
    schild = korgo.js("() => document.querySelector('.tf-plakette').textContent")
    assert "Zögerlich" in schild, schild
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).revealed", cid)
    assert not tisch.alle_fehler(), tisch.alle_fehler()
