// Zug-Leiste: die Reihenfolge als Kartenreihe oben (Kalle 03.12.2026,
// Vorschlag A aus der Runde „von ähnlichen Apps abschauen"). Wer dran ist,
// liegt groß und glüht, wer schon dran war, verblasst, danach die Runde.
// Teil der Client-Logik (siehe Liste oben in app.js). Wird erst beim Rendern
// aufgerufen - darf also alles aus den anderen Dateien benutzen.
//
// Drei Regeln aus Kalles Antwort:
// 1. Erst zeigen, wenn die Karten fertig ausgeteilt sind. Bei neuer Runde
//    blendet die Reihe aus und nach dem Austeilen wieder ein.
// 2. Nicht starr: beim Zugwechsel bleiben die Karten dieselben DOM-Knoten
//    (data-rkey), nur Klassen und die Verschiebung der Reihe ändern sich -
//    so rutscht sie weich weiter, die neue Karte wächst, die alte verblasst.
// 3. Nicht stören: der Platz der Leiste steht fest, solange gekämpft wird.
//    Sonst schob das Einblenden beim SL alle Tafeln und am Handy die Karte
//    nach unten (Kalle 11.11.: beim SL rückt nichts mehr; Messung 15.11.).

// So lange bleibt die Reihe nach einer neuen Runde weg: die Karten fliegen
// erst herein (Austeilen + Aufdeck-Bogen der Liste, ~2 s bei 7 Figuren).
const ZL_PAUSE = 2400;

// Maße (px) für die Verschiebung - müssen zu style.css (.zugleiste) passen.
const ZL_MASS = {
  sl: { breit: 64, gap: 12, vorher: 3 },
  handy: { breit: 38, gap: 6, vorher: 1 },
};

// Darf die Reihe gerade erscheinen? Nach einer neuen Runde (oder einem neuen
// Kampf) erst nach der Pause - und nie mitten in eine laufende Aufdeckung,
// sonst baute render() die fliegenden Karten neu (das „Hakeln").
function zugleisteBereit(s) {
  const sig = `${s.kampfNr || 0}:${s.round}`;
  if (App._zlSig === undefined) {
    // Erster Stand nach dem Laden: Karten liegen schon - sofort zeigen.
    App._zlSig = sig;
    App._zlAb = 0;
  } else if (sig !== App._zlSig) {
    App._zlSig = sig;
    App._zlAb = Date.now() + ZL_PAUSE;
    clearTimeout(App._zlTimer);
    App._zlTimer = setTimeout(zugleisteNachholen, ZL_PAUSE + 30);
  }
  return Date.now() >= (App._zlAb || 0);
}
function zugleisteNachholen() {
  const rest = (App.revealLockUntil || 0) - Date.now();
  if (rest > 0) { App._zlTimer = setTimeout(zugleisteNachholen, rest + 40); return; }
  render();
}

// Einträge in Kampf-Reihenfolge; Statisten mit gemeinsamer Gruppenkarte
// (optional) sind EIN Eintrag „Pirat ×4", wie in der Liste.
function zugleisteEintraege(s) {
  const da = s.combatants.filter((c) => !c.benched && c.card);
  const erledigt = new Set();
  const aus = [];
  da.forEach((c) => {
    if (erledigt.has(c.id)) return;
    const gruppe = kartenGruppeVon(c);
    gruppe.forEach((x) => erledigt.add(x.id));
    aus.push({ c, gruppe });
  });
  return aus;
}

function zugleisteKarte(c, offen) {
  const svg = offen ? Cards.renderCardSVG(c.card, c.image || null) : Cards.renderBackSVG(c.image || null, c.rueckseite || null);
  return `<div class="zl-karte">${svg}</div>`;
}

// Name passend machen statt abschneiden: zu breit → bei mehrteiligen Namen nur
// der Rufname („Razgar von Jendrichingen" → „Razgar"), dann leicht schmaler
// stauchen (bis 70 %). Erst was dann noch nicht passt, endet auf „…". Gemessen
// per Canvas - kein Layout-Lesen bei jedem Zeichnen.
const ZL_PLATZ = { sl: [72, 96], handy: [40, 56] };
let zlMessCanvas = null;
function zlTextBreite(text, px, fett) {
  zlMessCanvas = zlMessCanvas || document.createElement("canvas");
  const ctx = zlMessCanvas.getContext("2d");
  ctx.font = `${fett ? 700 : 600} ${px}px "EB Garamond", Georgia, serif`;
  return ctx.measureText(text).width;
}
function zlNamePasst(text, handy, aktiv) {
  const platz = ZL_PLATZ[handy ? "handy" : "sl"][aktiv ? 1 : 0];
  const px = handy ? 10.5 : 12.5;
  let t = String(text || "").trim();
  let breit = zlTextBreite(t, px, aktiv);
  if (breit > platz && /\s/.test(t)) {
    t = t.split(/\s+/)[0];
    breit = zlTextBreite(t, px, aktiv);
  }
  if (breit <= platz) return esc(t);
  const f = Math.max(0.7, platz / breit);
  const rand = ((breit * (1 - f)) / 2).toFixed(1);
  return `<span class="zl-nt" style="transform:scaleX(${f.toFixed(3)});margin-inline:-${rand}px">${esc(t)}</span>`;
}

// Inhalt der Reihe. handy: nur tischweit aufgedeckte Karten in Reihenfolge,
// noch verdeckte (fremde Spieler) als Rückseiten hinten dran - die verraten
// sonst die Reihenfolge. Name „Du" statt des eigenen.
function zugleisteReihe(s, handy) {
  const mass = ZL_MASS[handy ? "handy" : "sl"];
  const ich = handy ? App.myPlayerId : null;
  let eintraege = zugleisteEintraege(s);
  let verdeckt = [];
  if (handy) {
    verdeckt = eintraege.filter((e) => !e.c.revealed && e.c.playerId !== ich);
    eintraege = eintraege.filter((e) => e.c.revealed || e.c.playerId === ich);
  }
  const jetzt = eintraege.findIndex((e) => e.gruppe.some((x) => x.id === s.activeId));
  // Name + Nummer: „Wolkenpirat 3" wird Name „Wolkenpirat" plus Messing-Marke
  // „3" an der Karte. Vorher stand viermal „Wolkenpira…" in der Leiste - man
  // sah nicht, WELCHER Pirat dran ist (Vorschlag Nachtlauf 1, 14.12.2026).
  const nummer = (e) => {
    if (e.gruppe.length > 1 || (handy && (e.c.anon || e.c.playerId === ich))) return null;
    const m = /^(.*?)\s+(\d+)$/.exec(String(e.c.name || "").trim());
    return m && m[1] ? { text: m[1], nr: m[2] } : null;
  };
  const name = (e, aktiv) => {
    if (handy && e.c.playerId === ich) return "Du";
    const nn = nummer(e);
    const n = nn ? nn.text : e.gruppe.length > 1 ? `${grundname(e.c.name)} ×${e.gruppe.length}` : e.c.name;
    if (handy && e.c.anon) return `<span class="verdeckt">${esc(n)}</span>`;
    return zlNamePasst(n, handy, aktiv);
  };
  const marke = (e) => { const nn = nummer(e); return nn ? `<span class="zl-nr">${esc(nn.nr)}</span>` : ""; };
  const seite = (c) => (c.kind === "npc" ? (c.ally ? "freund" : "feind") : "");
  const teile = eintraege.map((e, j) => {
    const raus = e.gruppe.every((x) => (x.status || {}).out);
    const cls = ["zl-z", seite(e.c), handy && e.c.playerId === ich ? "du" : "",
      jetzt >= 0 && j < jetzt ? "vorbei" : j === jetzt ? "jetzt" : "", raus ? "raus" : ""].filter(Boolean).join(" ");
    return `<div class="${cls}" data-rkey="zl:${esc(e.c.id)}" title="${esc(e.gruppe.length > 1 ? grundname(e.c.name) : (handy && e.c.anon ? "" : e.c.name))}">
      ${zugleisteKarte(e.c, true)}${marke(e)}<span class="zl-name">${name(e, j === jetzt)}</span></div>`;
  });
  verdeckt.forEach((e) => {
    teile.push(`<div class="zl-z spaeter" data-rkey="zl:${esc(e.c.id)}">${zugleisteKarte(e.c, false)}<span class="zl-name">${zlNamePasst(e.c.name, handy, false)}</span></div>`);
  });
  // SL: hinter einem Trenner die nächste Runde angedeutet (verdeckt) - die
  // Reihe läuft nicht ins Leere, und man sieht, dass danach neu gezogen wird.
  if (!handy && eintraege.length) {
    teile.push(`<div class="zl-trenner" data-rkey="zl:trenner"><i></i><b title="Runde ${s.round + 1}">${typeof roemisch === "function" ? roemisch(s.round + 1) : s.round + 1}</b><i></i></div>`);
    eintraege.slice(0, 4).forEach((e) => {
      teile.push(`<div class="zl-z spaeter ${seite(e.c)}" data-rkey="zl:n:${esc(e.c.id)}">${zugleisteKarte(e.c, false)}${marke(e)}<span class="zl-name">${name(e, false)}</span></div>`);
    });
  }
  // Die Reihe rutscht so, dass vor dem Aktiven höchstens ein paar Vorbei-
  // Karten stehen. Per transform - das läuft am Handy ohne Neu-Layout.
  const schieb = Math.max(0, jetzt - mass.vorher) * (mass.breit + mass.gap);
  return `<div class="zl-spur" style="transform:translateX(-${schieb}px)">${teile.join("")}</div>`;
}

// SL: Leiste unter dem Kopf. Platz steht, solange Figuren mit Karte im Kampf
// sind; während des Austeilens ist die Reihe nur unsichtbar (blendet weich
// aus und wieder ein), das Runden-Siegel bleibt.
function zugleisteSlHtml() {
  const s = App.state;
  if (!s) return "";
  // Immer mitzählen, auch ohne Leiste: sonst galt der erste Stand MIT Karten
  // als „gerade geladen" und die Reihe stand schon während des Austeilens da.
  const bereit = zugleisteBereit(s);
  if (!s.round || s.heilrunde || !s.combatants.some((c) => !c.benched && c.card)) return "";
  // Schlank nur beim ersten Austeilen des Kampfes (Runde 1); ab Runde 2 bleibt
  // die Leiste voll hoch, sonst sprängen Panels jede Runde zweimal (Kalles
  // Regel: nichts darf geschoben werden).
  return `<div class="zugleiste zl-sl${!bereit && s.round <= 1 ? " zl-schlank" : ""}" id="zugleiste">
    <div class="zl-runde"><small>Runde</small><b>${s.round}</b></div>
    <div class="zl-fenster${bereit ? "" : " zl-warten"}">${zugleisteReihe(s, false)}</div>
  </div>`;
}

// Handy: ersetzt im ⚔ Kampf-Reiter die Zeile „… ist dran". Bis die eigene
// Karte offen ist (sonst verriete die Reihe die Plätze, siehe Reihenfolge-
// Sperre in spieler.js) und während des Austeilens steht dort der Text wie
// bisher - in derselben Höhe, damit beim Aufdecken nichts rückt.
// Schlank ist die Leiste nur vor der ERSTEN offenen Karte des Kampfes; danach
// bleibt sie bis Kampfende voll hoch, sonst sprang sie je Runde (Text beim
// Austeilen schlank, nach dem Aufdecken wieder voll; Kalle: nichts schieben).
let zlHandyHatteReihe = false;
function zugleisteHandyHtml(s, mine, text, gleich, countdown) {
  const bereit = zugleisteBereit(s) && !!mine.revealed;   // mitgezählt wird in spieler.js (immer)
  if (!s.round) zlHandyHatteReihe = false;
  else if (bereit) zlHandyHatteReihe = true;
  return `<div class="zugleiste zl-handy${gleich && !bereit ? " gleich" : ""}${countdown ? " mit-cd" : ""}${!bereit && !countdown && !zlHandyHatteReihe ? " schlank" : ""}" id="zugleiste">
    <div class="zl-text${bereit ? " weg" : ""}">${text || "&nbsp;"}</div>
    <div class="zl-fenster${bereit ? "" : " zl-warten"}">${bereit ? zugleisteReihe(s, true) : ""}</div>
    ${countdown ? `<div class="zl-cd">${countdown}</div>` : ""}
  </div>`;
}
