"""Rundgang Nachtlauf 3 (11.12.2026): Wunden mit 3 Handys – Wegstecken offen
während Handy offline, Treffer/K.O., Kampf beenden, Heilen-Runde mit
Verletzung, Schiff-Treffer und Himmelskarte während der Heilen-Runde,
danach alle Handy-Knöpfe durchkriechen."""
from hilfe import kriechen, voller_tisch


def _weg(h):
    for _ in range(4):
        k = h.locator("[data-act=dismiss-msg]")
        if k.count():
            try: k.first.click(timeout=1000)
            except Exception: pass
            h.page.wait_for_timeout(200)


def _ich(h):
    return h.js("App.state.combatants.find(c => c.playerId === App.myPlayerId).id")


def _c(sl, cid):
    return next(c for c in sl.state()["combatants"] if c["id"] == cid)


def test_wunden_heilen_schiff_karte(tisch, server):
    sl, hs = voller_tisch(tisch, handys=(("Tessa", "iphone"), ("Korgo", "klein"), ("Mira", "gross")))
    g = tisch.gm
    for h in hs: _weg(h)
    ids = [_ich(h) for h in hs]
    for i in ids:
        if not _c(sl, i).get("revealed"):
            g({"type": "reveal", "id": i})
    # Tessa: Treffer → Wegstecken-Frage, Handy offline, SL heilt per ⋯ → Frage weg.
    g({"type": "apply_hit", "id": ids[0], "steigerungen": 1})
    hs[0].locator("[data-act=wegstecken-ja]").wait_for(timeout=10000)
    hs[0].ctx.set_offline(True); hs[0].page.wait_for_timeout(1500)
    g({"type": "set_status", "id": ids[0], "wounds": 0})
    hs[0].ctx.set_offline(False)
    hs[0].reload(); hs[0].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _weg(hs[0])
    hs[0].page.wait_for_timeout(800)
    assert not hs[0].js("() => !!document.querySelector('[data-act=wegstecken-ja]')")
    # Korgo: Treffer, wegstecken (2 weg), dann K.O. – Mira: 2 Wunden.
    g({"type": "apply_hit", "id": ids[1], "steigerungen": 2})
    ja = hs[1].locator("[data-act=wegstecken-ja]"); ja.wait_for(timeout=10000)
    hs[1].page.wait_for_timeout(750); ja.click()
    k = hs[1].locator(".daumen-leiste [data-act=wegstecken][data-weg='1']"); k.wait_for(timeout=10000)
    hs[1].page.wait_for_timeout(750); k.click()
    sl.warte_bis("(i) => App.state.combatants.find(c => c.id === i).status.wounds === 1", ids[1])
    g({"type": "apply_hit", "id": ids[1], "steigerungen": 4})
    g({"type": "set_status", "id": ids[2], "wounds": 2})
    # Mira offline, Kampf endet, Heilen-Runde.
    hs[2].ctx.set_offline(True); hs[2].page.wait_for_timeout(1000)
    g({"type": "end_combat"})
    g({"type": "heilrunde_start"})
    st = sl.state()
    assert set(st["heilrunde"]["ids"]) >= {ids[1], ids[2]}
    g({"type": "heil_ko", "id": ids[1], "erg": "ja"})
    g({"type": "heil_verletzung", "id": ids[1]})
    g({"type": "heil_wurf", "id": ids[2], "heiler": ids[0], "erg": "1"})
    g({"type": "heil_wurf", "id": ids[1], "heiler": ids[0], "erg": "1"})
    # Schiff + Karte mitten drin.
    g({"type": "schiff", "werte": {"name": "Sturmkrähe", "robustheit": 14}})
    g({"type": "schiff", "feld": "schaden", "plus": 2})
    g({"type": "karte", "op": "neu", "name": "Wolkenhafen"})
    sl.warte_bis("() => Object.keys(App.state.karte.orte).length > 0")
    ort = list(sl.state()["karte"]["orte"])[-1]
    g({"type": "karte", "op": "reisen", "id": ort})
    g({"type": "heil_rast"})
    g({"type": "heil_rast_wurf", "id": ids[2], "erg": "1"})
    hs[2].ctx.set_offline(False)
    hs[2].reload(); hs[2].warte_bis("() => App.joined && App.myPlayerId && App.state", frist=15000)
    _weg(hs[2])
    assert _c(sl, ids[2])["status"]["wounds"] == 0
    for h in hs:
        h.page.wait_for_timeout(300)
        h.kein_waagrechtes_scrollen("Heilen-Runde")
    # Alle Knöpfe der Handys durchdrücken (Heilen-Runde läuft noch).
    for h in hs:
        for r in ("gruppe", "kampf"):
            try: h.reiter(r)
            except Exception: pass
            kriechen(h, max_klicks=120, breite_pruefen=True)
        assert not h.zu_breit_nach, h.zu_breit_nach
    # SL: Heilen-Runde-Knöpfe durchkriechen.
    sl.page.set_viewport_size({"width": 1366, "height": 900})
    kriechen(sl, max_klicks=200)
    g({"type": "heilrunde_ende"})
    log = (server.daten.parent / f"server-{server.port}.log").read_text(errors="replace")
    assert "Traceback" not in log and "FEHLER" not in log, log[-3000:]
    assert tisch.alle_fehler() == []


_UEBERLAPP_JS = """() => {
  const zeile = document.querySelector('.kampf-knoepfe');
  const z = zeile.getBoundingClientRect();
  const r = [...zeile.querySelectorAll('button, select')].filter(b => b.offsetParent)
    .map(b => [b.textContent.trim().slice(0, 20), b.getBoundingClientRect()]);
  const aus = [];
  for (let i = 0; i < r.length; i++) {
    const a = r[i][1];
    if (a.right > z.right + 1) aus.push(r[i][0] + ' ragt raus');
    for (let j = i + 1; j < r.length; j++) {
      const b = r[j][1];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1)
        aus.push(r[i][0] + ' über ' + r[j][0]);
    }
  }
  return aus; }"""


def test_kampfknoepfe_nur_spieler_am_laptop(tisch):
    """Gefunden 11.12.2026: nur Spieler ausgeteilt (noch keine Gegner) und ein
    vorbereiteter Kampf da → am 1366er-Laptop lag der Schnellstart unter
    „↶ Zurück", „Kampf beenden" ragte aus dem Panel."""
    sl = tisch.sl(1366, 860)
    g = tisch.gm
    for n in ("Flix", "Korgo"):
        g({"type": "roster_upsert", "name": n, "isWildCard": True})
        g({"type": "add_from_roster", "id": sl.js("App.state.roster.at(-1).id")})
    g({"type": "bestiary_upsert", "name": "Pirat"})
    g({"type": "encounter_upsert", "name": "Enterkommando",
       "members": [{"name": "Pirat", "zone": 1, "anzahl": 2, "bestiaryId": sl.state()["bestiary"][0]["id"]}]})
    # Vor dem Austeilen: Schnellstart steht da.
    sl.warte_bis("() => !!document.querySelector('.kampf-knoepfe [data-act=schnellkampf-start]')")
    g({"type": "new_round"})
    for mit_countdown in (False, True):
        if mit_countdown:
            g({"type": "countdown_setzen", "text": "Ventil schließen", "runden": 4})
        sl.page.wait_for_timeout(500)
        assert sl.js(_UEBERLAPP_JS) == [], mit_countdown
    # Nach „Kampf beenden" ist der Schnellstart wieder da.
    g({"type": "end_combat"})
    sl.warte_bis("() => !!document.querySelector('[data-act=schnellkampf-start]')")
    assert tisch.alle_fehler() == []
