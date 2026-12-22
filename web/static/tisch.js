// Was SL und Spieler gemeinsam am Tisch sehen: Karten aufdecken, Reihenfolge-
// Animation, Kampfzonen, Gruppen, Joker-Moment, Talente, Timer.
// Teil der Client-Logik (früher alles in app.js, aufgeteilt 01.10.2026).
// Klassische <script>-Dateien mit gemeinsamem globalem Bereich: Reihenfolge in
// index.html zählt (app.js zuerst, start.js zuletzt) – Code, der beim LADEN
// läuft, darf nur auf Dinge aus früheren Dateien zugreifen.

// --- Karten / Flip ----------------------------------------------------------

// opts.open   = soll die Karte (auf diesem Gerät) offen liegen? (SL: immer; Spieler:
//               nur wenn tischweit aufgedeckt). opts.tappable = eigene verdeckte
//               Großkarte, die der Spieler antippen darf.
function cardSlot(cid, card, status, extraClass = "", opts = {}) {
  const { open = true, tappable = false, ko = false } = opts;
  if (!funktionAn("wunden")) status = null;     // 🎛 keine 😵/☠ auf den Karten
  // Ausgeschaltet am Handy (Kalle 15.12.2026, Vorschlag C): die eigene große
  // Karte liegt gefallen da – schräg, dunkel, Riss, Messing-Plakette, Wunden
  // als rote Punkte. Vorher nur grau mit kleinem ☠, man sah es kaum.
  const gefallen = ko && status && status.out;
  const koHtml = gefallen ? koUeberlagerung(status) : "";
  const key = card ? `${cid}:${card.id}` : `${cid}:none`;
  // Char-Bild dieser Figur: Vorder- UND Rückseite im Design des Bildes.
  const fig = (App.state && App.state.combatants.find((x) => x.id === cid)) || {};
  const cimg = fig.image || null;
  const rwahl = fig.rueckseite || null;     // Rückseite, die sich der Spieler ausgesucht hat
  const front = card ? Cards.renderCardSVG(card, cimg) : Cards.renderBackSVG(cimg, rwahl);
  const isJoker = card && card.suit === "joker";
  const holderCls = ["card-holder", extraClass,
    status && status.out ? "is-out" : "",
    status && status.shaken ? "is-shaken" : "",
    isJoker ? "joker-slot" : "",
    gefallen ? "ko-gross" : "",
    ko && !gefallen && App._koAufstehen > Date.now() ? "ko-aufstehen" : ""].filter(Boolean).join(" ");
  const faces = `<div class="flip-inner">
      <div class="flip-face flip-front">${front}</div>
      <div class="flip-face flip-back">${Cards.renderBackSVG(cimg, rwahl)}</div>
    </div>`;

  const faceUp = card ? open : true;   // ohne Karte: Rückseite als Platzhalter zeigen

  // Verdeckt liegen lassen (tischweit noch nicht aufgedeckt).
  if (!faceUp) {
    if (tappable) {
      // Der Server sagt „noch verdeckt" - dann darf der Tipp auch wirken.
      // App.revealed merkt sich „Figur:Karte"; die Figur eines Spielers bleibt
      // den ganzen Abend dieselbe, und nach jedem Joker wird neu gemischt. Zog
      // er eine Karte, die er früher schon aufgedeckt hatte, hielt revealBigCard
      // den Tipp für doppelt: weder Antippen noch „Karte aufdecken" taten
      // etwas (Kalle, 16.11.2026, Korgo am iPhone in Runde 4). Während der
      // eigenen Dreh-Animation bleibt der Schlüssel, sonst zweimal gedreht.
      if (!(App.revealLockUntil > Date.now())) App.revealed.delete(key);
      const fresh = !App.seenDealt.has(key);          // Einflieg-Animation nur einmal
      const flipCls = "flip rv-" + revealStyleFor(key) + " await-tap" + (fresh ? " dealin-seal" : "");
      return `<div class="${holderCls}">
        <div class="${flipCls}" data-rkey="${esc(key)}" data-cid="${esc(cid)}" data-act="reveal-card">${faces}</div>
        ${statusOverlay(status)}${koHtml}
        ${gefallen ? "" : `<div class="tap-hint">👆 Antippen zum Aufdecken</div>`}
      </div>`;
    }
    // Fremde verdeckte Karte: beim nächsten Aufdecken wieder drehen, auch
    // wenn dieselbe Karte früher schon einmal offen lag (siehe oben).
    App.revealed.delete(key);
    return `<div class="${holderCls}">
      <div class="flip rv-${revealStyleFor(key)}" data-rkey="${esc(key)}">${faces}</div>
      ${statusOverlay(status)}${koHtml}
    </div>`;
  }

  // Offen: animiert aufdecken, falls auf DIESEM Gerät neu (sonst statisch offen).
  const animate = card && !App.revealed.has(key);
  const flipCls = "flip rv-" + revealStyleFor(key) + (animate ? "" : " revealed");
  const attr = animate ? ` data-newreveal="${esc(key)}"` : "";
  return `<div class="${holderCls}">
    <div class="${flipCls}"${attr}>${faces}</div>
    ${statusOverlay(status)}${koHtml}
  </div>`;
}

function koUeberlagerung(st) {
  const w = Math.max(0, Math.min(6, Number(st.wounds) || 0));
  const riss = "M58 0 L52 22 L60 34 L47 55 L55 70 L44 92 L51 108 L40 140";
  return `<div class="ko-schleier"></div>` +
    `<svg class="ko-riss" viewBox="0 0 100 140" preserveAspectRatio="none" aria-hidden="true">` +
    `<path d="${riss}" fill="none" stroke="rgba(0,0,0,.75)" stroke-width="1.6"/>` +
    `<path d="${riss}" fill="none" stroke="rgba(255,190,150,.25)" stroke-width=".5" transform="translate(.8,0)"/></svg>` +
    `<div class="ko-plakette">AUSGESCHALTET</div>` +
    (w ? `<div class="ko-wunden">${"<i></i>".repeat(w)}</div>` : "");
}

function statusOverlay(st) {
  if (!st) return "";
  let out = "";
  if (st.out) out += `<div class="st-cover">☠</div>`;
  const corner = [];
  if (st.shaken && !st.out) corner.push(`<div class="st-shaken">😵</div>`);
  if (st.wounds > 0 && !st.out) {
    corner.push(`<div class="st-wounds">${Array.from({ length: st.wounds }).map(() => '<span class="st-wound"></span>').join("")}</div>`);
  }
  if (corner.length) out += `<div class="st-corner">${corner.join("")}</div>`;
  return out;
}

// Zusatz-Zustand als Chip. Abgelenkt/Verwundbar mit Ablauf (Server merkt
// sich in status.bis, wann sie enden) bekommen eine kleine Uhr und „bis
// Zugende", Betäubt einen Stern - so sieht der SL ohne Nachdenken, was von
// selbst verschwindet und wer zu Zugbeginn würfeln muss (Werktags-Vorschlag
// B, Kalle 04.12.2026).
function zustandChip(st, k, label, klasse) {
  const bis = st.bis && st.bis[k] != null;
  if (bis) return `<span class="${klasse} zs-ablauf" title="Endet am Ende des nächsten Zugs"><i class="zs-uhr"></i>${esc(label)}<em>bis Zugende</em></span>`;
  if (k === "stunned") return `<span class="${klasse} zs-betaeubt" title="Zu Beginn des Zugs: Konstitution"><i class="zs-stern"></i>${esc(label)}</span>`;
  return `<span class="${klasse}">${esc(label)}</span>`;
}

function statusBadges(c, ohneKern) {
  const st = c.status;
  if (!st) return "";
  if (!funktionAn("wunden")) ohneKern = true;   // 🎛 Wunden am Tisch: nur Zustände/Effekte
  if (st.out && !ohneKern) return `<span class="pill bad">Ausgeschaltet</span>`;
  const b = [];
  if (st.shaken && !ohneKern) b.push(`<span class="pill warn">Angeschlagen</span>`);
  // Wunden mit Abzug – für jede Figur, die welche hat (SL kann auch Statisten
  // zähe machen). Deutlich sichtbar für SL und Spieler.
  if (st.wounds > 0 && !ohneKern) {
    b.push(`<span class="pill bad">🩸 ${st.wounds} Wunde${st.wounds > 1 ? "n" : ""} · −${st.wounds}</span>`);
  }
  const conds = (App.state && App.state.conditions) || {};
  Object.keys(conds).forEach((k) => { if (st[k]) b.push(zustandChip(st, k, conds[k], "pill")); });
  return b.join(" ") + effektBadges(c);
}

// SL-Reihenfolge: Angeschlagen, Wunden und K.O. in einer FESTEN Spalte rechts -
// spielwichtig, darum nie abgeschnitten und in jeder Zeile an derselben Stelle.
// Wunden als Punkte: gefüllt = Wunde, leer = was die Figur noch aushält (nach
// der eingestellten Hausregel, wie max_wounds am Server). Klick öffnet das ⋯-Feld.
function zustandZelle(c) {
  if (!funktionAn("wunden")) return "";        // 🎛 Wunden zählt man am Tisch
  const st = c.status || {};
  const s = App.state || {};
  const max = c.isWildCard ? 3 : Math.max(0, (s.statistenKo || 3) - 1);
  const w = st.wounds || 0;
  let inhalt;
  if (st.out) {
    inhalt = `<span class="z-raus">☠ raus</span>`;
  } else {
    const punkte = Array.from({ length: Math.max(max, w) }, (_, i) =>
      `<i class="z-punkt${i < w ? " voll" : ""}"></i>`).join("");
    inhalt = `<span class="z-shaken${st.shaken ? " an" : ""}">😵</span>`
      + `<span class="z-wunden">${punkte}</span>${w ? `<b class="z-abzug">${rollZahl("zw-" + c.id, "−" + w)}</b>` : ""}`;
  }
  const titel = st.out ? "Ausgeschaltet" : [st.shaken ? "Angeschlagen" : "nicht angeschlagen",
    w ? `${w} Wunde${w > 1 ? "n" : ""} (−${w} auf Würfe)` : "keine Wunden", `hält ${max} Wunde${max === 1 ? "" : "n"} aus`].join(" · ");
  return `<button type="button" class="zustand-zelle${st.out ? " raus" : ""}" data-act="zustand-umschalten" data-id="${c.id}" title="${titel} – Klick: Zustände, Treffer, Heilung">${inhalt}</button>`;
}

// Dauer-Effekte als Messing-Plaketten (Kalle 14.12.2026, Nachtlauf-Vorschlag
// „Effekte mit Runden-Ring"): Medaille mit Symbol, Ring = Restrunden (bis 5
// Segmente), „noch 4"; in der letzten Runde glimmt sie, ∞ = ohne Ablauf.
// Vorher stand nur „⏱ Schutz · 4" als Textpille - am Handy kaum zu finden.
// Zählen serverseitig bei jeder neuen Runde runter.
const EFFEKT_SYMBOLE = { Schutz: "🛡", Brennt: "🔥", Unsichtbar: "👁", Verwirrt: "🌀", Gebunden: "⛓",
  Tempo: "💨", Betäubt: "💫", Abgelenkt: "🌀", Verwundbar: "🎯", "Am Boden": "⤵", Segen: "✨",
  Stärke: "💪", Fluch: "☠", Verflucht: "☠", Licht: "☀", Rüstung: "🛡", Heilung: "✚", Blind: "🙈" };
const effektSymbol = (name) => EFFEKT_SYMBOLE[name] || "⏳";
function effektRing(r) {
  if (!r) return `<i class="ef-unendlich">∞</i>`;
  const seg = 5, voll = Math.min(r, seg);
  let pfade = "";
  for (let i = 0; i < seg; i++) {
    const a0 = (i / seg) * 2 * Math.PI - Math.PI / 2 + 0.14, a1 = ((i + 1) / seg) * 2 * Math.PI - Math.PI / 2 - 0.14;
    const p = (a) => `${(18 + 15 * Math.cos(a)).toFixed(1)} ${(18 + 15 * Math.sin(a)).toFixed(1)}`;
    pfade += `<path d="M${p(a0)} A15 15 0 0 1 ${p(a1)}" class="${i < voll ? "an" : "aus"}"/>`;
  }
  return `<svg class="ef-ring" viewBox="0 0 36 36" aria-hidden="true">${pfade}</svg>`;
}
function effektPlakette(e, gross, klein) {
  const r = e.runden || 0;
  const rest = klein ? (!r ? "∞" : r === 1 ? "letzte" : r) : !r ? "bleibt" : r === 1 ? "letzte Runde" : `noch ${r}`;
  return `<span class="ef-pl${gross ? " gross" : ""}${klein ? " klein" : ""}${r === 1 ? " letzte" : ""}">`
    + `<span class="ef-med">${effektRing(r)}<b>${effektSymbol(e.name)}</b></span>`
    + `<span class="ef-txt"><b>${esc(e.name)}</b><small>${rest}</small></span></span>`;
}
function effektBadges(c) {
  return (c.effekte || []).map((e) => " " + effektPlakette(e, false, true)).join("");
}

// SL: Effekte im ⋯-Menü. Runden wählen (5 = übliche Mächte-Dauer), dann Effekt
// antippen - 2 Tipps statt Name tippen + Zahl + „+ Effekt". Eigener Name über
// ✎. Alles in 3 Spalten, damit nichts aus dem Menü ragt (Kalle 14.12.2026).
const EFFEKT_SCHNELL = ["Schutz", "Brennt", "Unsichtbar", "Verwirrt", "Gebunden", "Tempo"];
const EFFEKT_RUNDEN = [1, 2, 3, 5, 0];
function effektSteuerung(c) {
  const wahl = App.effektRunden ?? 5;
  const da = (c.effekte || []).map((e) => `<div class="ef-zeile">${effektPlakette(e, false)}
      ${e.runden ? `<button class="ef-mini km-bleibt" data-act="effekt-minus" data-id="${c.id}" data-effekt="${e.id}" title="Eine Runde weniger">−</button>
      <button class="ef-mini km-bleibt" data-act="effekt-plus" data-id="${c.id}" data-effekt="${e.id}" title="Eine Runde mehr">+</button>` : ""}
      <button class="ef-mini weg km-bleibt" data-act="effekt-weg" data-id="${c.id}" data-effekt="${e.id}" title="Effekt entfernen">✕</button>
    </div>`).join("");
  return `<div class="ef-steuer">
    ${da ? `<div class="ef-da">${da}</div>` : ""}
    <div class="ef-runden" role="group" aria-label="Runden">${EFFEKT_RUNDEN.map((r) =>
      `<button class="ef-r km-bleibt${r === wahl ? " an" : ""}" data-act="effekt-runden" data-id="${c.id}" data-r="${r}" title="${r ? `${r} Runde${r > 1 ? "n" : ""}` : "ohne Ablauf"}">${r || "∞"}</button>`).join("")}</div>
    <div class="ef-chips">${EFFEKT_SCHNELL.map((n) =>
      `<button class="ef-chip km-bleibt" data-act="effekt-schnell" data-id="${c.id}" data-name="${esc(n)}"><b>${effektSymbol(n)}</b><span>${esc(n)}</span></button>`).join("")}
      <button class="ef-chip frei km-bleibt" data-act="effekt-eigener" data-id="${c.id}"><b>✎</b><span>Eigener</span></button></div>
  </div>`;
}

function reqBtn(label, kind, detail) {
  return `<button class="st-btn" data-act="player-request" data-kind="${kind}" data-detail='${esc(JSON.stringify(detail))}' data-label="${esc(label)}">${esc(label)}</button>`;
}

// Spieler ändern nichts selbst – sie fragen beim SL an.
// Nur laufende Anfragen (unter jeder Box angezeigt).
function pendingRequestLine(c) {
  const pending = (App.state.requests || []).filter((r) => r.combatantId === c.id);
  // Als Plakette an der Ecke des Anfrage-Knopfs, nicht als eigene Zeile
  // darunter: die Zeile kam und ging mit jeder Anfrage und schob Reihenfolge
  // und Zonen jedes Mal um eine Zeile (Messung 15.11.2026).
  return pending.length
    ? `<span class="req-offen" title="Angefragt: ${esc(pending.map((r) => r.label || r.kind).join(", "))}">⏳ ${pending.map((r) => esc(r.label || r.kind)).join(", ")}</span>` : "";
}

// EIN Umschalter für ALLE Anfragen: aus = nichts sichtbar (ruhige Ansicht),
// an = sämtliche Meldungen (Benny, Angeschlagen, Wunden, K.O., Zustände).
function playerQuickControls(c) {
  // Der SL kann Anfragen ganz abschalten -> dann gibt es hier gar nichts.
  if (App.state && App.state.requestsEnabled === false) return "";
  return `<div class="req-knopf-huelle"><button class="ghost big" data-act="toggle-req-mode" style="width:100%">
      ✋ Etwas beim Spielleiter anfragen
    </button>${pendingRequestLine(c)}</div>`;
}

// Die Knöpfe selbst als Blatt von unten (Kalle 22.12.2026). Vorher
// klappten sie in der Seite auf: Kampfzonen und Reihenfolge rutschten 300 px
// runter, und die untere Hälfte der Knöpfe lag außerhalb des Bildschirms.
function anfragenBlattHtml(c) {
  if (!App.reqMode || !c || c.benched || (App.state && App.state.requestsEnabled === false)) return "";
  const st = c.status || {};
  const conds = (App.state && App.state.conditions) || {};
  const rows = [];

  // Benny (nur Wild Cards mit Vorrat).
  if (funktionAn("bennies") && c.isWildCard && (c.bennies || 0) > 0) {
    // Gleicher Weg wie die Münzen oben: Rückfrage, dann sofort (kein ✓ des SL).
    rows.push(`<button class="st-btn" data-act="benny-muenze"><span class="muenze" aria-hidden="true">✦</span>Benny ausgeben</button>`);
  }
  if (funktionAn("wunden")) {
    // Angeschlagen setzen/aufheben.
    rows.push(st.shaken
      ? reqBtn("😵 Angeschlagen aufheben", "status", { shaken: false })
      : reqBtn("😵 Angeschlagen", "status", { shaken: true }));
    // Wunden – für JEDE Figur (nicht nur Wild Cards).
    rows.push(reqBtn("🩸 Wunde +", "status", { woundsDelta: 1 }));
    if ((st.wounds || 0) > 0) rows.push(reqBtn("🩹 Wunde heilen", "status", { woundsDelta: -1 }));
    // K.O.
    rows.push(st.out
      ? reqBtn("☠ Nicht mehr K.O.", "status", { out: false })
      : reqBtn("☠ K.O.", "status", { out: true }));
  }
  // Hauptwege (Benny, Angeschlagen, Wunde, K.O.) als große Kacheln mit Symbol
  // (Kalle, Durchleuchtung 19.11.2026, Vorschlag 6): vorher waren alle Knöpfe
  // gleich, „Benny ausgeben" brach als einziger zweizeilig um.
  rows.forEach((r, i) => { rows[i] = r.replace('class="', 'class="req-haupt '); });
  // Alle weiteren Zustände (Verwundbar, Abgelenkt, Am Boden, Betäubt …).
  Object.keys(conds).forEach((k) => rows.push(st[k]
    ? reqBtn(conds[k] + " aufheben", "status", { [k]: false })
    : reqBtn(conds[k], "status", { [k]: true })));

  return `<div class="g-blatt-hg" data-act="toggle-req-mode"></div>
    <div class="g-blatt req-blatt" role="dialog" aria-label="Beim Spielleiter anfragen">
      <div class="g-griff"></div>
      <div class="req-kopf"><b>Beim Spielleiter anfragen</b>
        <button type="button" class="g-x" data-act="toggle-req-mode" data-zurueck aria-label="Schließen">✕</button></div>
      <div class="req-box"><div class="status-ctrl req-raster">${rows.join("")}</div></div>
    </div>`;
}

// Zustand der eigenen Figur als schmale Zeile unter dem Namen (Kalle,
// 22.10.2026, Variante 1B). Vorher standen „Angeschlagen" und „1 Wunde (−1)"
// als zwei große farbige Kästen unter der Karte: sie sahen aus wie Knöpfe,
// waren aber keine, und schoben alles darunter aus dem Bild. Wunden als
// Punkte wie beim SL (●○○), mindestens drei Plätze.
function kopfZustand(c) {
  const st = c.status || {};
  const conds = (App.state && App.state.conditions) || {};
  const b = [];
  const mitWunden = funktionAn("wunden");
  if (!mitWunden) {
    Object.keys(conds).forEach((k) => { if (st[k]) b.push(zustandChip(st, k, conds[k], "kz kz-cond")); });
  } else if (st.out) {
    b.push(`<span class="kz kz-out">☠ Ausgeschaltet</span>`);
  } else {
    if (st.shaken) b.push(`<span class="kz kz-shaken">😵 Angeschlagen</span>`);
    if (st.wounds > 0) {
      const pips = Array.from({ length: Math.max(3, st.wounds) }, (_, i) => `<i class="pip${i < st.wounds ? " voll" : ""}"></i>`).join("");
      b.push(`<span class="kz kz-wunden" title="${st.wounds} Wunde${st.wounds > 1 ? "n" : ""}"><span class="pips">${pips}</span> ${rollZahl("wund-" + c.id, "−" + st.wounds)}</span>`);
    }
    Object.keys(conds).forEach((k) => { if (st[k]) b.push(zustandChip(st, k, conds[k], "kz kz-cond")); });
  }
  // „✓ Gesund" nur, wenn auch kein Effekt da ist: das Handy blendet die
  // Zeile bei kz-ok ganz aus - ein gesunder Spieler sah seinen „Schutz ·
  // 3 R." sonst nie (Nachtlauf 3, 14.12.2026).
  if (!b.length && mitWunden && !(c.effekte || []).length) b.push(`<span class="kz kz-ok">✓ Gesund</span>`);
  const effekte = (c.effekte || []).map((e) => effektPlakette(e, true)).join("");
  return `<div class="kopf-zustand">${b.join("")}${effekte}</div>`;
}

// Bennies als kleine Münzen in der Kopfzeile (Kalle, 22.10.2026, Variante
// 4B). Vorher stand der Vorrat am Handy nur als „🪙 3" irgendwo in der
// Reihenfolge. Antippen = Benny ausgeben (Rückfrage, dann sofort - seit
// 11.11.2026 ohne ✓ des SL, darum auch bei abgeschalteten Anfragen).
function muenzenKopf(c) {
  if (!c.isWildCard || !funktionAn("bennies")) return "";
  const n = c.bennies || 0;
  const muenze = App.role !== "gm"
    ? `<button type="button" class="muenze" data-act="benny-muenze" title="Benny ausgeben">✦</button>`
    : `<span class="muenze" title="Bennies">✦</span>`;
  // Mehr als vier passen neben „Runde" nicht - dann eine Münze mit Zahl.
  const kurz = `${muenze}<span class="muenzen-zahl">${rollZahl("benny-" + c.id, "×" + n)}</span>`;
  // Ab drei Münzen auf schmalen Handys (360 px, das häufigste Android) beide
  // Formen mitgeben, CSS zeigt dort die kurze: sonst wurde im Kampf (wenn
  // „Runde 1" dazukommt) der eigene Name zu „Branni…" bzw. „Ko…" gekürzt.
  const inhalt = !n ? `<span class="muenze leer" title="Keine Bennies mehr"></span>`
    : n <= 2 ? muenze.repeat(n)
    : n <= 4 ? `<span class="mz-voll">${muenze.repeat(n)}</span><span class="mz-kurz">${kurz}</span>`
    : kurz;
  return `<span class="muenzen${n >= 3 && n <= 4 ? " viele" : ""}" title="${n} Benn${n === 1 ? "y" : "ies"}">${inhalt}</span>`;
}

function bennyBadge(c) {
  if (!c.isWildCard || !funktionAn("bennies")) return "";
  return `<span class="pill" style="border-color:var(--gold);color:var(--gold)">🪙 ${c.bennies || 0}</span>`;
}

function bennyControls(c) {
  if (!c.isWildCard || !funktionAn("bennies")) return "";
  return `<span class="status-ctrl" style="gap:4px">
    <span class="small muted">Bennies</span>
    <button class="st-btn" data-act="benny-minus" data-id="${c.id}">–</button>
    <span class="small" style="min-width:30px;text-align:center">🪙 ${c.bennies || 0}</span>
    <button class="st-btn" data-act="benny-plus" data-id="${c.id}">+</button>
  </span>`;
}

function statusControls(c) {
  const st = c.status || {};
  const conds = (App.state && App.state.conditions) || {};
  // Wunden-Anzeige (Regeln laufen über die Quick-Buttons Treffer/Heilung).
  const woundBtns = `<span class="small" style="min-width:34px;text-align:center">🩸 ${st.wounds || 0}</span>`;
  const condBtns = Object.keys(conds).map((k) =>
    `<button class="st-btn ${st[k] ? "on" : ""}" data-act="st-cond" data-id="${c.id}" data-cond="${k}">${esc(conds[k])}</button>`
  ).join("");
  // Treffer/Heilung liegen als 1-Klick-Aktionen oben in der Zeile – hier bleibt
  // das Seltenere: Zustände, K.O., Neu ziehen, Bearbeiten.
  const wundTeil = funktionAn("wunden") ? `    ${!st.out ? `<button class="st-btn" data-act="apply-hit" data-id="${c.id}" title="Treffer: nicht angeschlagen → Angeschlagen; sonst +1 Wunde (Steigerungen: 🎯 Treffer unten)">💥 Treffer</button>` : ""}
    <button class="st-btn" data-act="apply-heal" data-id="${c.id}" title="Heilung: wieder wach / −1 Wunde / Angeschlagen weg">🩹 Heilen</button>
    ${woundBtns}
    <button class="st-btn ${st.shaken ? "on-shaken" : ""}" data-act="st-shaken" data-id="${c.id}">Angeschlagen</button>
    <button class="st-btn ${st.out ? "on-out" : ""}" data-act="st-out" data-id="${c.id}">${st.out ? "Ausgeschaltet" : "K.O."}</button>` : "";
  return `<div class="status-ctrl">
    ${wundTeil}
    ${condBtns}
    ${c.card && !st.out ? `<button class="st-btn ${c.held ? "on" : ""}" data-act="${c.held ? "intervene" : "hold"}" data-id="${c.id}" title="${c.held ? "Jetzt eingreifen" : "Aktion aufsparen (Abwarten)"}">${c.held ? "⚡ Eingreifen" : "⏸ Abwarten"}</button>` : ""}
    ${c.benched ? "" : `<button class="st-btn" data-act="redraw" data-id="${c.id}" title="Neue Karte ziehen">🔄 Neu ziehen</button>`}
    <button class="st-btn" data-act="edit-combatant" data-id="${c.id}" title="Name/Wild Card/Notiz bearbeiten">✎ Bearbeiten</button>
  </div>`;
}

// Spieler tippt seine verdeckte Großkarte an -> kurzes Aufladen, dann langsamer
// Flip. Hat die Figur mehrere Karten gezogen (Talent wie „Schnell"/„Kühler Kopf"),
// fächern sie stattdessen auf – das Talent enthüllt sich also beim Aufdecken.
function revealBigCard(node) {
  if (!node) return;
  const key = node.getAttribute("data-rkey");
  if (!key || App.revealed.has(key)) return;
  App.revealed.add(key);
  const cid = node.getAttribute("data-cid");
  if (cid) gmActionOrPlayer({ type: "reveal", id: cid });
  node.classList.remove("await-tap", "dealin-seal");
  node.classList.add("await-big");

  const holder = node.closest(".card-holder");
  const hint = holder && holder.querySelector(".tap-hint");
  if (hint) hint.classList.add("gone");
  // Der „Karte aufdecken"-Knopf unten sofort ausblenden: neu gezeichnet wird
  // erst nach der Dreh-Animation (~3 s) - so lange stand er sonst unter der
  // schon offenen Karte, als hätte der Tipp nicht geklappt.
  const daumen = document.querySelector('.daumen-leiste [data-act="daumen-aufdecken"]');
  if (daumen) daumen.closest(".daumen-leiste").classList.add("weg");

  const mine = myCombatant();
  const img = (mine && mine.image) || null;
  const kept = mine && mine.card;
  // Talent hat beim Ziehen Karten verworfen (Schnell/Kühler Kopf/Zögerlich)?
  // Dann Talent-Fächer statt Drehung: alle gezogenen Karten auf einmal, die
  // behaltene wächst auf ihren Platz (Cards.playTalentFan). Gründe nach den
  // Talenten BEIM ZIEHEN (drawTalente), nicht den heutigen (Nachtlauf 2, 20.12.).
  // Ein Joker bekommt KEINEN Fächer, sondern seine volle Show (Pracht-Drehung
  // im Joker-Stil + JOKER-Moment) – er wird ohnehin immer behalten (Kalle
  // 20.12.2026: „soll ja schon special sein").
  const draw = (mine && Array.isArray(mine.draw) && mine.draw.length > 1 && kept && kept.suit !== "joker")
    ? mine.draw : null;
  const reasons = draw ? Cards.discardReasons(draw, kept, Array.isArray(mine.drawTalente) ? mine.drawTalente : mine.talents) : null;

  const CHARGE = 600, FLIP = 1700;
  const DONE = CHARGE + (draw ? Cards.FAECHER.ENDE : FLIP) + 500;
  App.revealLockUntil = Date.now() + DONE;
  clearTimeout(App._revealFlush);
  App._revealFlush = setTimeout(() => {
    App.revealLockUntil = 0; App.pendingRender = false;
    render();
  }, DONE);

  setTimeout(() => {
    if (!node.isConnected) return;
    node.classList.remove("await-big");
    if (draw) {
      // Die echte Karte dreht sich unsichtbar unter dem Fächer um und taucht
      // genau dann auf, wenn die behaltene Fächer-Karte auf ihrem Platz liegt –
      // sonst sähe man durch den Schleier eine zweite Drehung.
      node.style.visibility = "hidden";
      node.classList.add("revealed");
      Cards.playTalentFan(node, draw, kept, reasons, img);
      setTimeout(() => { node.style.visibility = ""; }, Cards.FAECHER.PLATZ);
      return;
    }
    // „flipping" zusätzlich hart setzen (Sicherheitsnetz, falls transitionstart
    // nicht feuert) – währenddessen sind die Filter aus und die Drehung bleibt flüssig.
    node.classList.add("revealed", "reveal-big", "flipping");
    playReveal(node);
    setTimeout(() => node.classList.remove("reveal-big", "flipping"), FLIP + 400);
  }, CHARGE);

  // Eigener Joker: „JOKER!" erst, wenn er sichtbar wird - nach knapp der halben
  // Drehung, bzw. wenn er im Fächer auf seinem Platz liegt (ein Joker wird
  // immer behalten).
  if (kept && kept.suit === "joker") {
    setTimeout(() => { if (node.isConnected) triggerJokerMoment(); }, CHARGE + (draw ? Cards.FAECHER.PLATZ : FLIP * 0.35));
  }
}

function runReveals() {
  // Frisch ausgeteilte, versiegelte eigene Großkarte: einmal verdeckt hereinfliegen
  // lassen – danach bleibt sie liegen und wartet auf den Tipp des Spielers.
  document.querySelectorAll(".flip.dealin-seal").forEach((node) => {
    const key = node.getAttribute("data-rkey");
    if (key) App.seenDealt.add(key);
    node.classList.remove("dealin-seal");
    node.classList.add("dealin");
    node.addEventListener("animationend", () => node.classList.remove("dealin"), { once: true });
  });

  // Alle „neu offen" erscheinenden Karten (Order-Minis, fremde Aufdeckungen, SL,
  // und die eigene Großkarte beim Reload-nach-Aufdecken): zügiger Pop-Bogen.
  // Der langsame, dramatische Flip der EIGENEN Karte läuft separat per Tipp
  // (revealBigCard) – hier NICHT.
  const nodes = [...document.querySelectorAll(".flip[data-newreveal]")];
  if (!nodes.length) return;
  nodes.forEach((node, i) => {
    const key = node.getAttribute("data-newreveal");
    node.removeAttribute("data-newreveal");
    node.dataset.rkey = key;
    App.revealed.add(key);
    node.classList.add("dealin", "awaiting");
    node.style.animationDelay = i * 60 + "ms";
    node.addEventListener("animationend", () => {
      node.classList.remove("dealin");
      node.style.animationDelay = "";
    }, { once: true });
  });
  const flyIn = 480 + nodes.length * 60;
  let ende = 0;   // wann die LETZTE Aufdeckung wirklich fertig ist
  nodes.slice().reverse().forEach((node, i) => {
    const stil = (node.className.match(/\brv-(\w+)\b/) || [])[1] || "flip";
    ende = Math.max(ende, flyIn + i * 200 + revealDauer(stil));
    setTimeout(() => {
      if (!node.isConnected) return;
      node.classList.remove("awaiting");
      node.classList.add("revealed", "reveal-pop");
      playReveal(node);
      // Spieler: „JOKER!" genau dann, wenn ein Joker vor seinen Augen aufgedeckt
      // wird (der SL bekommt ihn schon beim Ziehen, siehe render()).
      if (App.role === "player" && node.querySelector(".card-svg.is-joker")) triggerJokerMoment();
      setTimeout(() => node.classList.remove("reveal-pop"), 650);
    }, flyIn + i * 200);
  });
  // Bis zum Ende der langsamsten Aufdeckung sperren. Vorher waren es pauschal
  // 700 ms nach dem Start der letzten Karte - Glutnebel und Splitter laufen aber
  // bis 1,5 s. Kam in der Luecke ein Update (z. B. der naechste Spieler deckt
  // auf), baute render() die Karte mitten in der Animation neu -> sie sprang.
  const lockMs = ende + 60;

  // Anti-Hakeln: die Aufdeckung gegen zwischenzeitliche Broadcasts abschirmen.
  // Der neueste Zustand wird gemerkt (App.pendingRender) und erst danach gerendert.
  // Eine laufende, laengere Sperre (die eigene Grosskarte) nie verkuerzen.
  if (lockMs > 0 && Date.now() + lockMs > (App.revealLockUntil || 0)) {
    App.revealLockUntil = Date.now() + lockMs;
    clearTimeout(App._revealFlush);
    App._revealFlush = setTimeout(() => {
      App.revealLockUntil = 0;
      if (App.pendingRender) { App.pendingRender = false; render(); }
    }, lockMs + 40);
  }
}

// --- Reorder-Slide (FLIP) ---------------------------------------------------

function captureRects() {
  const m = {};
  document.querySelectorAll(".combatant[data-cid]").forEach((e) => { m[e.dataset.cid] = e.getBoundingClientRect(); });
  return m;
}
function playFlip(prev) {
  // Erst ALLE Positionen lesen, dann schreiben. Abwechselnd lesen und
  // schreiben zwang den Browser pro Figur zu einer neuen Layout-Rechnung -
  // beim Aufdecken am Handy (4× gedrosselt) ~80 ms Stocken.
  const bewegt = [];
  document.querySelectorAll(".combatant[data-cid]").forEach((e) => {
    const o = prev[e.dataset.cid];
    if (!o) return;
    const n = e.getBoundingClientRect();
    const dx = o.left - n.left, dy = o.top - n.top;
    if (Math.abs(dx) < 1 && Math.abs(dy) < 1) return;
    bewegt.push([e, dx, dy]);
  });
  bewegt.forEach(([e, dx, dy]) => {
    e.style.transition = "none";
    e.style.transform = `translate(${dx}px, ${dy}px)`;
    requestAnimationFrame(() => {
      e.style.transition = "transform 0.42s cubic-bezier(.2,.7,.2,1)";
      e.style.transform = "";
    });
  });
}

// --- Kampfzonen: Token-Gleitanimation (FLIP, zentriert) ---------------------
function captureTokens() {
  const m = {};
  document.querySelectorAll(".zone-token[data-id]").forEach((e) => { m[e.dataset.id] = e.getBoundingClientRect(); });
  return m;
}
function playTokens(prev) {
  // Erst ALLE Positionen lesen, dann schreiben. Abwechselnd lesen und
  // schreiben zwang den Browser pro Figur zu einer neuen Layout-Rechnung -
  // beim Aufdecken am Handy (4× gedrosselt) ~80 ms Stocken.
  const bewegt = [];
  document.querySelectorAll(".zone-token[data-id]").forEach((e) => {
    const o = prev[e.dataset.id];
    if (!o) return;
    const n = e.getBoundingClientRect();
    const dx = o.left - n.left, dy = o.top - n.top;
    if (Math.abs(dx) < 1 && Math.abs(dy) < 1) return;
    bewegt.push([e, dx, dy]);
  });
  bewegt.forEach(([e, dx, dy]) => {
    e.style.transition = "none";
    e.style.transform = `translate(${dx}px, ${dy}px)`;
    requestAnimationFrame(() => {
      e.style.transition = "transform 0.42s cubic-bezier(.2,.7,.2,1)";
      e.style.transform = "";
    });
  });
}

// --- Kampfzonen: Panel + Token-Popup ----------------------------------------
function myCombatant() {
  if (!App.state || App.role !== "player") return null;
  return App.state.combatants.find((c) => c.playerId === App.myPlayerId) || null;
}
function zoneInitials(name) {
  const p = String(name || "?").trim().split(/\s+/);
  const erst = (p[0] || "?").charAt(0).toUpperCase();
  const letzt = p.length > 1 ? p[p.length - 1] : "";
  // Durchnummerierte Gegner behalten ihre GANZE Nummer ("Ork 11" -> "O11").
  // Vorher zaehlte nur die erste Ziffer: Ork 1, 10, 11, 12 und 13 trugen
  // alle "O1" - ab zehn gleichen Gegnern waren sie nicht zu unterscheiden.
  if (/^\d+$/.test(letzt)) return erst + letzt;
  return (erst + letzt.charAt(0)).toUpperCase();
}
function zoneLabel(z) {
  const zs = App.state && App.state.zones;
  return (zs && zs[z]) ? `${zs[z].emoji} ${zs[z].label}` : String(z);
}
function zoneOptions(sel) {
  const zs = (App.state && App.state.zones) || (window.Zones && Zones.LABELS) || [];
  return zs.map((z, i) => `<option value="${i}"${i === sel ? " selected" : ""}>${z.emoji} ${esc(z.label)}</option>`).join("");
}
// --- Gruppen ----------------------------------------------------------------
// "Die drei Orks" als eine Einheit: einmal ziehen, alle rücken nach.

// Gruppe -> Farbnummer (1..6), damit zusammengehörige Figuren im Zonen-Board
// dieselbe Umrandung tragen. Reihenfolge der Gruppenliste bestimmt die Farbe.
function gruppenFarben() {
  const m = {};
  ((App.state && App.state.groups) || []).forEach((g, i) => { m[g.id] = (i % 6) + 1; });
  return m;
}
function gruppenNamen() {
  const m = {};
  ((App.state && App.state.groups) || []).forEach((g) => { m[g.id] = g.name; });
  return m;
}

// Zielscheibe. Bewegung läuft AUSSCHLIESSLICH über das Antippen einer erreichbaren
// Bahn + Bestätigung (zweiter Tipp) – keine Sofort-Knöpfe mehr (Missclick-Schutz).
function renderZonesPanel() {
  const s = App.state;
  if (!s.combatants.length) return "";
  const mine = myCombatant();
  // K.O., pausiert oder betäubt läuft niemand (wie _kann_laufen im Server) -
  // vorher bot das Handy einer bewusstlosen Figur weiter „→ hierher" an.
  const stm = (mine && mine.status) || {};
  const laeuft = mine && !mine.moved && !stm.out && !stm.stunned && !mine.benched;
  const mover = mine ? { id: mine.id, zone: Zones.zoneOf(mine), canMove: !!laeuft } : null;
  const isGM = App.role === "gm";
  const target = Zones.renderTarget(s.combatants, {
    zones: s.zones, activeId: s.activeId, interactive: true, mover, pending: App.pendingMove,
    draggable: isGM, groupIndex: gruppenFarben(), groupNames: gruppenNamen(),
    blurAnon: !isGM,        // der SL soll seine verdeckten Gegner lesen können
    dicht: !isGM,           // Handy: leere Zonen als Kerbe (zones.js dichtHtml)
    karte: isGM,            // SL-Laptop: Zonen-Karte (zones.js karteHtml)
    auswahl: isGM ? App.auswahl : null,
  });
  // Auswahl-Leiste (Kalle 29.11.2026): alles, was man mit den Gewählten tun
  // kann, direkt als Knopf - vorher musste man sie noch auf ein Gruppenfeld
  // ziehen. Die Zahl ist zugleich die Rückmeldung, sonst sammelt man blind.
  const auswahlHinweis = (isGM && App.auswahl.size) ? auswahlLeisteHtml() : "";
  // Keine Gebrauchsanweisung unter dem Board (Kalle 25.11.2026: „over
  // explaining") - die Bahnen selbst sagen „→ hierher" / „🏃 Rennen" /
  // „✓ nochmal tippen". Nur „schon bewegt" erklärt, warum nichts geht.
  const controls = mine && mine.moved ? `<div class="zone-hint">Diesen Zug schon bewegt.</div>` : "";
  // Am Handy ist das Board mit 20+ Figuren riesig. Es startet dort darum
  // eingeklappt (ein Tipp oeffnet es, die Wahl wird wie ueberall gemerkt);
  // beim SL bleibt es offen, er arbeitet staendig damit.
  const grossesBoard = App.role !== "gm" && s.combatants.length > 12;
  return section("zones", `Kampfzonen${grossesBoard ? ` <span class="muted small">(${s.combatants.length} Figuren)</span>` : ""}`,
    `${target}${isGM ? gruppenAblageHtml() : ""}${auswahlHinweis}${controls}`, !grossesBoard);
}

function auswahlLeisteHtml() {
  const farben = gruppenFarben();
  const n = App.auswahl.size;
  const zu = ((App.state && App.state.groups) || []).map((g) =>
    `<button type="button" class="al-k" data-act="auswahl-zu" data-group="${g.id}" title="In „${esc(g.name)}“ stecken"><b class="al-punkt grp${farben[g.id]}"></b>${esc(g.name)}</button>`).join("");
  return `<div class="auswahl-leiste">
    <span class="al-zahl"><i>${n}</i> gewählt</span><span class="al-trenn"></span>
    ${zu}<button type="button" class="al-k prim" data-act="auswahl-gruppe">＋ Neue Gruppe</button>
    <select class="al-k" data-act="auswahl-bewegen" title="Alle Gewählten hierhin setzen"><option value="">Bewegen …</option>${zoneOptions(null)}</select>
    <button type="button" class="al-x" data-act="auswahl-leeren" title="Auswahl aufheben (Esc)" aria-label="Auswahl aufheben">✕</button>
  </div>`;
}

// Kleine Ablagefelder fuer Gruppen direkt unter dem Board - dort, wo Gegner und
// Verbuendete stehen. Sonst musste man fuers Gruppieren ins eigene Gruppen-Panel
// wechseln und die Figuren dort ein zweites Mal suchen. Zieht man auf
// „+ Neue Gruppe", entsteht sie gleich mit der Figur (bzw. der Strg-Auswahl).
function gruppenAblageHtml() {
  const s = App.state;
  const farben = gruppenFarben();
  // „out" steckt im Status-Objekt (c.out gab es nie: K.O. zählte mit).
  const kaempfer = (s.combatants || []).filter((c) => !(c.status || {}).out);
  const feld = (g) => {
    const n = kaempfer.filter((c) => c.groupId === g.id).length;
    return `<div class="grp-ablage grp${farben[g.id]}${App.gruppeMenue === g.id ? " offen" : ""}" data-group="${g.id}"
      data-act="gruppe-menue" title="Klicken: umbenennen, bewegen, auflösen · Figur hierher ziehen = in „${esc(g.name)}" stecken">
      ${esc(g.name)} <span class="muted">${n}</span></div>`;
  };
  const gruppen = s.groups || [];
  return `<div class="grp-ablage-leiste">
    <span class="muted small">Gruppen:</span>
    ${gruppen.map(feld).join("")}
    ${gruppen.length ? `<div class="grp-ablage grp-frei" data-group="" title="Hierher ziehen = aus der Gruppe lösen">ohne Gruppe</div>` : ""}
    <div class="grp-ablage grp-neu" data-group-neu data-act="group-new" title="Klicken: leere Gruppe anlegen · Figur hierher ziehen: neue Gruppe mit ihr">+ Neue Gruppe</div>
  </div>${gruppenMenueHtml(kaempfer, farben)}`;
}

// Was früher das eigene Gruppen-Panel konnte (umbenennen, ganze Gruppe
// bewegen, auflösen, Mitglieder sehen), klappt jetzt unter dem angeklickten
// Gruppenfeld auf - ein Panel weniger in der linken Spalte.
function gruppenMenueHtml(kaempfer, farben) {
  const g = ((App.state && App.state.groups) || []).find((x) => x.id === App.gruppeMenue);
  if (!g) return "";
  const mitglieder = kaempfer.filter((c) => c.groupId === g.id);
  return `<div class="grp-menue grp${farben[g.id]}">
    <div class="row tight" style="align-items:center; gap:6px">
      <strong class="grow">${esc(g.name)}</strong>
      <button class="ghost small" data-act="group-rename" data-group="${g.id}">✎ Umbenennen</button>
      <select data-act="group-move" data-group="${g.id}" title="Ganze Gruppe hierhin setzen">
        <option value="">bewegen nach …</option>${zoneOptions(null)}</select>
      <button class="ghost small bad" data-act="group-delete" data-group="${g.id}" title="Gruppe auflösen (Figuren bleiben)">✕ Auflösen</button>
      <button class="ghost small" data-act="gruppe-menue" data-group="${g.id}" title="Schließen">▴</button>
    </div>
    <div class="grp-mitglieder" style="margin-top:6px">${mitglieder.map((c) => `<button type="button" class="grp-chip${App.auswahl.has(c.id) ? " ausgewaehlt" : ""}" draggable="true"
        data-drag-id="${c.id}" data-act="token-info" data-id="${c.id}" title="Auf „ohne Gruppe" ziehen = herauslösen">${esc(c.name)}</button>`).join("")
      || `<span class="muted small">Noch leer – Figuren vom Board auf das Feld „${esc(g.name)}" ziehen.</span>`}</div>
  </div>`;
}

// Info-Fenster beim Antippen eines Tokens (im #app, damit es pro Render frisch ist).
function renderTokenPopupOverlay() {
  if (!App.tokenPopupId || !App.state) return "";
  const c = App.state.combatants.find((x) => x.id === App.tokenPopupId);
  if (!c) return "";
  const mine = myCombatant();
  const isGM = App.role === "gm";
  const isOwn = !!(mine && mine.id === c.id);
  const isEnemyForPlayer = App.role === "player" && !isOwn && c.kind === "npc" && !c.ally;
  const st = c.status || {};
  const party = c.kind === "npc" ? (c.ally ? "Verbündeter" : "Gegner") : "Spieler";
  const wounds = st.out ? "ausgeschaltet" : (st.wounds ? `${st.wounds} (−${st.wounds})` : "0");
  const avatar = c.image ? `<img src="${esc(c.image)}" alt="">` : esc(zoneInitials(c.name));
  const badges = statusBadges(c);

  // Eigene Figur (Spieler): Hinweis statt Knöpfe – bewegt wird über die Bahnen.
  const moveHtml = (isOwn && !isGM)
    ? (c.moved ? `<div class="zone-hint">Diesen Zug schon bewegt.</div>` : "")
    : "";
  // SL: Standort direkt setzen (Aufstellung) – 5 Zonen-Knöpfe, aktuelle markiert.
  const zoneList = (App.state && App.state.zones) || (window.Zones && Zones.LABELS) || [];
  const zoneSetHtml = isGM ? `
      <div class="tp-sec">
        <div class="tp-sec-title">📍 Standort setzen</div>
        <div class="status-ctrl" style="flex-wrap:wrap; justify-content:center">
          ${zoneList.map((z, i) => `<button class="st-btn ${Zones.zoneOf(c) === i ? "on" : ""}" data-act="set-zone" data-id="${c.id}" data-zone="${i}">${z.emoji} ${esc(z.label)}</button>`).join("")}
        </div>
      </div>` : "";
  // SL: Treffer schnell setzen + entfernen. Wunden −/+ für JEDE Figur (auch zähe
  // Statisten). Statisten ohne vergebene Wunden bleiben unverändert.
  const woundBtn = `<span class="st-btn" style="pointer-events:none">🩸 ${st.wounds || 0}</span>`;
  const bq = bennyQuelle(c);
  const recoverBenny = (st.shaken && !st.out && bq && bq.n > 0)
    ? `<button class="st-btn" data-act="recover" data-id="${c.id}" data-benny="1" title="${bq.feind ? "Benny aus dem SL-Pool" : "Wild Card gibt einen Benny aus"} und ist sofort erholt">🪙➜✓ Benny</button>` : "";
  const recoverFree = (st.shaken && !st.out)
    ? `<button class="st-btn on-shaken" data-act="recover" data-id="${c.id}" data-benny="0" title="Erholungs-Probe geschafft (Willenskraft oder Konstitution)">✓ Erholt</button>` : "";
  const slHtml = isGM ? `
      <div class="tp-sec">
        <div class="tp-sec-title">Treffer anwenden</div>
        <div class="row" style="gap:8px; margin-bottom:8px">
          <button class="primary big" data-act="apply-hit" data-id="${c.id}" ${st.out ? "disabled" : ""} style="flex:1" title="Savage Worlds: nicht angeschlagen → Angeschlagen; schon angeschlagen → +1 Wunde">💥 Treffer!</button>
          <button class="good big" data-act="apply-heal" data-id="${c.id}" style="flex:1" title="Heilung: −1 Wunde (bzw. wieder wach / nicht mehr angeschlagen)">🩹 Heilung</button>
        </div>
        <div class="status-ctrl" style="flex-wrap:wrap; justify-content:center">
          <button class="st-btn ${st.shaken ? "on-shaken" : ""}" data-act="st-shaken" data-id="${c.id}">😵 Angeschlagen</button>
          ${recoverFree}${recoverBenny}
          ${woundBtn}
          <button class="st-btn ${st.out ? "on-out" : ""}" data-act="st-out" data-id="${c.id}">☠ ${st.out ? "Wieder wach" : "K.O."}</button>
        </div>
      </div>
      <button class="primary big ${c.benched ? "good" : ""}" data-act="bench" data-id="${c.id}" data-on="${c.benched ? 0 : 1}" style="width:100%;margin-top:10px">${c.benched ? "▶️ Wieder in den Kampf" : "⏸ Aus dem Kampf (pausieren)"}</button>
      <button class="ghost small bad" data-act="tp-remove" data-id="${c.id}" style="width:100%;margin-top:8px;font-size:0.78rem;padding:5px 10px;opacity:0.85">🗑 Ganz entfernen (Kick)</button>` : "";
  // Spieler greift einen Gegner an (Meldung an den SL).
  const attacked = (App.state.requests || []).some((r) => r.kind === "attack" && (r.detail || {}).targetId === c.id);
  const attackHtml = isEnemyForPlayer ? `
      <button class="primary big" data-act="attack-request" data-id="${c.id}" style="width:100%">⚔ Angreifen (Meldung an SL)</button>
      ${attacked ? `<div class="zone-hint">Angriff gemeldet ⏳</div>` : ""}` : "";

  // Bögen und Spielwerte nur beim SL. Die Handys sahen bis 28.11.2026 auch
  // die Bögen der Mitspieler samt Werten – Kalle: „zu transparent"; dafür
  // gibt es jetzt den Reiter 👥 Gruppe mit Steckbriefen ohne Werte.
  const bogenKnopf = App.role === "gm" && (hatBogen(c) || hatSpielwerte(c))
    ? `<button class="ghost" data-act="bogen-ansicht" data-id="${c.id}" style="width:100%;margin-bottom:8px">📜 ${c.kind === "npc" ? "Spielwerte" : "Charakterbogen"}</button>`
    : "";
  return `<div class="token-popup">
    <div class="tp-card">
      <div class="tp-head">
        <div class="tp-avatar${c.image ? " zoomable" : ""}"${c.image ? ` data-act="open-image" data-url="${esc(c.image)}" data-name="${esc(c.name)}" title="Bild groß anzeigen"` : ""}>${avatar}</div>
        <div><strong>${esc(c.name)}</strong>${c.ran ? ` <span class="pill warn">Gerannt</span>` : ""}</div>
      </div>
      <div class="tp-rows">
        <div class="tp-row"><span>Partei</span><span>${party}</span></div>
        <div class="tp-row"><span>Zone</span><span>${esc(zoneLabel(Zones.zoneOf(c)))}</span></div>
        <div class="tp-row"><span>Wild Card</span><span>${c.isWildCard ? "Ja" : "Nein"}</span></div>
        ${c.isWildCard ? `<div class="tp-row"><span>Bennies</span><span>🪙 ${c.bennies || 0}</span></div>` : ""}
        <div class="tp-row"><span>Wunden</span><span>${esc(wounds)}</span></div>
      </div>
      ${badges ? `<div class="badges" style="margin-bottom:8px">${badges}</div>` : ""}
      ${bogenKnopf}${moveHtml}${zoneSetHtml}${slHtml}${attackHtml}
      <button class="ghost" data-act="close-token-popup" data-zurueck style="width:100%;margin-top:10px">Schließen</button>
    </div>
  </div>`;
}

// --- Joker-Vollbild-Moment --------------------------------------------------


// Spieler: Wen greifst du an? Gegner nach Reichweite von nah nach fern, mit
// Zustand (angeschlagen/Wunden) und Standort. Verdeckte Gegner tragen ihren
// Tarnnamen (kommt so vom Server).
// Was gilt für MICH gegen dieses Ziel? Nahkampf nur, wenn beide im Getümmel
// stehen. Fernkampf nach Stefans Tischregel: Der Fernbereich ist der Platz der
// Fernkämpfer - bis dorthin (Nahkampf, Nahbereich, Fernbereich, egal auf
// welcher Seite) OHNE Abzug; steht einer von beiden im Weitbereich −2, stehen
// BEIDE im Weitbereich −4; außer Reichweite geht nichts.
function fernkampfAbzug(a, b) {
  const weiter = Math.max(a, b);
  if (weiter >= 4) return null;
  if (weiter <= 2) return 0;
  return a === 3 && b === 3 ? -4 : -2;
}
function angriffsArt(mine, ziel) {
  const ich = Zones.zoneOf(mine), er = Zones.zoneOf(ziel);
  if (ich === 0 && er === 0) return { art: "nah", text: "⚔ Nahkampf", titel: "Kämpfen gegen Parade" };
  const abzug = fernkampfAbzug(ich, er);
  if (abzug === null) return { art: "weg", text: "✗ zu weit", titel: "Außer Reichweite" };
  const t = abzug ? `−${-abzug}` : "±0";
  return { art: "fern", text: `🏹 ${t}`, titel: `Fernkampf ${abzug ? `mit ${t}` : "ohne Abzug"}` };
}
// Emoji bzw. Name einer Zone einzeln (zoneLabel liefert beides zusammen).
function zoneTeil(z, teil) {
  const zs = (App.state && App.state.zones) || (window.Zones && Zones.LABELS) || [];
  return (zs[z] && zs[z][teil]) || "";
}

// Spieler: Wen greifst du an? Gruppiert danach, wo die Gegner STEHEN (wie auf
// dem Board), von nah nach fern. An jedem Ziel steht, was für MICH gilt
// (Nahkampf, Fernkampf-Abzug oder zu weit) - vorher war nach Reichweite
// gruppiert, und aus dem Fernbereich standen Gegner im Getümmel unter
// „Fernbereich". Eigene Seite abgetrennt und zugeklappt.
function angriffWahlHtml(mine) {
  const s = App.state;
  const ich = Zones.zoneOf(mine);
  const lebt = (c) => !c.benched && !(c.status || {}).out;
  const nachOrt = (liste) => liste.slice().sort((x, y) => Zones.zoneOf(x) - Zones.zoneOf(y)
    || String(x.name).localeCompare(String(y.name), "de", { numeric: true }));
  const gegner = nachOrt(s.combatants.filter((c) => c.kind === "npc" && !c.ally && lebt(c)));
  const eigene = nachOrt(s.combatants.filter((c) => c.id !== mine.id && !(c.kind === "npc" && !c.ally) && lebt(c)));
  const chip = (c, freund) => {
    const st = c.status || {};
    const a = angriffsArt(mine, c);
    // Ins Getümmel schießen: bei einer 1 auf dem Fertigkeitswürfel trifft man
    // einen Nachbarn (Savage Worlds, „Unschuldige Umstehende").
    const getuemmel = a.art === "fern" && Zones.zoneOf(c) === 0;
    // Bild und Zustand ausgeschrieben: vorher nur Name plus leere Zeile -
    // wer schon angeschlagen oder verwundet ist, sah man erst im Board.
    // Verdeckte Gegner bleiben auch hier unkenntlich (wie im Board).
    const tarnen = !!c.anon;
    const bild = c.image ? `<img src="${esc(c.image)}" alt="">` : esc(zoneInitials(c.name));
    const zustand = [
      st.shaken ? `<span class="aw-angeschlagen">😵 angeschlagen</span>` : "",
      st.wounds ? `<span class="aw-wunden">🩸 ${st.wounds} ${st.wounds === 1 ? "Wunde" : "Wunden"}</span>` : "",
    ].join("") || `<span class="aw-heil">unverletzt</span>`;
    return `<button type="button" class="aw-ziel${st.shaken ? " angeschlagen" : ""}${freund ? " freund" : ""}${a.art === "weg" ? " zu-weit" : ""}"
        data-act="angriff-auf" data-id="${c.id}" title="${esc(a.titel)}">
      <span class="aw-bild${tarnen ? " verdeckt" : ""}">${bild}</span>
      <span class="aw-text">
        <span class="aw-name">${esc(c.name)}</span>
        <span class="aw-art aw-${a.art}">${a.text}</span>
        <span class="aw-zustand">${zustand}</span>${
          getuemmel ? `<span class="aw-warn" title="Bei einer 1 auf dem Fertigkeitswürfel trifft der Schuss jemanden daneben">⚠ ins Getümmel</span>` : ""}
      </span>
    </button>`;
  };
  const gruppen = (liste, freund) => [...new Set(liste.map((c) => Zones.zoneOf(c)))].map((z) => `<div class="aw-zone">
      <div class="aw-reichweite">${z === 4 ? `${zoneTeil(z, "emoji")} Außer Reichweite` : `${zoneTeil(z, "emoji")} Im ${esc(zoneTeil(z, "label"))}`}</div>
      <div class="aw-ziele">${liste.filter((c) => Zones.zoneOf(c) === z).map((c) => chip(c, freund)).join("")}</div></div>`).join("");
  const eigeneHtml = eigene.length ? `<div class="aw-eigene">
      <button type="button" class="aw-eigene-kopf" data-act="angriff-eigene">${App.angriffEigene ? "▾" : "▸"} Eigene Seite angreifen <span class="muted">(${eigene.length})</span></button>
      ${App.angriffEigene ? gruppen(eigene, true) : ""}</div>` : "";
  // Was geht von meinem Platz aus? (Regel siehe fernkampfAbzug)
  const moeglich = ich >= 4 ? "Von hier erreichst du niemanden – erst näher ran"
    : ich === 3 ? "Fernkampf −2, auf Gegner im Weitbereich −4 · Nahkampf erst im Getümmel"
    : `${ich === 0 ? "Nahkampf gegen alle im Getümmel · " : ""}Fernkampf ohne Abzug bis Fernbereich, Weitbereich −2${ich === 0 ? "" : " · Nahkampf erst im Getümmel"}`;
  return `<div class="angriff-wahl">
    <div class="aw-kopf">
      <strong>⚔ Wen greifst du an?</strong>
      <div class="muted small">Du stehst ${ich === 4 ? "außer Reichweite" : `im ${esc(zoneTeil(ich, "label"))}`} · ${moeglich}</div>
    </div>
    ${gruppen(gegner, false) || `<div class="muted small" style="margin-top:6px">Kein Gegner in Sicht.</div>`}
    ${eigeneHtml}
  </div>`;
}
function angriffMelden(id) {
  const tgt = findCombatant(id);
  const detail = { targetId: id };
  const label = "greift " + (tgt ? tgt.name : "?") + " an";
  // Nur das Ziel: Würfe und Schaden sagt der Spieler am Tisch an (Stefan).
  gmActionOrPlayer({ type: "request", kind: "attack", detail, label });
  return true;
}
// Ergebnis eines Angriffs (vom SL entschieden) - kurz und deutlich, blockiert nichts.
// ``art`` "getroffen"/"geheilt": es geht um die EIGENE Figur (der SL hat einen
// Treffer oder eine Heilung eingetragen) - rot bzw. grün statt Gold, Zeile 2
// klein darunter, und beim Treffer glimmt kurz der Bildrand rot. Antippen
// schließt; sonst blieb man bei „Was steht da?" 5 Sekunden blind.
function showKampfToast(text, art) {
  const [kopf, ...rest] = String(text || "").split("\n");
  const eigen = art === "getroffen" || art === "geheilt" || art === "geweckt";
  document.querySelectorAll(".kampf-toast").forEach((n) => n.remove());
  if (art === "getroffen" && window.mimiEreignis) window.mimiEreignis("treffer");
  if (art === "getroffen") { momentZeigen(() => trefferMoment(kopf, rest), 2600); return; }
  if (art === "weggesteckt") { momentZeigen(() => wegMoment(kopf, rest), 2600); return; }
  if (art === "geweckt") { momentZeigen(() => wachMoment(kopf, rest), 2600); return; }
  const t = el(`<div class="kampf-toast${eigen ? ` eigen ${art}` : ""}">
    <div class="kt-kopf">${esc(kopf)}</div>${rest.length ? `<div class="kt-unter">${esc(rest.join(" · "))}</div>` : ""}</div>`);
  t.addEventListener("click", () => t.remove());
  document.body.appendChild(t);
  if (art === "getroffen") {
    const rand = el(`<div class="treffer-rand"></div>`);
    document.body.appendChild(rand);
    setTimeout(() => rand.remove(), 1600);
  }
  setTimeout(() => t.remove(), eigen ? 6200 : 5200);
}

// Treffer-Moment (Kalle, Studio-Runde 3, 15.11.2026): roter Rand + groß, was
// passiert ist („−1 WUNDE"), Wunden-Punkte, darunter klein wer und wie. Vorher
// eine kleine Meldung oben, die man im Getümmel leicht übersah. Schwebt über
// der Seite (nichts verschiebt sich), malt nur opacity/transform, tippt man
// nicht weg - pointer-events aus, damit kein Knopf blockiert ist.
function trefferMoment(kopf, rest) {
  document.querySelectorAll(".treffer-rand, .treffer-moment").forEach((n) => n.remove());
  const reinText = String(kopf || "").replace(/^\S+\s/, "");     // Emoji vorn weg
  const m = reinText.match(/(\d+)\s*Wunde/);
  const gross = /außer Gefecht/.test(reinText) ? "AUSGESCHALTET"
    : m ? `−${m[1]} WUNDE${m[1] > 1 ? "N" : ""}`
    : /angeschlagen/.test(reinText) ? "ANGESCHLAGEN" : reinText;
  const wer = reinText.split(" – ")[0];
  const mine = typeof myCombatant === "function" ? myCombatant() : null;
  const w = mine && mine.status ? mine.status.wounds || 0 : 0;
  const pips = Array.from({ length: Math.max(3, w) }, (_, i) => `<i class="${i < w ? "voll" : ""}"></i>`).join("");
  const n = el(`<div class="treffer-moment" aria-live="assertive">
    <div class="tm-wer">${esc(wer)}</div>
    <div class="tm-gross">${esc(gross)}</div>
    ${funktionAn("wunden") ? `<div class="tm-pips">${pips}</div>` : ""}
    ${rest.length ? `<div class="tm-unter">${esc(rest.join(" · "))}</div>` : ""}
  </div>`);
  const rand = el(`<div class="treffer-rand"></div>`);
  document.body.appendChild(rand);
  document.body.appendChild(n);
  try { if (kannVibrieren && localStorage.getItem("notifyTurn") !== "off") navigator.vibrate([60, 40, 140]); } catch { /* egal */ }
  setTimeout(() => rand.remove(), 1600);
  setTimeout(() => n.remove(), 2600);
}

// Gegenstück zum Treffer-Moment: Wunden weggesteckt (Kalle 09.12.2026).
// Grün statt Rot, die weggesteckten Wunden-Punkte gestrichelt.
function wegMoment(kopf, rest) {
  document.querySelectorAll(".treffer-rand, .treffer-moment, .weg-moment").forEach((n) => n.remove());
  const text = String(kopf || "").replace(/^\S+\s/, "");
  const m = text.match(/(\d+)\s*Wunde/);
  const weg = m ? Number(m[1]) : 0;
  const mine = typeof myCombatant === "function" ? myCombatant() : null;
  const w = mine && mine.status ? mine.status.wounds || 0 : 0;
  const pips = Array.from({ length: Math.max(3, w + weg) }, (_, i) =>
    `<i class="${i < w ? "voll" : i < w + weg ? "weg" : ""}"></i>`).join("");
  const n = el(`<div class="treffer-moment weg-moment${weg ? "" : " daneben"}" aria-live="assertive">
    <div class="tm-wer">🪙 Benny eingesetzt</div>
    <div class="tm-gross">${weg ? "WEGGESTECKT" : "NICHT GESCHAFFT"}</div>
    ${funktionAn("wunden") ? `<div class="tm-pips">${pips}</div>` : ""}
    ${rest.length ? `<div class="tm-unter">${esc(rest.join(" · "))}</div>` : ""}
  </div>`);
  document.body.appendChild(n);
  setTimeout(() => n.remove(), 2600);
}

// Eigene Figur gerade aufgewacht? Dann richtet sich die große Karte beim
// nächsten Zeichnen kurz auf (Merker mit Ablauf, sonst bei jedem Zeichnen).
function koWechselPruefen() {
  const mine = App.role === "player" && typeof myCombatant === "function" ? myCombatant() : null;
  const out = !!(mine && mine.status && mine.status.out);
  if (App._koWar && mine && !out) App._koAufstehen = Date.now() + 1000;
  App._koWar = out;
}

// Wieder auf den Beinen (Kalle 15.12.2026, Vorschlag C): Gegenstück zu
// „AUSGESCHALTET". Grünes Band, darunter wer geholfen hat; die große Karte
// richtet sich dabei auf (ko-aufstehen, nur transform).
function wachMoment(kopf, rest) {
  document.querySelectorAll(".treffer-moment, .ko-wach-band").forEach((n) => n.remove());
  const unter = [String(kopf || "").replace(/^\S+\s/, ""), ...rest].filter(Boolean).join(" · ");
  const n = el(`<div class="ko-wach-band" aria-live="assertive">WIEDER AUF DEN BEINEN${unter ? `<small>${esc(unter)}</small>` : ""}</div>`);
  document.body.appendChild(n);
  setTimeout(() => n.remove(), 2600);
}

function showMimiToast(text) {
  const t = el(`<div class="mimi-toast">🐈 ${esc(text || "Miau!")}</div>`);
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 3200);
}

function triggerJokerMoment() {
  if (window.mimiEreignis) window.mimiEreignis("joker");
  // Beide Joker kurz hintereinander aufgedeckt -> ein Blitz reicht.
  if (document.querySelector(".joker-moment")) return;
  const m = el(`<div class="joker-moment"><div class="jm-flash"></div><div class="jm-star">★</div><div class="jm-text">JOKER!</div></div>`);
  document.body.appendChild(m);
  setTimeout(() => m.remove(), 1900);
}

function timerRing() {
  return `<div class="ring-wrap">
    <svg class="ring" viewBox="0 0 100 100">
      <circle class="ring-bg" cx="50" cy="50" r="44"/>
      <circle class="ring-fg" id="ringfg" cx="50" cy="50" r="44"/>
    </svg>
    <div class="ring-text" id="timerval">…</div>
  </div>`;
}

// --- Talente ---------------------------------------------------------------

function talentBadges(talents) {
  const meta = (App.state && App.state.talents) || {};
  return (talents || []).map((t) => `<span class="tag">${esc(meta[t] ? meta[t].label : t)}</span>`).join("");
}

// SL: die Talente nur als ein Zeichen mit Anzahl, Namen im Tooltip. Als eigene
// Schildchen machten sie jede Zeile voll - im Kampf braucht der SL sie kaum,
// was sie an der Karte bewirkt haben, zeigt ohnehin die Karten-Spur daneben.
function talentKurz(talents) {
  const meta = (App.state && App.state.talents) || {};
  const namen = (talents || []).map((t) => (meta[t] ? meta[t].label : t));
  if (!namen.length) return "";
  return `<span class="tag talent-kurz" title="Talente: ${esc(namen.join(", "))}">✦ ${namen.length}</span>`;
}

// Die Talent-Spur selbst steckt in cards.js – SL-Ansicht (hier) und TV-Ansicht
// (tv.js) rendern sie identisch.
const talentTrail = (c) => Cards.trail(c);

// mitKarte = false: nur Hinweise, die nichts über die Karte verraten.
// Je Posten Name + knapper Wert (für die Buchliste unter der Karte) und der
// ausgeschriebene Satz (Tooltip). Früher nur der lange Satz – als Pillen lagen
// die auf der Prachtkarte und deckten den Joker zu (Kalle, 09.12.2026, C).
function kartenPosten(combatant, mitKarte = true) {
  const out = [];
  // (Der Hinweis „Angeschlagen: Erholungs-Probe" steht nicht mehr hier:
  // am Handy gibt es dafür einen eigenen Kasten mit Knöpfen, beim SL die
  // Zustands-Spalte und „✓ erholt" in der unteren Leiste.)
  // Hinweis-Talente, die bei passender Karte eingeblendet werden.
  const card = combatant.card;
  if (!card || !mitKarte) return out;
  const has = (t) => (combatant.talents || []).includes(t);
  const rankNum = { JOKER: 15, A: 14, K: 13, Q: 12, J: 11, "10": 10, "9": 9, "8": 8, "7": 7, "6": 6, "5": 5, "4": 4, "3": 3, "2": 2 }[card.rank];
  const isJoker = card.rank === "JOKER";
  const p = (zeichen, name, wert, lang) => out.push({ zeichen, name, wert, lang });
  if (isJoker) p("★", "Joker", "+2 auf alles", "Joker: +2 auf alle Würfe & Schaden");
  if (has("berechnend") && rankNum <= 5) p("✦", "Berechnend", "2 Abzüge weg", "Berechnend: ignoriere 2 Abzüge");
  if (isJoker && has("maechtiger_hieb")) p("✦", "Mächtiger Hieb", "Nahkampf ×2", "Mächtiger Hieb: doppelter Nahkampfschaden");
  if (isJoker && has("volltreffer")) p("✦", "Volltreffer", "Fernkampf ×2", "Volltreffer: doppelter Fernkampfschaden");
  if (isJoker && has("energieschub")) p("✦", "Energieschub", "+10 Macht", "Energieschub: +10 Machtpunkte");
  return out;
}

// Buchliste unter der eigenen Karte (Handy): Name links, Wert rechts, dazwischen
// Punkte wie im Inhaltsverzeichnis. Nie AUF der Karte – die soll frei bleiben.
function kartenListeHtml(posten) {
  if (!posten.length) return "";
  return `<div class="karten-buch">${posten.map((x) => `<div class="kbuch-zeile" title="${esc(x.lang)}">`
    + `<i>${x.zeichen}</i><b>${esc(x.name)}</b><span class="kbuch-pkt"></span><span class="kbuch-wert">${esc(x.wert)}</span></div>`).join("")}</div>`;
}

// --- Timer ------------------------------------------------------------------

function timerRemaining() {
  const s = App.state;
  if (!s || s.phase !== "running" || !s.timerEndsAt) return null;
  // Lokale Uhr um den Server-Versatz korrigieren -> überall gleiche Restzeit.
  return Math.max(0, s.timerEndsAt - (Date.now() + App.clockOffset));
}

setInterval(() => {
  const s = App.state;
  if (!s) return;
  const rem = timerRemaining();
  // Ring-Timer live aktualisieren, ohne alles neu zu rendern.
  const t = $("timerval");
  if (t && rem != null) {
    const total = s.timerSeconds * 1000;
    const sec = Math.ceil(rem / 1000);
    t.textContent = sec + "s";
    const low = rem <= total / 8;          // Warnbereich = letztes Achtel
    t.classList.toggle("low", low);
    const fg = $("ringfg");
    if (fg) {
      const frac = Math.max(0, Math.min(1, rem / total));
      fg.style.strokeDashoffset = (276.46 * (1 - frac)).toFixed(2);
      fg.classList.toggle("low", low);
    }
  }
  // Countdown in der SL-Leiste - dort steht jetzt die Zugsteuerung.
  const u = $("al-uhr");
  if (u) {
    if (rem == null) { u.textContent = ""; }
    else {
      u.textContent = Math.ceil(rem / 1000) + "s";
      u.classList.toggle("low", rem <= (s.timerSeconds * 1000) / 8);
    }
  }
  // Nur der SL-Client ist Timer-Autorität: bei Ablauf EINMAL Timeout melden
  // (Sperre pro timerEndsAt, sonst würde alle 250 ms weiter gefeuert und
  // mehrere Akteure auf einmal übersprungen).
  if (App.role === "gm" && rem === 0 && App._timedOutFor !== s.timerEndsAt) {
    App._timedOutFor = s.timerEndsAt;
    // Mit Akteur und Ablaufzeit: hat der Spieler im selben Moment selbst
    // beendet, verwirft der Server diesen Timeout (sonst Zug des Nächsten weg).
    gmAction({ type: "timeout", fuer: s.activeId, endsAt: s.timerEndsAt });
  }
}, 250);

// ⏳ Countdown für alle (Kalle, 23.11.2026): „Schiff bricht · noch 3". Der SL
// setzt ihn, der Server zählt bei jeder neuen Runde runter. Steht beim SL im
// Kopf der Initiative, am Handy in der Dran-Leiste - beides Stellen, die es
// immer gibt, damit beim Auftauchen nichts verrutscht. Bei 0 bleibt „jetzt!"
// stehen, bis der SL ihn wegnimmt.
function countdownRest(cd, kurz) {
  if (!cd) return "";
  if (!cd.runden) return "jetzt!";
  return kurz ? `noch ${cd.runden}` : `noch ${cd.runden} ${cd.runden === 1 ? "Runde" : "Runden"}`;
}
function countdownPille(cd, kurz) {
  if (!cd) return "";
  return `<span class="cd-pille${cd.runden ? "" : " null"}" title="Countdown: ${esc(cd.text)} – ${countdownRest(cd)}">`
    + `${symbolSvg("hourglass")}<span class="cd-text">${esc(cd.text)}</span><b>· ${countdownRest(cd, kurz)}</b></span>`;
}
