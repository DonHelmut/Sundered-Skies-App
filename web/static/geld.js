// 💰 Geld: Börse je Charakter + 👥 Gruppenkasse (Kalle, 18.11.2026, Variante B
// „eigener Reiter Geld"). Mockups: Projektordner screenshots/geld/B-runde3/.
//
// Währung im Himmel nach der Barriere, wie Bargeld in drei Sorten:
//   Fater  – schwarzer Seelenstein, unheimlich viel wert („eine Milliarde")
//   Lose   – Scheine mit festem Wert (1/2 … 1/100.000 Fater). Man BEZAHLT
//            damit. Kein Glücksspiel (der erste Entwurf hatte „Einlösen –
//            Gewinn/Niete", Kalle: „das ist kein Gamble").
//   Geld   – Stufen je 100 (Kalle 28.11.2026): Funken, Splitter, Dreher,
//            Schicksal. JEDE STUFE FÜR SICH (Kalle, gleicher Tag: „Splitter
//            werden nicht automatisch zu Funken … aber man kann es so
//            umrechnen") - die erste Fassung führte einen Betrag in Funken und
//            gab Wechselgeld von selbst. Jetzt: ⇄ Wechseln auf Wunsch, beim
//            Bezahlen als Angebot, wenn eine Stufe nicht reicht (W-A), und als
//            eigene Wechselstube im Blatt (W-B), screenshots/geld-moment-2026-11-28/.
//   Lose können auch auf eine Stufe lauten („1/10 Dreher"), Schlüssel
//   „10@dreher". Fater und Lose werden nie umgerechnet - Sammelstücke.
//
// Eingabe ohne Tastatur, wo es geht (Bedienbarkeit zuerst): Münzen über einen
// eigenen Zahlenblock (die Handy-Tastatur schob sonst das Blatt hoch), Lose
// werden nur angetippt, nie als Bruch getippt, Fater mit − / +.
// Wörter (Kalle: „Bekommen" klang falsch): Börse „Bezahlen", Gruppenkasse
// „Herausnehmen / Einlegen", SL „Abziehen / Geben".
// Neues Geld kommt NUR vom SL. Die Börse hatte anfangs „Einstecken" (+ aus dem
// Nichts); Kalle 20.11.2026: „Spieler können sich selber Geld geben – macht
// keinen Sinn." Spieler bewegen nur, was schon da ist (der Server prüft das
// auch, Game.geld_spieler).

const LOS_WERTE = [2, 5, 10, 100, 1000, 10000, 100000];
const GELD_STEINTEXT = "Seelenstein – ändert ein Schicksal";
// [Schlüssel, Name, Wert in Funken] - klein nach groß.
const GELD_STUFEN = [["funken", "Funken", 1], ["splitter", "Splitter", 100], ["dreher", "Dreher", 1e4], ["schicksal", "Schicksal", 1e6]];
const LOS_STUFEN = [["fater", "Fater"], ["schicksal", "Schicksal"], ["dreher", "Dreher"], ["splitter", "Splitter"]];
const LOS_WERT = { fater: 1e8, schicksal: 1e6, dreher: 1e4, splitter: 100 };

App.geld = { konto: "ich", blatt: null, vlOffen: new Set(), stufe: "funken", losStufe: "fater" };

function nennerText(n) { return n >= 1000 ? Number(n).toLocaleString("de-DE") : String(n); }
function stufeName(st) { return (GELD_STUFEN.find((x) => x[0] === st) || LOS_STUFEN.find((x) => x[0] === st) || ["", ""])[1]; }
// Betrag in Funken -> [[stufe, anzahl]], große Stufe zuerst, nur was da ist.
function geldZerlegen(f) {
  let rest = Math.max(0, Math.floor(f || 0));
  const aus = [];
  for (const [st, , w] of [...GELD_STUFEN].reverse()) {
    const n = Math.floor(rest / w);
    rest -= n * w;
    if (n) aus.push([st, n]);
  }
  return aus;
}
// Stand je Stufe: [[stufe, anzahl]], größte zuerst, nur was da ist.
function geldStufen(stand) {
  return [...GELD_STUFEN].reverse().map(([st]) => [st, (stand && stand[st]) || 0]).filter(([, n]) => n);
}
// Alles in Funken umgerechnet - NUR für die Optik (welche Münzen im Stapel).
function geldWert(stand) { return GELD_STUFEN.reduce((s, [st, , w]) => s + ((stand && stand[st]) || 0) * w, 0); }
function geldTextStand(stand) {
  const z = geldStufen(stand);
  return z.length ? z.map(([st, n]) => `${n.toLocaleString("de-DE")} ${stufeName(st)}`).join(" · ") : "0 Funken";
}
function geldSymboleStand(stand, px = 16) {
  const z = geldStufen(stand);
  return (z.length ? z : [["funken", 0]]).map(([st, n]) => `<span class="g-st">${n.toLocaleString("de-DE")}${stufeSvg(st, px)}</span>`).join("");
}
const istStufe = (art) => GELD_STUFEN.some(([st]) => st === art);
// Mit Symbolen: „2 ◎ 14 ◆" (Verlauf, SL-Liste).
function geldSymbole(f, px = 16) {
  const z = geldZerlegen(f);
  return (z.length ? z : [["funken", 0]]).map(([st, n]) => `<span class="g-st">${n.toLocaleString("de-DE")}${stufeSvg(st, px)}</span>`).join("");
}
// Los-Schlüssel: „1000" = 1/1.000 Fater, „10@dreher" = 1/10 Dreher.
function losTeile(k) { const [n, st] = String(k).split("@"); return { nenner: Number(n), stufe: st || "fater" }; }
function losKey(nenner, stufe) { return stufe && stufe !== "fater" ? `${nenner}@${stufe}` : String(nenner); }
function losWert(k) { const { nenner, stufe } = losTeile(k); return (LOS_WERT[stufe] || 1e8) / (nenner || 1); }
function losName(k) { const { nenner, stufe } = losTeile(k); return `${nenner === 2 ? "½" : `1/${nennerText(nenner)}`} ${stufeName(stufe)}`; }

// --- Symbole (SVG) -------------------------------------------------------------
// Die Verläufe liegen EINMAL im Dokument (geldDefs) statt in jedem Symbol:
// gleiche IDs bei jedem Neuzeichnen, sonst wäre jedes HTML anders und der
// DOM-Abgleich müsste jedes Mal alles neu bauen.
(function geldDefs() {
  const svg = `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
    <radialGradient id="gf-schein" cx="50%" cy="60%" r="50%"><stop offset="0" stop-color="#a99cff" stop-opacity=".5"/><stop offset=".6" stop-color="#6a58c8" stop-opacity=".14"/><stop offset="1" stop-color="#6a58c8" stop-opacity="0"/></radialGradient>
    <radialGradient id="gf-stein" cx="38%" cy="32%" r="72%"><stop offset="0" stop-color="#5d576f"/><stop offset=".3" stop-color="#25212f"/><stop offset=".72" stop-color="#0b0a10"/><stop offset="1" stop-color="#020203"/></radialGradient>
    <linearGradient id="gf-rauch" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#8d889c" stop-opacity=".75"/><stop offset=".6" stop-color="#8d889c" stop-opacity=".3"/><stop offset="1" stop-color="#8d889c" stop-opacity="0"/></linearGradient>
    <filter id="gf-weich" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.2"/></filter>
    <filter id="gf-glut" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.1"/></filter>
    <clipPath id="gf-form"><path d="M31 18c11-1 19 8 19 20 0 11-8 19-18 19-11 0-19-7-18-19 1-11 7-19 17-20z"/></clipPath>
    <radialGradient id="gm-bronze" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#f6dcb6"/><stop offset=".35" stop-color="#c88c55"/><stop offset=".8" stop-color="#7d4d24"/><stop offset="1" stop-color="#5b3616"/></radialGradient>
    <radialGradient id="gm-funken" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#ffd27a"/><stop offset=".45" stop-color="#e0781c"/><stop offset="1" stop-color="#8a3a06"/></radialGradient>
    <radialGradient id="gm-splitter" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#d8f0ff"/><stop offset=".45" stop-color="#6fa8d6"/><stop offset="1" stop-color="#2b5a86"/></radialGradient>
    <radialGradient id="gm-schicksal" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#ffffff"/><stop offset=".45" stop-color="#c9ccd6"/><stop offset="1" stop-color="#6c7080"/></radialGradient>
  </defs></svg>`;
  const setzen = () => document.body.insertAdjacentHTML("afterbegin", svg);
  if (document.body) setzen(); else document.addEventListener("DOMContentLoaded", setzen);
})();

// Fater nach Kalles Bild: schwarzer Glanzstein, Rauch, violett glühende Adern,
// Lichtfunke. Klein (< 30 px) ohne Rauch und Schein - sonst nur Matsch.
// Der Rauch „atmet" über opacity/transform (kein animierter filter, s. CLAUDE.md).
function faterSvg(px) {
  const klein = px < 30;
  return `<svg class="g-fater" width="${px}" height="${px}" viewBox="0 0 64 64" aria-hidden="true">
${klein ? "" : `<circle cx="32" cy="40" r="27" fill="url(#gf-schein)"/>
<g class="g-rauch" filter="url(#gf-weich)" fill="none" stroke="url(#gf-rauch)" stroke-linecap="round">
<path d="M22 26c-6-4-2-9-6-13s1-8-2-12" stroke-width="4"/><path d="M41 23c5-4 1-8 5-12s-1-7 2-10" stroke-width="3.5"/><path d="M31 19c-3-5 3-7 0-12" stroke-width="3"/></g>`}
<path d="M31 18c11-1 19 8 19 20 0 11-8 19-18 19-11 0-19-7-18-19 1-11 7-19 17-20z" fill="url(#gf-stein)"/>
<g clip-path="url(#gf-form)" fill="none" stroke-linecap="round">
<g stroke="#9d8cff" stroke-width="2.4" opacity=".55" filter="url(#gf-glut)"><path d="M18 42c5-5 9-1 14-6s8-3 11-1"/><path d="M23 50c5-3 9 1 14-4"/></g>
<g stroke="#d6ceff" stroke-width=".8" opacity=".75"><path d="M18 42c5-5 9-1 14-6s8-3 11-1"/><path d="M23 50c5-3 9 1 14-4"/><path d="M39 26c-3 3-1 6-5 8"/></g></g>
<ellipse cx="25" cy="27" rx="6.5" ry="3.4" fill="#fff" opacity=".42" transform="rotate(-30 25 27)" filter="url(#gf-glut)"/>
<g transform="translate(25.5 26.5)"><circle r="${klein ? 4 : 6}" fill="#eef0ff" opacity=".5" filter="url(#gf-glut)"/>
<path d="M0-9 1-1 9 0 1 1 0 9-1 1-9 0-1-1z" fill="#fff" transform="scale(${klein ? 0.75 : 1})"/></g></svg>`;
}
// Je Stufe eine eigene Münze (Farbe + Zeichen), damit man sie ohne Lesen
// auseinanderhält: Funken glühend mit Stern, Splitter bläulicher Kristall,
// Dreher Bronze mit Raute, Schicksal Silber mit Auge.
function stufeSvg(st, px, stil = "") {
  const innen = st === "funken" ? `<path d="M16 6l2.4 7.6L26 16l-7.6 2.4L16 26l-2.4-7.6L6 16l7.6-2.4z" fill="#fff6d8" opacity=".9"/>`
    : st === "splitter" ? `<path d="M16 6l6 8-6 12-6-12z" fill="#eaf7ff" opacity=".75"/><path d="M16 6l6 8h-12z" fill="#fff" opacity=".5"/>`
    : st === "dreher" ? `<rect x="12.5" y="12.5" width="7" height="7" fill="#3a220c" opacity=".7" transform="rotate(45 16 16)"/>`
    : `<circle cx="16" cy="16" r="5" fill="none" stroke="#555a68" stroke-width="1.4"/><circle cx="16" cy="16" r="1.8" fill="#555a68"/>`;
  const rand = { funken: "#8a3a06", splitter: "#2b5a86", schicksal: "#6c7080" }[st] || "#5e3a18";
  const farbe = st === "dreher" ? "gm-bronze" : `gm-${st}`;
  return `<svg class="g-muenze g-${st}" width="${px}" height="${px}" viewBox="0 0 32 32" aria-hidden="true"${stil ? ` style="${stil}"` : ""}>
<circle cx="16" cy="17" r="13.5" fill="#000" opacity=".25"/><circle cx="16" cy="16" r="13.5" fill="url(#${farbe})"/>
<circle cx="16" cy="16" r="10.5" fill="none" stroke="${rand}" stroke-opacity=".5"/>${innen}</svg>`;
}
// Stapel fürs Geld: die Stufen, die man hat (höchstens drei, große vorn).
function muenzStapel(px = 34, stand = null) {
  const da = geldStufen(stand).map(([st]) => st).slice(0, 3).reverse();
  const st = da.length ? da : ["splitter", "dreher", "schicksal"];
  return `<span class="g-stapel">${st.map((x, i) => stufeSvg(x, px, `left:${4 + i * 7}px;top:${18 - i * 8}px`)).join("")}</span>`;
}
// Los = Schein auf Pergament mit Goldrand, Wert als Bruch. Lautet er auf eine
// Stufe statt auf einen Fater, steht deren Münze klein im Schein.
function losHtml(k, klasse = "", extra = "") {
  const { nenner, stufe } = losTeile(k);
  const px = /klein/.test(klasse) ? 10 : /gross/.test(klasse) ? 16 : 12;
  return `<span class="g-los${klasse ? " " + klasse : ""}${stufe !== "fater" ? ` st-${stufe}` : ""}"${extra}><sup>1</sup><i>⁄</i><sub>${nennerText(nenner)}</sub>${stufe !== "fater" ? stufeSvg(stufe, px, "margin-left:3px") : ""}</span>`;
}
function losFacher(werte) {
  // Keine Lose: ein leerer Schein (ohne Wert - ein „1/1.000" sah aus, als läge eins da).
  if (!werte.length) return `<span class="g-facher leer"><span class="g-los blanko"></span></span>`;
  const w = werte.slice(0, 3);
  const mitte = (w.length - 1) / 2;
  return `<span class="g-facher">${w.map((n, i) =>
    losHtml(n, "", ` style="transform:rotate(${(i - mitte) * 14}deg) translateX(${(i - mitte) * 6}px)"`)).join("")}</span>`;
}

// --- Daten -----------------------------------------------------------------------
function geldLeer() { return { stand: { fater: 0, lose: {}, funken: 0, splitter: 0, dreher: 0, schicksal: 0 }, verlauf: [] }; }
function geldKonto(konto) {
  const s = App.state || {};
  if (konto === "gruppe") return s.gruppenkasse || geldLeer();
  if (konto === "ich") return s.meinGeld || geldLeer();
  return (s.geldAlle && s.geldAlle[konto]) || geldLeer();   // SL: Charakter-ID
}
function loseListe(stand) {   // [[schlüssel, anzahl]] - wertvollste zuerst
  return Object.entries(stand.lose || {}).filter(([k, v]) => losTeile(k).nenner && v).sort((a, b) => losWert(b[0]) - losWert(a[0]));
}
function geldBestand(stand, art, los) {
  return art === "los" ? (stand.lose || {})[String(los)] || 0 : stand[art] || 0;
}
function loseZusammen(stand) { return loseListe(stand).reduce((s, [, n]) => s + n, 0); }
function loseKurz(stand) {
  const l = loseListe(stand);
  if (!l.length) return "Noch keine Lose";
  return l.map(([k, n]) => `${n > 1 ? `${n}× ` : ""}${losName(k)}`).join(" · ");
}
function geldMenge(e) {   // „+2 [Los]", „−5 [Dreher]"
  const z = e.n > 0 ? "+" : "−";
  const n = Math.abs(e.n);
  if (e.art === "muenzen") return `<span class="g-menge ${e.n > 0 ? "plus" : "minus"}">${z}${geldSymbole(n)}</span>`;   // alte Buchung in Funken
  if (e.art === "wechsel") return `<span class="g-menge wechsel">${n.toLocaleString("de-DE")}${stufeSvg(e.aus, 16)}<i>→</i>${(e.bekommen || 0).toLocaleString("de-DE")}${stufeSvg(e.nach, 16)}</span>`;
  if (istStufe(e.art)) return `<span class="g-menge ${e.n > 0 ? "plus" : "minus"}">${z}${n.toLocaleString("de-DE")} ${stufeSvg(e.art, 18)}</span>`;
  const sym = e.art === "fater" ? faterSvg(18) : losHtml(losKey(e.nenner, e.stufe), "klein");
  return `<span class="g-menge ${e.n > 0 ? "plus" : "minus"}">${z}${e.art === "los" && n === 1 ? "" : n}${e.art === "los" && n > 1 ? "×" : ""} ${sym}</span>`;
}
function geldZeit(ts) {
  if (!ts) return "";
  const d = new Date(ts), h = new Date();
  const uhr = d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
  const tage = Math.round((new Date(h.toDateString()) - new Date(d.toDateString())) / 864e5);
  return tage === 0 ? `heute ${uhr}` : tage === 1 ? `gestern ${uhr}` : d.toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit" });
}
// Eingeklappt nur die letzten 3 (Kalle 22.11.2026: „Verlauf wird zu lang").
// Der Schalter sitzt in der Überschrift ÜBER der Liste (Kalles Wahl A): beim
// Aufklappen wächst die Liste nach unten, der Schalter bleibt unter dem Finger.
// key: welches Konto (Handy „ich"/„gruppe", SL „sl-<id>"), offen gilt je Konto.
const GELD_VL_KURZ = 3;
function geldVlKnopf(liste, key) {
  const n = (liste || []).length;
  if (n <= GELD_VL_KURZ) return "";
  const offen = App.geld.vlOffen.has(key);
  return `<button type="button" class="g-vl-knopf" data-act="geld-vl" data-k="${esc(key)}" aria-expanded="${offen}">${offen ? "Weniger ▴" : `Alle ${n} ▾`}</button>`;
}
function geldVerlaufHtml(liste, mitWem, key) {
  const alle = [...(liste || [])].reverse();
  if (!alle.length) return `<div class="g-leer">Noch keine Buchung.</div>`;
  const zeilen = App.geld.vlOffen.has(key) ? alle : alle.slice(0, GELD_VL_KURZ);
  return `<ul class="g-verlauf">${zeilen.map((e) => {
    const text = e.wofuer || (e.n > 0 ? "Eingesteckt" : "Bezahlt");
    const wer = e.vonId === "sl" ? "SL" : zoneInitials(e.von || "?");
    return `<li><span class="g-ini">${esc(wer)}</span><span class="g-vt">${esc(text)}<small>${mitWem && e.von ? `${esc(e.von)} · ` : ""}${geldZeit(e.ts)}</small></span>${geldMenge(e)}</li>`;
  }).join("")}</ul>`;
}

// --- Handy: Reiter „Geld" ---------------------------------------------------------
function geldReiterLabel() { return `${faterSvg(18)} Geld`; }

function geldTruheHtml(stand, act, ziel, kasse = false) {
  const zeile = (art, bild, zahl, name, unter) => `<button type="button" class="g-zeile" data-act="${act}" data-art="${art}"${ziel ? ` data-ziel="${esc(ziel)}"` : ""}>
      <span class="g-bild${Number(String(zahl).replace(/\D/g, "")) ? "" : " null"}">${bild}</span><span class="g-txt"><b>${rollZahl(`g-${act}-${ziel || App.geld.konto || "ich"}-${art}`, zahl)}<em>${esc(name)}</em></b><small>${esc(unter)}</small></span><span class="g-pf" aria-hidden="true">›</span></button>`;
  const lose = loseListe(stand);
  const zahl = loseZusammen(stand);
  // Gruppenkasse sichtbar anders (Bedienbarkeit 25.11.2026): Börse und Kasse
  // sahen gleich aus - man verwechselte leicht, wessen Geld man ausgibt.
  return `<div class="g-truhe${kasse ? " g-kasse" : ""}">
    ${kasse ? `<div class="g-kasse-kopf">👥 Gruppenkasse · gehört allen</div>` : ""}
    ${zeile("fater", faterSvg(62), stand.fater || 0, "Fater", GELD_STEINTEXT)}
    ${zeile("los", losFacher(lose.map(([k]) => k)), zahl, zahl === 1 ? "Los" : "Lose", loseKurz(stand))}
    <button type="button" class="g-zeile g-geld" data-act="${act}" data-art="muenzen"${ziel ? ` data-ziel="${esc(ziel)}"` : ""}>
      <span class="g-bild${geldWert(stand) ? "" : " null"}">${muenzStapel(34, stand)}</span><span class="g-txt"><span class="g-geld-chips">${geldChips(stand)}</span></span><span class="g-pf" aria-hidden="true">›</span></button>
    ${act === "geld-auf" && geldStufen(stand).length ? `<button type="button" class="g-wechsel-link" data-act="geld-wechsel-auf">⇄ Wechseln</button>` : ""}
  </div>`;
}

// „2 ◎ Schicksal  14 ◆ Dreher …" - nur die Stufen, die man hat.
function geldChips(stand) {
  const z = geldStufen(stand);
  return (z.length ? z : [["funken", 0]]).map(([st, n]) =>
    `<span>${stufeSvg(st, 22)}<b>${rollZahl(`gc-${App.geld.konto}-${st}`, n.toLocaleString("de-DE"))}</b> ${stufeName(st)}</span>`).join("");
}

function geldSeiteHtml() {
  if (!App.state.meinGeld) {
    return `<div class="panel"><div class="muted">Erst einem Charakter beitreten – die Börse gehört zum Charakter.</div></div>`;
  }
  const konto = App.geld.konto === "gruppe" ? "gruppe" : "ich";
  const k = geldKonto(konto);
  return `<div class="g-seite">
    <div class="g-seg" role="tablist">
      <button type="button" class="${konto === "ich" ? "on" : ""}" data-act="geld-konto" data-k="ich" role="tab" aria-selected="${konto === "ich"}">Meine Börse</button>
      <button type="button" class="${konto === "gruppe" ? "on" : ""}" data-act="geld-konto" data-k="gruppe" role="tab" aria-selected="${konto === "gruppe"}">👥 Gruppenkasse</button>
    </div>
    ${geldTruheHtml(k.stand, "geld-auf", undefined, konto === "gruppe")}
    <div class="g-ueber">Verlauf${geldVlKnopf(k.verlauf, konto)}</div>
    ${geldVerlaufHtml(k.verlauf, konto === "gruppe", konto)}
  </div>`;
}

// --- Blatt (Handy + SL) -------------------------------------------------------------
// App.geld.blatt = { art, betrag, anzahl, nenner, quelle, wofuer }
//   quelle beim Los: "eigen" (aus der Börse/Kasse), "neu" (Wert aus dem Raster,
//   nur SL), "kasse" (Spieler, Gruppenkasse: Los in der Kasse)
// SL: zusätzlich ziele (Set aus Charakter-IDs / "gruppe").
function geldBlattAuf(art, ziel, modus) {
  App.geld.blatt = { art, betrag: "", anzahl: 1, nenner: null, quelle: null, wofuer: "", modus: modus || "" };
  if (modus === "wechseln") wechselVorschlag(App.geld.blatt);
  if (App.role === "gm") App.geld.blatt.ziele = new Set(ziel ? [ziel] : []);
  render();
}
function geldBlattZu() { App.geld.blatt = null; render(); }

function geldMenge2(b) {   // ausgewählte Menge (Geld: Anzahl der gewählten Stufe)
  if (b.art === "muenzen") return parseInt(b.betrag, 10) || 0;
  return b.anzahl || 0;
}
// Welche Sorte bucht das Blatt? Geld = die gewählte Stufe.
const blattArt = (b) => (b.art === "muenzen" ? App.geld.stufe : b.art);
function blattKonto() { return App.geld.konto === "gruppe" ? "gruppe" : "ich"; }

// --- Wechseln (auf Wunsch) ---------------------------------------------------------
// anzahl zählt die GRÖSSERE Stufe (1 Schicksal ↔ 100 Dreher), wie der Server.
const stufeNr = (st) => GELD_STUFEN.findIndex(([x]) => x === st);
function wechselRechnung(von, nach, anzahl) {
  const f = 100 ** Math.abs(stufeNr(von) - stufeNr(nach));
  return stufeNr(von) > stufeNr(nach) ? { gib: anzahl, bekomm: anzahl * f } : { gib: anzahl * f, bekomm: anzahl };
}
function wechselMax(stand, von, nach) {
  const f = 100 ** Math.abs(stufeNr(von) - stufeNr(nach));
  const da = stand[von] || 0;
  return stufeNr(von) > stufeNr(nach) ? da : Math.floor(da / f);
}
// Fehlt beim Bezahlen etwas von der gewählten Stufe: was wäre der kleinste
// Wechsel, der reicht? Erst die nächstgrößere Stufe, die man hat; sonst aus
// kleinerem Geld hochwechseln, wenn das genug ist.
function wechselAngebot(stand, ziel, n) {
  const fehlt = n - (stand[ziel] || 0);
  if (fehlt <= 0) return null;
  const nr = stufeNr(ziel);
  for (let i = nr + 1; i < GELD_STUFEN.length; i++) {
    const von = GELD_STUFEN[i][0], f = 100 ** (i - nr);
    if (stand[von]) return { von, nach: ziel, anzahl: Math.min(stand[von], Math.ceil(fehlt / f)) };
  }
  for (let i = nr - 1; i >= 0; i--) {
    const von = GELD_STUFEN[i][0], f = 100 ** (nr - i);
    if ((stand[von] || 0) >= fehlt * f) return { von, nach: ziel, anzahl: fehlt };
  }
  return null;
}
function wechselVorschlag(b) {
  const st = geldKonto(blattKonto()).stand;
  const da = geldStufen(st);
  b.wVon = da.length ? da[0][0] : "schicksal";
  b.wNach = GELD_STUFEN[Math.max(0, stufeNr(b.wVon) - 1)][0];
  if (b.wNach === b.wVon) b.wNach = "splitter";
  b.anzahl = 1;
}
function wechselHtml(st) {
  const b = App.geld.blatt;
  const { gib, bekomm } = wechselRechnung(b.wVon, b.wNach, b.anzahl);
  const karte = (titel, stufe, zahl, unter) => `<div class="g-wkarte"><small>${titel}</small>${stufeSvg(stufe, 46)}<b>${zahl.toLocaleString("de-DE")}</b><em>${stufeName(stufe)}</em><span class="g-what">${unter}</span></div>`;
  const chips = (rolle, aktiv, ohne) => `<div class="g-wchips"><small>${rolle === "von" ? "Gebe" : "Bekomme"}</small>${[...GELD_STUFEN].reverse().filter(([x]) => x !== ohne).map(([x, nm]) =>
    `<button type="button" class="${x === aktiv ? "on" : ""}" data-act="geld-w-${rolle}" data-st="${x}">${stufeSvg(x, 16)} ${nm}</button>`).join("")}</div>`;
  return `<div class="g-wstube">
    <div class="g-wreihe">
      ${karte("Gebe", b.wVon, gib, `hast ${(st[b.wVon] || 0).toLocaleString("de-DE")}`)}
      <button type="button" class="g-wpfeil" data-act="geld-w-tausch" aria-label="Richtung tauschen">⇄</button>
      ${karte("Bekomme", b.wNach, bekomm, `dann ${((st[b.wNach] || 0) + bekomm).toLocaleString("de-DE")}`)}
    </div>
    ${chips("von", b.wVon, null)}${chips("nach", b.wNach, b.wVon)}
    ${stepperHtml(b.anzahl)}</div>`;
}
function slZiele() {   // Wer steht in der SL-Liste? (Charaktere am Tisch, sonst alle)
  const s = App.state;
  const amTisch = new Set((s.combatants || []).filter((c) => c.characterId).map((c) => c.characterId));
  const roster = (s.roster || []).filter((r) => r && r.id);
  const da = roster.filter((r) => amTisch.has(r.id) || hatGeld(geldKonto(r.id).stand));
  return da.length ? da : roster;
}
function hatGeld(st) { return !!(st.fater || geldWert(st) || loseZusammen(st)); }

function geldBlattHtml() {
  const b = App.geld.blatt;
  if (!b || !App.state) return "";
  if (App.role !== "gm" && !App.state.meinGeld) return "";
  const sl = App.role === "gm";
  const konto = sl ? null : (App.geld.konto === "gruppe" ? "gruppe" : "ich");
  const eigen = sl ? null : geldKonto("ich").stand;
  const kasse = geldKonto("gruppe").stand;
  const hier = sl ? (b.ziele.size === 1 ? geldKonto([...b.ziele][0]).stand : null) : geldKonto(konto).stand;
  const name = b.art === "fater" ? "Fater" : b.art === "los" ? "Lose" : "Geld";
  const bild = b.art === "fater" ? faterSvg(40) : b.art === "los" ? losFacher(loseListe(hier || eigen || kasse).map(([k]) => k)) : muenzStapel(30, hier || eigen || kasse);
  const habe = (st) => b.art === "los" ? `${loseZusammen(st)} ${loseZusammen(st) === 1 ? "Los" : "Lose"}`
    : b.art === "muenzen" ? geldTextStand(st) : `${geldBestand(st, b.art).toLocaleString("de-DE")} ${name}`;
  const wechselModus = !sl && b.art === "muenzen" && b.modus === "wechseln";
  const unter = sl ? (hier ? `Hat ${habe(hier)}` : `${b.ziele.size || "Kein"} Ziel${b.ziele.size === 1 ? "" : "e"} gewählt`)
    : konto === "ich" ? `Du hast ${habe(eigen)}` : `In der Kasse: ${habe(kasse)}`;
  const n = geldMenge2(b);

  // Ziel-Chips (nur SL): Kasse, jeder Charakter, „Jeden".
  const ziele = sl ? (() => {
    const leute = slZiele();
    const chip = (id, text) => `<button type="button" class="g-chip${b.ziele.has(id) ? " on" : ""}" data-act="geld-sl-ziel" data-ziel="${esc(id)}">${text}</button>`;
    const alle = leute.length && leute.every((r) => b.ziele.has(r.id));
    return `<div class="g-chips">${chip("gruppe", "👥 Kasse")}${leute.map((r) => chip(r.id, esc(r.name))).join("")}
      <button type="button" class="g-chip jeder${alle ? " on" : ""}" data-act="geld-sl-jeden">Jeden</button></div>`;
  })() : "";

  let mitte = "";
  // Handy, Geld: oben „Bezahlen | ⇄ Wechseln" (W-B).
  const modusSeg = !sl && b.art === "muenzen" ? `<div class="g-seg g-modus">
      <button type="button" class="${wechselModus ? "" : "on"}" data-act="geld-modus" data-m="">${konto === "ich" ? "Bezahlen" : "Ein / Aus"}</button>
      <button type="button" class="${wechselModus ? "on" : ""}" data-act="geld-modus" data-m="wechseln">⇄ Wechseln</button></div>` : "";
  if (wechselModus) {
    mitte = modusSeg + wechselHtml(geldKonto(konto).stand);
  } else if (b.art === "muenzen") {
    // Erst die Stufe, dann die Zahl: „5 Dreher" statt 50.000 Funken tippen.
    // Unter jeder Stufe, wie viel davon da ist - Stufen sind getrennt.
    const stufe = App.geld.stufe;
    const da = sl ? hier : geldKonto(konto).stand;
    mitte = modusSeg + `<div class="g-seg g-stufen${da ? " mitzahl" : ""}">${GELD_STUFEN.map(([st, nm]) =>
        `<button type="button" class="${st === stufe ? "on" : ""}" data-act="geld-stufe" data-st="${st}">${stufeSvg(st, 18)} ${nm}${da ? `<span class="g-hast">${(da[st] || 0).toLocaleString("de-DE")}</span>` : ""}</button>`).join("")}</div>
      <div class="g-anzeige">${(parseInt(b.betrag, 10) || 0).toLocaleString("de-DE")}<small>${esc(stufeName(stufe))}</small></div>
      <div class="g-tasten">${["1", "2", "3", "4", "5", "6", "7", "8", "9"].map((t) => `<button type="button" data-act="geld-taste" data-t="${t}">${t}</button>`).join("")}
        <button type="button" class="leise" data-act="geld-taste" data-t="C" aria-label="Löschen">C</button>
        <button type="button" data-act="geld-taste" data-t="0">0</button>
        <button type="button" class="leise" data-act="geld-taste" data-t="⌫" aria-label="Zurück">⌫</button></div>`;
  } else if (b.art === "fater") {
    mitte = `<div class="g-buehne">${faterSvg(104)}<small>„Ein Stein, der ein Schicksal wendet.“</small></div>
      ${stepperHtml(b.anzahl)}`;
  } else {
    // Lose: antippen statt tippen.
    const ablage = (titel, hinweis, st, quelle) => {
      const l = loseListe(st);
      return `<div class="g-ueber">${titel}<i>${l.length ? hinweis : ""}</i></div>
        <div class="g-ablage">${l.length ? l.map(([k, anz]) => {
          const an = b.quelle === quelle && b.nenner === k;
          return `<button type="button" class="g-los-platz" data-act="geld-los" data-quelle="${quelle}" data-n="${k}" aria-label="Los ${esc(losName(k))}, ${anz} Stück">
            ${losHtml(k, "gross" + (an ? (quelle === "eigen" && konto === "gruppe" ? " wahl" : " weg") : ""))}
            ${an && anz > 1 ? `<span class="g-anz sel">${b.anzahl} von ${anz}</span>` : anz > 1 ? `<span class="g-anz">×${anz}</span>` : ""}</button>`;
        }).join("") : `<span class="g-ablage-leer">Keine Lose</span>`}</div>`;
    };
    // Worauf das neue Los lautet: Fater oder eine Stufe (Kalle 28.11.2026).
    const ls = App.geld.losStufe;
    const raster = (titel) => `<div class="g-ueber">${titel}<i>Wert antippen</i></div>
      <div class="g-seg g-stufen">${LOS_STUFEN.map(([st, nm]) =>
        `<button type="button" class="${st === ls ? "on" : ""}" data-act="geld-los-stufe" data-st="${st}">${st === "fater" ? faterSvg(18) : stufeSvg(st, 18)} ${nm}</button>`).join("")}</div>
      <div class="g-losraster">${LOS_WERTE.map((n) => { const k = losKey(n, ls); return `<button type="button" data-act="geld-los" data-quelle="neu" data-n="${k}" aria-label="Los ${esc(losName(k))}">${losHtml(k, "gross" + (b.quelle === "neu" && b.nenner === k ? " wahl" : ""))}</button>`; }).join("")}
        ${(() => {
          const eigenerWert = b.quelle === "neu" && b.nenner && !LOS_WERTE.some((n) => losKey(n, ls) === b.nenner);
          return `<button type="button" data-act="geld-los-anderer" aria-label="Anderer Wert">${eigenerWert ? losHtml(b.nenner, "gross wahl") : `<span class="g-los gross anderer">1⁄…</span>`}</button>`;
        })()}</div>`;
    if (sl) mitte = (hier ? ablage("Hat", "antippen zum Abziehen", hier, "eigen") : "") + raster(hier ? "Oder Wert wählen" : "Welches Los?");
    else if (konto === "ich") mitte = ablage("Deine Lose", "antippen zum Bezahlen", eigen, "eigen");
    else mitte = ablage("In der Kasse", "antippen zum Herausnehmen", kasse, "kasse") + ablage("Aus deiner Börse einlegen", "antippen", eigen, "eigen");
    if (b.nenner) mitte += stepperHtml(b.anzahl);
  }

  // Knöpfe: was geht, steht da; was nicht reicht, ist ausgegraut (mit Grund).
  const los = b.art === "los" ? losHtml(b.nenner || "2", "klein") : "";
  const reicht = (st) => !!st && n > 0 && geldBestand(st, blattArt(b), b.nenner) >= n;
  const knopf = (was, text, klasse, ok, grund) => `<button type="button" class="g-k ${klasse}" data-act="geld-buchen" data-was="${was}"${ok ? "" : ` disabled title="${esc(grund || "")}"`}>${text}</button>`;
  const mengeText = b.art === "los" ? `${n > 1 ? `${n} × ` : ""}${los}` : b.art === "muenzen" && n ? esc(`${n.toLocaleString("de-DE")} ${stufeName(App.geld.stufe)}`) : "";
  // W-A: reicht die gewählte Stufe nicht, aber anderes Geld ist da -> Wechsel anbieten.
  const angebot = !sl && b.art === "muenzen" && !wechselModus && n ? wechselAngebot(geldKonto(konto).stand, App.geld.stufe, n) : null;
  const angebotHtml = angebot ? (() => {
    const { gib, bekomm } = wechselRechnung(angebot.von, angebot.nach, angebot.anzahl);
    return `<div class="g-angebot">${stufeSvg(angebot.von, 30)}<i>→</i>${stufeSvg(angebot.nach, 30)}
      <span class="g-angebot-t"><b>${gib.toLocaleString("de-DE")} ${stufeName(angebot.von)}</b><small>in ${bekomm.toLocaleString("de-DE")} ${stufeName(angebot.nach)}</small></span>
      <button type="button" class="g-angebot-k" data-act="geld-wechseln" data-von="${angebot.von}" data-nach="${angebot.nach}" data-anzahl="${angebot.anzahl}">⇄ Wechseln</button></div>`;
  })() : "";
  const leer = !n || (b.art === "los" && !b.nenner);
  const zuwenig = (st) => leer ? "Erst Menge wählen" : "Nicht genug da";
  // Spieler ohne Bestand: sagen, woher Geld kommt, statt nur grauer Knöpfe.
  const vomSl = `<div class="g-tipp">Neues Geld gibt dir der Spielleiter.</div>`;
  let knoepfe = "";
  if (sl) {
    const ok = !leer && b.ziele.size;
    const nehmenOk = ok && [...b.ziele].every((z) => reicht(geldKonto(z).stand));
    knoepfe = `<div class="g-zwei">${knopf("nehmen", `− Abziehen ${mengeText}`, "ab", nehmenOk, "Nicht jeder hat genug")}${knopf("geben", `+ Geben ${mengeText}`, "zu", ok, "Erst Ziel und Menge wählen")}</div>`;
  } else if (wechselModus) {
    const st = geldKonto(konto).stand;
    const { gib, bekomm } = wechselRechnung(b.wVon, b.wNach, b.anzahl);
    const ok = (st[b.wVon] || 0) >= gib;
    knoepfe = `<button type="button" class="g-k zu voll" data-act="geld-wechseln" data-von="${b.wVon}" data-nach="${b.wNach}" data-anzahl="${b.anzahl}"${ok ? "" : ` disabled title="Nicht genug da"`}>⇄ ${gib.toLocaleString("de-DE")} ${esc(stufeName(b.wVon))} → ${bekomm.toLocaleString("de-DE")} ${esc(stufeName(b.wNach))}</button>`;
  } else if (konto === "ich") {
    if (b.art === "los") {
      knoepfe = b.quelle === "eigen"
        ? `${knopf("bezahlen", `− ${mengeText} bezahlen`, "ab voll", reicht(eigen), zuwenig())}
           <button type="button" class="g-leicht" data-act="geld-buchen" data-was="einlegen"${reicht(eigen) ? "" : " disabled"}>↗ Stattdessen in die Gruppenkasse legen</button>`
        : loseZusammen(eigen) ? `<div class="g-tipp">Los antippen zum Bezahlen.</div>` : vomSl;
    } else {
      knoepfe = `${geldWert(eigen) || geldBestand(eigen, blattArt(b)) ? "" : vomSl.replace("g-tipp", "g-tipp klein")}${angebotHtml}${knopf("bezahlen", `− ${mengeText ? `${mengeText} bezahlen` : "Bezahlen"}`, "ab voll", reicht(eigen), zuwenig())}
        <button type="button" class="g-leicht" data-act="geld-buchen" data-was="einlegen"${reicht(eigen) ? "" : " disabled"}>↗ In die Gruppenkasse legen</button>`;
    }
  } else if (b.art === "los") {
    knoepfe = b.quelle === "kasse"
      ? `${knopf("herausnehmen", `↙ ${mengeText} herausnehmen`, "zu voll", reicht(kasse), zuwenig())}
         <button type="button" class="g-leicht" data-act="geld-buchen" data-was="kasse_bezahlen"${reicht(kasse) ? "" : " disabled"}>− Direkt aus der Kasse bezahlen</button>`
      : b.quelle === "eigen" ? knopf("einlegen", `↗ ${mengeText} einlegen`, "zu voll", reicht(eigen), zuwenig())
      : `<div class="g-tipp">Los antippen – aus der Kasse zum Herausnehmen, aus deiner Börse zum Einlegen.</div>`;
  } else {
    knoepfe = `${angebotHtml}<div class="g-zwei">${knopf("herausnehmen", "↙ Herausnehmen", "ab", reicht(kasse), zuwenig())}${knopf("einlegen", "↗ Einlegen", "zu", reicht(eigen), leer ? zuwenig() : "Du hast nicht genug")}</div>
      <button type="button" class="g-leicht" data-act="geld-buchen" data-was="kasse_bezahlen"${reicht(kasse) ? "" : " disabled"}>− Direkt aus der Kasse bezahlen</button>`;
  }

  const titel = sl ? `${name} · ${b.ziele.size === 1 ? esc(zielName([...b.ziele][0])) : "Geben oder abziehen"}`
    : wechselModus ? (konto === "gruppe" ? "👥 Wechseln in der Kasse" : "Wechseln") : (konto === "gruppe" ? `👥 ${name} der Kasse` : name);
  return `<div class="g-blatt-hg" data-act="geld-zu"></div>
    <div class="g-blatt${sl ? " sl" : ""}" role="dialog" aria-label="${esc(name)}">
      <div class="g-griff"></div>
      <div class="g-kopf"><span class="g-kbild">${bild}</span><span class="g-kt"><b>${titel}</b><small>${unter}</small></span>
        <button type="button" class="g-x" data-act="geld-zu" data-zurueck aria-label="Schließen">✕</button></div>
      ${ziele}
      ${sl ? `<div class="g-seg g-art">${[["fater", `${faterSvg(22)} Fater`], ["los", `${losHtml("2", "klein")} Los`], ["muenzen", `${stufeSvg("dreher", 18)} Geld`]].map(([a, t]) =>
        `<button type="button" class="${b.art === a ? "on" : ""}" data-act="geld-sl-art" data-art="${a}">${t}</button>`).join("")}</div>` : ""}
      <div class="g-blatt-inhalt">${mitte}</div>
      ${wechselModus ? "" : `<input id="geld-wofuer" class="g-wofuer" maxlength="80" placeholder="Wofür? (optional)" autocomplete="off" enterkeyhint="done" value="${esc(b.wofuer || "")}" aria-label="Wofür">`}
      ${knoepfe}
    </div>`;
}
function stepperHtml(n) {
  return `<div class="g-stepper"><button type="button" data-act="geld-anzahl" data-d="-1" aria-label="Weniger"${n <= 1 ? " disabled" : ""}>−</button><b>${n}</b><button type="button" data-act="geld-anzahl" data-d="1" aria-label="Mehr">+</button></div>`;
}
function zielName(id) {
  if (id === "gruppe") return "Gruppenkasse";
  const r = (App.state.roster || []).find((x) => x.id === id);
  return r ? r.name : "?";
}

// --- SL: Panel „Geld" (hieß bis 25.11.2026 „Vermögen" – am Handy hieß es schon Geld) -----------------------------------------------------------
function renderGeldPanel() {
  const leute = slZiele();
  const zeile = (id, name, st, gr) => {
    const lose = loseListe(st);
    return `<button type="button" class="g-sl-zeile${gr ? " gr" : ""}" data-act="geld-sl-auf" data-ziel="${esc(id)}" title="Geben oder abziehen, Verlauf">
      <span class="g-ini">${gr ? "👥" : esc(zoneInitials(name))}</span><span class="g-sl-name">${esc(name)}</span>
      <span class="g-sl-werte">${st.fater ? `<span class="g-st">${rollZahl(`gsl-${id}-f`, st.fater)}${faterSvg(gr ? 24 : 20)}</span>` : ""}
      ${lose.slice(0, 3).map(([k, a]) => `<span>${a > 1 ? `${a}×` : ""}${losHtml(k, "klein")}</span>`).join("")}${lose.length > 3 ? `<span class="muted">+${lose.length - 3}</span>` : ""}
      ${geldStufen(st).length || !(st.fater || lose.length) ? `<span class="g-sl-geld">${geldSymboleStand(st, gr ? 20 : 16)}</span>` : ""}</span></button>`;
  };
  const offen = App.geld.slVerlauf;
  const vl = offen ? geldKonto(offen) : null;
  return section("geld", `${faterSvg(20)} Geld`, `
    <div class="g-sl-kopf">
      <button type="button" class="primary small" data-act="geld-sl-beute">＋ Beute verteilen</button>
    </div>
    <div class="g-sl-liste">${zeile("gruppe", "Gruppenkasse", geldKonto("gruppe").stand, true)}
      ${leute.map((r) => zeile(r.id, r.name, geldKonto(r.id).stand)).join("")}</div>
    <div class="g-sl-vl-wahl">Verlauf: ${[["gruppe", "👥 Kasse"], ...leute.map((r) => [r.id, esc(r.name)])].map(([id, t]) =>
      `<button type="button" class="g-chip klein${offen === id ? " on" : ""}" data-act="geld-sl-verlauf" data-ziel="${esc(id)}">${t}</button>`).join("")}${vl ? geldVlKnopf(vl.verlauf, `sl-${offen}`) : ""}</div>
    ${vl ? geldVerlaufHtml(vl.verlauf, true, `sl-${offen}`) : ""}`);
}

// --- Klicks ----------------------------------------------------------------------
function geldBuchen(was) {
  const b = App.geld.blatt;
  if (!b) return;
  const n = geldMenge2(b);
  if (!n || (b.art === "los" && !b.nenner)) return;
  const wofuer = (($("geld-wofuer") || {}).value || b.wofuer || "").trim();
  const posten = { art: blattArt(b), anzahl: n, wofuer };
  if (b.art === "los") Object.assign(posten, losTeile(b.nenner));
  if (App.role === "gm") {
    if (!b.ziele.size) return;
    gmAction({ type: "geld", was, ziele: [...b.ziele], ...posten });
  } else {
    gmAction({ type: "geld", was, ...posten });
  }
  const verb = { bezahlen: "bezahlt", einlegen: "in die Kasse gelegt", herausnehmen: "herausgenommen",
    kasse_bezahlen: "aus der Kasse bezahlt", geben: "gegeben", nehmen: "abgezogen" }[was] || "gebucht";
  const was2 = b.art === "fater" ? `${n} Fater` : b.art === "los" ? `${n} × ${n === 1 ? "Los" : "Lose"} ${losName(b.nenner)}` : `${n.toLocaleString("de-DE")} ${stufeName(App.geld.stufe)}`;
  // Am Handy zeigt die Leiste unten (X-1) die Buchung, sobald der Server sie
  // hat - ein Toast dazu wäre doppelt.
  // Mehrere Ziele bekommen jeder den Betrag - „25 Dreher gegeben" las sich wie
  // 25 insgesamt (Rundgang 01.12.2026).
  if (App.role === "gm") toast(`✓ ${b.ziele.size > 1 ? `Je ${was2} an ${b.ziele.size}` : was2} ${verb}`);
  App.geld.blatt = null;
  render();
}

document.addEventListener("input", (e) => {
  if (e.target && e.target.id === "geld-wofuer" && App.geld.blatt) App.geld.blatt.wofuer = e.target.value;
});
document.addEventListener("keydown", (e) => {
  const b = App.geld.blatt;
  if (!b) return;
  if (e.key === "Escape") { e.preventDefault(); geldBlattZu(); return; }
  if (e.target && e.target.id === "geld-wofuer") {
    if (e.key === "Enter") { e.preventDefault(); e.target.blur(); }
    return;
  }
  if (e.target && /INPUT|TEXTAREA/.test(e.target.nodeName)) return;
  // Laptop: Ziffern direkt tippen statt auf den Block zu klicken.
  if (b.modus === "wechseln") return;
  if (b.art === "muenzen" && /^[0-9]$/.test(e.key)) { e.preventDefault(); geldTaste(e.key); }
  else if (b.art === "muenzen" && e.key === "Backspace") { e.preventDefault(); geldTaste("⌫"); }
});
function geldTaste(t) {
  const b = App.geld.blatt;
  if (t === "C") b.betrag = "";
  else if (t === "⌫") b.betrag = b.betrag.slice(0, -1);
  else if (b.betrag.length < 7) b.betrag = (b.betrag + t).replace(/^0+/, "");   // 9.999.999 Schicksal passt noch
  render();
}

document.addEventListener("click", async (e) => {
  const t = e.target.closest("[data-act]");
  if (!t || !t.dataset.act.startsWith("geld-")) return;
  e.preventDefault();
  const b = App.geld.blatt;
  switch (t.dataset.act) {
    case "geld-konto": App.geld.konto = t.dataset.k === "gruppe" ? "gruppe" : "ich"; render(); break;
    case "geld-auf": geldBlattAuf(t.dataset.art); break;
    case "geld-wechsel-auf": geldBlattAuf("muenzen", undefined, "wechseln"); break;
    case "geld-modus": if (b) { b.modus = t.dataset.m; if (b.modus === "wechseln") wechselVorschlag(b); render(); } break;
    case "geld-w-von": if (b) { b.wVon = t.dataset.st; if (b.wNach === b.wVon) b.wNach = GELD_STUFEN[stufeNr(b.wVon) ? stufeNr(b.wVon) - 1 : 1][0]; b.anzahl = 1; render(); } break;
    case "geld-w-nach": if (b) { b.wNach = t.dataset.st; b.anzahl = 1; render(); } break;
    case "geld-w-tausch": if (b) { [b.wVon, b.wNach] = [b.wNach, b.wVon]; b.anzahl = 1; render(); } break;
    case "geld-wechseln": {
      if (t.disabled) break;
      gmAction({ type: "geld", was: "wechseln", konto: blattKonto(), von: t.dataset.von, nach: t.dataset.nach, anzahl: Number(t.dataset.anzahl) });
      // Blatt bleibt offen: nach dem Wechseln gleich bezahlen (W-A).
      break;
    }
    case "geld-zu": geldBlattZu(); break;
    case "geld-taste": if (b) geldTaste(t.dataset.t); break;
    case "geld-anzahl": {
      if (!b) break;
      let max = 1e6;
      if (b.modus === "wechseln") max = Math.max(1, wechselMax(geldKonto(blattKonto()).stand, b.wVon, b.wNach));
      else if (b.art === "los" && b.quelle !== "neu") {
        const st = b.quelle === "kasse" ? geldKonto("gruppe").stand
          : App.role === "gm" ? geldKonto([...b.ziele][0]).stand : geldKonto("ich").stand;
        max = Math.max(1, geldBestand(st, "los", b.nenner));
      }
      b.anzahl = Math.max(1, Math.min(max, (b.anzahl || 1) + Number(t.dataset.d)));
      render();
      break;
    }
    case "geld-los": {
      if (!b) break;
      const nenner = t.dataset.n, quelle = t.dataset.quelle;
      if (b.quelle === quelle && b.nenner === nenner) { b.quelle = null; b.nenner = null; }
      else { b.quelle = quelle; b.nenner = nenner; b.anzahl = 1; }
      render();
      break;
    }
    case "geld-los-anderer": {
      if (!b) break;
      const w = await eingabe("Los mit welchem Wert? Nur die Zahl unter dem Strich, z. B. 50 000 für 1/50.000.", "", "Übernehmen");
      const n = parseInt(String(w || "").replace(/[^0-9]/g, ""), 10);
      if (n >= 2 && n <= 10000000) { b.quelle = "neu"; b.nenner = losKey(n, App.geld.losStufe); b.anzahl = 1; }
      render();
      break;
    }
    case "geld-buchen": if (!t.disabled) geldBuchen(t.dataset.was); break;
    // SL
    case "geld-sl-auf": geldBlattAuf("muenzen", t.dataset.ziel); App.geld.slVerlauf = t.dataset.ziel; render(); break;
    case "geld-sl-beute": {
      geldBlattAuf("los");
      slZiele().forEach((r) => App.geld.blatt.ziele.add(r.id));
      render();
      break;
    }
    case "geld-sl-ziel": {
      if (!b) break;
      const z = t.dataset.ziel;
      if (b.ziele.has(z)) b.ziele.delete(z); else b.ziele.add(z);
      if (b.quelle === "eigen") { b.quelle = null; b.nenner = null; }
      render();
      break;
    }
    case "geld-sl-jeden": {
      if (!b) break;
      const leute = slZiele().map((r) => r.id);
      const alle = leute.every((id) => b.ziele.has(id));
      b.ziele = new Set(alle ? [] : leute);
      render();
      break;
    }
    case "geld-sl-art": if (b) { b.art = t.dataset.art; b.quelle = null; b.nenner = null; b.anzahl = 1; b.betrag = ""; render(); } break;
    case "geld-sl-verlauf": App.geld.slVerlauf = App.geld.slVerlauf === t.dataset.ziel ? null : t.dataset.ziel; render(); break;
    case "geld-vl": {
      const k = t.dataset.k;
      if (App.geld.vlOffen.has(k)) App.geld.vlOffen.delete(k); else App.geld.vlOffen.add(k);
      render();
      break;
    }
    case "geld-stufe": App.geld.stufe = t.dataset.st; render(); break;
    case "geld-los-stufe": {
      App.geld.losStufe = t.dataset.st;
      if (b && b.quelle === "neu") { b.quelle = null; b.nenner = null; }
      render();
      break;
    }
  }
});

// --- Geld-Moment am Handy (Kalle 28.11.2026, Wahl: Empfehlung) -----------------------
// Bekommen soll man SPÜREN, Ausgeben nur leise merken:
//   M-A  Geld vom SL: edler Brief rutscht oben herein, ~3 s, antippen schließt.
//   M-B  Fater oder Lose vom SL: Schatz-Moment - Bild dunkel, der Stein bzw.
//        Schein groß mit Lichtstrahlen. Die sind selten und viel wert.
//   X-1  Eigenes Bezahlen/Einlegen/Wechseln oder SL zieht ab: kleine dunkle
//        Leiste unten, blendet still aus.
// Erkannt an NEUEN Zeilen im Verlauf (Börse + Kasse) - so zählt nur, was
// wirklich gebucht wurde, auch wenn das Handy zwischendurch weg war (beim
// ersten Stand nach dem Laden wird nichts gezeigt). Malt nur opacity/transform.
// M-A/M-B laufen über momentZeigen, damit sie nicht über Zug-/Treffer-Moment fallen.
App.geld.gesehen = null;
function geldMomentPruefen() {
  if (App.role !== "player" || !App.state || !App.state.meinGeld) return;
  const eigen = (App.state.meinGeld.verlauf || []).map((e) => ({ ...e, kasse: false }));
  const kasse = ((App.state.gruppenkasse || {}).verlauf || []).map((e) => ({ ...e, kasse: true }));
  const alle = [...eigen, ...kasse];
  if (!App.geld.gesehen) { App.geld.gesehen = new Set(alle.map((e) => e.id)); return; }
  const neu = alle.filter((e) => e.id && !App.geld.gesehen.has(e.id));
  if (!neu.length) return;
  neu.forEach((e) => App.geld.gesehen.add(e.id));
  const meinId = (myCombatant() || {}).characterId;
  // Vom SL bekommen (Börse) bzw. vom SL in die Kasse gelegt.
  const geschenkt = neu.filter((e) => e.vonId === "sl" && e.n > 0);
  // Was ICH bewegt habe, nur auf meiner Seite (Einlegen steht doppelt im Verlauf).
  // Einlegen/Herausnehmen steht in Börse UND Kasse - dann zählt die Börse.
  const leiseEigen = neu.filter((e) => !e.kasse && (e.vonId === meinId || (e.vonId === "sl" && e.n < 0)));
  const leise = leiseEigen.length ? leiseEigen : neu.filter((e) => e.kasse && e.vonId === meinId);
  if (geschenkt.length) {
    const wertvoll = geschenkt.filter((e) => e.art === "fater" || e.art === "los");
    if (wertvoll.length) momentZeigen(() => geldSchatzMoment(wertvoll, geschenkt), 3600);
    else momentZeigen(() => geldBriefMoment(geschenkt), 400);
    try { if (kannVibrieren) navigator.vibrate(wertvoll.length ? [40, 60, 90] : 40); } catch { /* egal */ }
  }
  if (leise.length) geldLeiste(leise[leise.length - 1]);
}
function geldDingText(e) {
  const n = Math.abs(e.n);
  if (e.art === "fater") return `${n} Fater`;
  if (e.art === "los") return `${n > 1 ? `${n} × ` : ""}${n === 1 ? "Los" : "Lose"} ${losName(losKey(e.nenner, e.stufe))}`;
  if (e.art === "muenzen") return geldTextStand(Object.fromEntries(geldZerlegen(n)));
  return `${n.toLocaleString("de-DE")} ${stufeName(e.art)}`;
}
function geldDingBild(e, px) {
  if (e.art === "fater") return faterSvg(px);
  if (e.art === "los") return `<span class="gm-los" style="--gm-px:${px}px">${losHtml(losKey(e.nenner, e.stufe), "gross")}</span>`;
  return stufeSvg(istStufe(e.art) ? e.art : "dreher", px);
}
function geldFunken(n, breite, hoehe) {
  return Array.from({ length: n }, (_, i) => {
    const x = Math.round(Math.random() * breite), y = Math.round(Math.random() * hoehe);
    return `<i class="gm-funke" style="left:${x}px;top:${y}px;--gm-s:${(0.5 + Math.random() * 1.3).toFixed(2)};animation-delay:${(i * 0.06 + Math.random() * 0.3).toFixed(2)}s"></i>`;
  }).join("");
}
function geldBriefMoment(neu) {
  // Steht der Brief noch, kommt Neues DAZU statt ihn zu ersetzen: gibt der SL
  // kurz nacheinander Schicksal, Dreher und Funken, sah man sonst nur den
  // letzten Posten (Prüfung 28.11.2026). Der Brief bleibt stehen, nur der
  // Text wächst - kein zweites Hereinrutschen.
  const offen = document.querySelector(".gm-brief:not(.weg)");
  const liste = offen && App.geld.brief ? [...App.geld.brief, ...neu] : neu;
  App.geld.brief = liste;
  const e = liste[0];
  const mehr = liste.length > 1 ? liste.slice(1, 4).map((x) => `+${geldDingText(x)}`).join(" · ") + (liste.length > 4 ? " …" : "") : "";
  const von = e.kasse ? "in die Gruppenkasse" : "vom Spielleiter";
  const wofuer = e.wofuer && !/^Vom Spielleiter/.test(e.wofuer) ? ` · ${e.wofuer}` : "";
  const text = `<small>${e.kasse ? "👥 Gruppenkasse" : "Erhalten"}</small><b>+${esc(geldDingText(e))}</b>
      <i>${esc(mehr || von + wofuer)}</i>`;
  clearTimeout(App.geld.briefUhr);
  let n = offen;
  if (n) n.querySelector(".gm-t").innerHTML = text;
  else {
    document.querySelectorAll(".gm-brief").forEach((x) => x.remove());
    n = el(`<div class="gm-brief" role="status" aria-live="polite">
    <span class="gm-bild">${geldDingBild(e, 54)}${geldFunken(9, 70, 70)}</span>
    <span class="gm-t">${text}</span></div>`);
    n.addEventListener("click", () => geldBriefWeg(n));
    document.body.appendChild(n);
  }
  App.geld.briefUhr = setTimeout(() => geldBriefWeg(n), 3400);
}
function geldBriefWeg(n) {
  clearTimeout(App.geld.briefUhr);
  App.geld.brief = null;
  n.classList.add("weg");
  setTimeout(() => n.remove(), 450);
}
function geldSchatzMoment(wertvoll, alle) {
  document.querySelectorAll(".gm-schatz-hg").forEach((n) => n.remove());
  const fater = wertvoll.find((e) => e.art === "fater");
  const e = fater || wertvoll[0];
  const stueck = Math.abs(e.n);
  // Überzeile wie beim Brief - vorher „Ein Fater" über „+1 Fater", doppelt gemoppelt.
  const ueber = e.kasse ? "Gruppenkasse" : "Erhalten";
  const gross = e.art === "fater" ? `+${stueck} Fater` : `+${stueck} ${stueck === 1 ? "Los" : "Lose"}`;
  const rest = alle.filter((x) => x !== e).slice(0, 2).map((x) => `+${geldDingText(x)}`).join(" · ");
  const unter = [e.art === "los" ? losName(losKey(e.nenner, e.stufe)) : "", "vom Spielleiter",
    e.wofuer && !/^Vom Spielleiter/.test(e.wofuer) ? e.wofuer : ""].filter(Boolean).join(" · ");
  const n = el(`<div class="gm-schatz-hg" role="status" aria-live="polite"><div class="gm-schatz">
    <div class="gm-strahlen"></div><div class="gm-glanz"></div>
    <div class="gm-ding">${geldDingBild(e, 150)}</div>
    ${geldFunken(18, 300, 260)}
    <div class="gm-ueber">${esc(ueber)}</div><div class="gm-gross">${esc(gross)}</div>
    <div class="gm-linie"></div><div class="gm-von">${esc(unter)}</div>${rest ? `<div class="gm-rest">${esc(rest)}</div>` : ""}</div></div>`);
  const weg = () => { n.classList.add("weg"); setTimeout(() => n.remove(), 500); };
  n.addEventListener("click", weg);
  document.body.appendChild(n);
  setTimeout(weg, 3300);
}
function geldLeiste(e) {
  document.querySelectorAll(".gm-leiste").forEach((n) => n.remove());
  let inhalt;
  if (e.art === "wechsel") {
    inhalt = `${stufeSvg(e.aus, 20)}<b>⇄ ${e.n.toLocaleString("de-DE")} ${esc(stufeName(e.aus))} → ${(e.bekommen || 0).toLocaleString("de-DE")} ${esc(stufeName(e.nach))}</b>`;
  } else {
    const plus = e.n > 0;
    const wofuer = e.wofuer && !/^(Vom Spielleiter|In die Gruppenkasse|Aus der Gruppenkasse|Eingelegt|Herausgenommen)/.test(e.wofuer) ? e.wofuer : (e.kasse ? "Gruppenkasse" : "");
    inhalt = `${geldDingBild(e, 20)}<b class="${plus ? "plus" : ""}">${plus ? "+" : "−"} ${esc(geldDingText(e))}</b>${wofuer ? `<i>· ${esc(wofuer)}</i>` : ""}`;
  }
  const n = el(`<div class="gm-leiste" role="status">${inhalt}</div>`);
  document.body.appendChild(n);
  setTimeout(() => n.remove(), 2600);
}
