"""Nachttest 09.12.2026: Texte mit HTML, Anführungszeichen und ${…} in jedes
Feld (Namen, Notizen samt Steckbrief, Chronik, Schiff, Geld, Effekte, Gruppen,
Countdown, Anfragen, Karte), dann SL + Handys + TV alles durchklicken. Kein
Text darf als HTML/Script laufen - sonst könnte ein Name im Handy die Anzeige
des SL zerlegen. War sauber; der Test hält das fest."""
import re
from hilfe import kriechen, panel_auf

INIT = "window.__xss = []; window.__x = (n) => window.__xss.push(n);"
def P(n):
    return f"Z{n}\"'><img src=x onerror=__x({n})>`${{__x({n})}}</b>&amp;"

def test_boese(tisch, server):
    sl = tisch.sl()
    sl.ctx.add_init_script(INIT); sl.reload(); sl.warte_bis("() => App.state && App.role==='gm'")
    hs = []
    for i, gr in enumerate(("iphone", "klein")):
        h = tisch.handy_offen(gr, name=f"H{i}")
        h.ctx.add_init_script(INIT); h.reload(); h.warte_bis("() => App.state && App.role==='player'")
        k = h.page.locator("[data-act=join-modus][data-modus=neu]")
        if k.count(): k.first.click()
        h.fill("#joinneu", P(10 + i)[:40]); h.fill("#joinname", P(20 + i)[:40]) if h.locator("#joinname").count() else None
        h.klick("[data-act=join-neu]")
        h.warte_bis("() => App.joined && App.myPlayerId && App.state && App.state.combatants.some(c => c.playerId === App.myPlayerId)", frist=15000)
        hs.append(h)
    g = tisch.gm
    g({"type": "roster_upsert", "name": P(1), "isWildCard": True})
    g({"type": "bestiary_upsert", "name": P(2), "isWildCard": True, "spielwerte": P(3) + "\nSäbel: " + P(4)})
    g({"type": "ally_upsert", "name": P(5), "isWildCard": False})
    st = sl.state()
    g({"type": "add_npc_from_bestiary", "id": st["bestiary"][0]["id"], "count": 2})
    g({"type": "add_ally_from_library", "id": st["allies"][0]["id"]})
    g({"type": "add_npc", "name": P(6), "count": 1})
    g({"type": "save_encounter", "name": P(7)})
    g({"type": "message", "target": "all", "text": P(8)})
    g({"type": "protokoll_speichern", "text": "# " + P(9) + "\n" + P(30) + "\n\n**" + P(31) + "**", "freigegeben": True})
    g({"type": "schiff", "werte": {"name": P(32), "art": P(33)}})
    g({"type": "geld", "was": "geben", "ziele": ["gruppe"], "art": "dreher", "anzahl": 5, "wofuer": P(34)})
    g({"type": "geld", "was": "geben", "ziele": ["gruppe"], "art": "fater", "anzahl": 1, "wofuer": P(35)})
    g({"type": "countdown_setzen", "text": P(36), "runden": 3})
    cs = sl.state()["combatants"]
    g({"type": "group_create", "ids": [c["id"] for c in cs if not c.get("playerId")][:2], "name": P(37)})
    for c in cs:
        g({"type": "effect_add", "id": c["id"], "name": P(38), "runden": 2})
        g({"type": "set_note", "id": c["id"], "note": P(39)})
    hs[0].js(f"""() => gmAction({{type: 'notizen_setzen', eintraege: [
        {{id: 'n1', text: {P(40)!r}, thema: {P(41)[:30]!r}}},
        {{id: 'n2', text: {P(42)!r}, thema: 'Leute', felder: [[{P(43)[:20]!r}, {P(44)!r}]]}}]}})""")
    for j, th in enumerate(("Orte", "Leute", "Schiff", "Aufträge", "Beute", "Eigentum", P(45)[:30])):
        hs[1].js("(e) => gmAction({type: 'gruppen_notiz', op: 'neu', eintrag: e})",
                 {"id": f"g{j}", "text": P(50 + j), "thema": th, "felder": [[P(60 + j)[:20], P(70 + j)]]})
    hs[1].js(f"() => gmAction({{type: 'request', kind: 'status', detail: {{woundsDelta: 1}}, label: {P(80)!r}}})")
    sl.page.wait_for_timeout(800)
    st = sl.state()
    for o in [e for e in st.get("gruppenNotizen", []) if e.get("thema") == "Orte"]:
        g({"type": "karte", "op": "reisen", "id": o["id"]})
    g({"type": "new_round"})
    for h in hs: h.js("() => gmActionOrPlayer({type: 'reveal', id: myCombatant().id})")
    g({"type": "apply_hit", "id": hs[0].js("() => myCombatant().id")})
    sl.page.wait_for_timeout(800)
    for sec in sl.js("() => [...new Set([...document.querySelectorAll('[data-sec]')].map(e => e.dataset.sec))]"):
        try: panel_auf(sl, sec)
        except Exception: pass
    kriechen(sl, max_klicks=300)
    for h in hs:
        kriechen(h, max_klicks=200)
    tv = tisch._neue_seite("TV", {"width": 1280, "height": 720}, False, False)
    tv.ctx.add_init_script(INIT); tv.goto(server.url + "tv"); tv.page.wait_for_timeout(2500)
    funde = {s.name: s.js("() => window.__xss") for s in tisch.seiten}
    # Die Texte müssen auch wirklich zu sehen gewesen sein (als Text).
    assert all(len(re.findall(r"onerror=__x", s.text())) >= 3 for s in tisch.seiten)
    assert not any(funde.values()), funde
