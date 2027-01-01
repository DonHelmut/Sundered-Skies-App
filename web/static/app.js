// Client-Logik für SL- und Spieler-Ansicht – Kern: App-Zustand, Hilfen,
// Aufdeck-Stile, Signale. Rolle kommt vom Server (Laptop/Loopback = SL, sonst Spieler).
//
// Bis 1.5.6 war alles in dieser einen Datei (5 300 Zeilen). Jetzt aufgeteilt,
// damit man schneller findet und zwei PCs seltener in derselben Datei kollidieren:
//   app.js → verbindung.js → dialoge.js → zurueck.js → tisch.js → render.js → sl.js → heilen.js →
//   bogen.js → briefe.js → spieler.js → gruppe.js → ereignisse.js → aktionen.js → protokoll.js → regeln.js → start.js
//   (dazu modi.js, jokerlohn.js = Joker-Lohn-Münze, als-app.js, update.js = Update-Hinweis, wach.js = Handy bleibt wach,
//   symbole.js = Linien-Symbole statt Emoji, steht VOR app.js,
//   regeltexte.js = alle Regelsätze mit Quelle, VOR bogen.js und regeln.js,
//   sprueche.js = seltene Seitenhiebe, gleich nach dialoge.js,
//   zugleiste.js = Kartenreihe oben „wer ist dran", gleich nach tisch.js)
// Klassische <script>-Dateien mit gemeinsamem globalem Bereich (kein Build).
// Reihenfolge in index.html zählt: Code, der beim LADEN läuft, darf nur auf
// Dinge aus früheren Dateien zugreifen; Aufrufe in Funktionen/Handlern sind egal.

const App = {
  ws: null,
  lastRecv: 0,       // Zeitpunkt der letzten Server-Nachricht (für den Heartbeat)
  wentOfflineAt: 0,  // wann die Verbindung abriss (für die Ausfall-Meldung)
  warteschlange: [], // Aktionen aus einem Aussetzer, die nachgereicht werden
  auswahl: new Set(), // SL: per Strg-Klick gesammelte Figuren (gemeinsam ziehen)
  hilfeOffen: new Set(), // SL: Panels, deren Erklärtext per ⓘ eingeblendet ist
  offeneUnter: new Set(), // aufgeklappte Unter-Klappen (details[data-merk]) - überleben das Neuzeichnen
  gruppeOffen: new Set(), // SL: aufgeklappte Gruppenkarten-Zeilen (Schlüssel = Karten-ID)
  angriffSpaeter: new Set(), // SL: Angriffs-Popups, die er auf „Später" geschoben hat (Anfrage-IDs)
  angriffZugEnde: true,   // SL: nach dem Entscheiden den Zug des Angreifers beenden?
  role: null,
  state: null,
  myPlayerId: localStorage.getItem("playerId") || null,
  // Geheimer Geräte-Schlüssel zur Spieler-ID (vom Server beim Beitritt). Die
  // ID kennen alle Handys - ohne Schlüssel kann niemand damit beitreten.
  mySchluessel: localStorage.getItem("schluessel") || null,
  myName: localStorage.getItem("playerName") || "",
  myCharacterId: localStorage.getItem("characterId") || null,
  joined: false,
  revealed: new Set(),      // welche Karten schon aufgedeckt animiert wurden
  seenDealt: new Set(),     // versiegelte Karten, deren Einflieg-Animation schon lief
  pendingImageUrl: null,
  msgZiel: "all",       // SL-Nachricht: "all" | "beamer" | Spieler-ID | "mehrere" - übersteht Server-Updates
  msgMehrere: new Set(), // bei "mehrere": angetippte Spieler (Flüstern an mehrere)
  overlayImage: null,
  overlayName: null,
  soundCtx: null,
  lastActiveForSound: null,
  editCombatantId: null,
  prevJokerFlash: null,
  lastSeenMsgTs: Number(localStorage.getItem("lastSeenMsgTs") || 0),
  // Handy-Reiter (spieler.js): welcher gerade offen ist.
  handyReiter: (() => { try { return localStorage.getItem("handyReiter") || "kampf"; } catch { return "kampf"; } })(),
  clockOffset: 0,   // Serverzeit − lokale Zeit (gleicht Uhren-Versatz aus)
  tokenPopupId: null,  // Kampfzonen: aktuell geöffnetes Token-Infofenster
  pendingMove: null,   // Kampfzonen: angetippte Ziel-Bahn, wartet auf Bestätigung
  collapsed: (() => { try { return JSON.parse(localStorage.getItem("collapsed") || "{}"); } catch { return {}; } })(),
  rowStatusOpen: new Set(),  // Reihenfolge: pro Zeile aufgeklappte Zustands-Leiste (übersteht Re-Render)
  reqMode: false,            // Spieler: Anfrage-Modus (ein Umschalter für ALLE Meldungen)
  // Beitrittsseite: Ansicht (weiter/liste/neu) und Getipptes - übersteht Server-Updates.
  joinEntwurf: { modus: null, neuName: "", spielerName: (() => { try { return localStorage.getItem("spielerName") ?? localStorage.getItem("playerName") ?? ""; } catch { return ""; } })() },
};

// --- Ansicht des SL-Laptops zusätzlich auf dem Laptop sichern ---------------
// Der Browser merkt sich Anordnung, Klappzustand, Design & Co. pro ADRESSE.
// Läuft die App einmal auf Port 8001 statt 8000, fehlt dort alles. Deshalb
// schickt der SL-Browser diese Werte an den Server (data/settings.json) und
// übernimmt sie zurück, wenn sie im Browser fehlen. WICHTIG: vor dem ersten
// Zeichnen festhalten, was wirklich fehlte - applySkin() setzt z. B. sofort
// ein Standard-Design und würde die Lücke sonst verdecken.
const SL_ANSICHT_SCHLUESSEL = ["collapsed", "panelAnordnung", "skin", "jokerStile", "reveal"];
const ansichtFehlteBeimStart = new Set(SL_ANSICHT_SCHLUESSEL.filter((k) => {
  try { return localStorage.getItem(k) === null; } catch { return true; }
}));
let ansichtTimer = null;
function slAnsichtSichern() {
  if (App.role !== "gm" || !App.state) return;
  clearTimeout(ansichtTimer);
  ansichtTimer = setTimeout(() => {
    const werte = {};
    SL_ANSICHT_SCHLUESSEL.forEach((k) => {
      try { const v = localStorage.getItem(k); if (v !== null) werte[k] = v; } catch { /* egal */ }
    });
    wsSend({ type: "gm_action", action: { type: "set_sl_ansicht", werte } });
  }, 800);
}
function slAnsichtUebernehmen(server) {
  let geaendert = false, lokalMehr = false;
  SL_ANSICHT_SCHLUESSEL.forEach((k) => {
    const v = server && server[k];
    if (ansichtFehlteBeimStart.has(k) && typeof v === "string") {
      try { localStorage.setItem(k, v); } catch { return; }
      geaendert = true;
      if (k === "collapsed") { try { App.collapsed = JSON.parse(v) || {}; } catch { /* egal */ } }
      if (k === "skin") applySkin(v);
      if (k === "jokerStile") { try { Cards.setJokerAuswahl(JSON.parse(v)); } catch { /* egal */ } }
    } else if (!ansichtFehlteBeimStart.has(k) && !(server && k in server)) {
      lokalMehr = true;          // Browser kennt es, der Laptop noch nicht
    }
  });
  if (lokalMehr) slAnsichtSichern();
  return geaendert;
}

const ASSET_VERSION = "2.0.101";   // muss mit ?v= in index.html und APP_VERSION (Server) übereinstimmen

const $ = (id) => document.getElementById(id);

// Version anzeigen; weicht die geladene App von der Server-Version ab, hängt der
// Browser-Cache -> deutlicher Hinweis (genau die Falle vom „Wunden-Bug").
function versionLine() {
  const server = App._info && App._info.version;
  const stale = server && server !== ASSET_VERSION;
  return `<div class="muted small" style="margin-top:8px">App-Version ${esc(ASSET_VERSION)}${server ? ` · Server ${esc(server)}` : ""}</div>` +
    `<div class="muted small" style="margin-top:2px">Inoffizielles Fanprojekt – nicht verbunden mit Pinnacle (Savage Worlds) oder Triple Ace Games (Sundered Skies).</div>` +
    (stale ? `<div class="pill bad" style="margin-top:4px">⚠ Alte Seite im Cache (v${esc(ASSET_VERSION)} statt v${esc(server)}). Einmal Strg+F5 drücken.</div>` : "");
}
const el = (html) => { const t = document.createElement("template"); t.innerHTML = symboleEinsetzen(html.trim()); return t.content.firstChild; };
// Adressbereich = die ersten drei Zahlen einer IPv4 („192.168.178.").
// Handys müssen darin liegen wie der Laptop - sonst sind sie in einem anderen
// Netz (Gast-WLAN der Fritzbox ist z. B. 192.168.179.x, Mobilfunk ganz anders)
// und erreichen ihn nicht. Nennt man den Spielern die Zahl, können sie am Handy
// selbst nachsehen, ob sie im richtigen WLAN sind - statt nur „geht nicht".
// /24 ist bei Heim-Routern Standard; bei Exoten passt der Tipp evtl. nicht exakt.
function adressBereich(ip) {
  const m = /^(\d{1,3}\.\d{1,3}\.\d{1,3}\.)\d{1,3}$/.exec(String(ip || ""));
  return m && m[1] !== "127.0.0." ? m[1] : "";
}

const HANDY_IP_FINDEN = "iPhone: Einstellungen → WLAN → ⓘ beim Netz · Android: Einstellungen → WLAN → Zahnrad beim Netz (ggf. „Erweitert“) → IP-Adresse";

// 🎛 Teile der App, die der SL an-/ausgeschaltet hat (Server: FUNKTIONEN).
// Ohne Angabe (alter Server, Stand noch nicht da) gilt alles als an.
// Zusatz-Zustände und Anfragen haben ihre alten eigenen Felder.
function funktionAn(name) {
  const s = App.state;
  if (!s) return true;
  if (name === "zustaende") return s.conditionsEnabled !== false;
  if (name === "anfragen") return s.requestsEnabled !== false;
  return !s.funktionen || s.funktionen[name] !== false;
}

function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

// Einklappbares Panel (merkt sich den Zustand pro id in localStorage, Default offen).
// Panels, die der SL nur zur VORBEREITUNG braucht. Sie starten eingeklappt,
// damit im Spiel alles Wichtige auf einen Bildschirm passt. Wer eines aufklappt,
// dessen Wahl wird gemerkt (App.collapsed) und gewinnt ab dann.
const VORBEREITUNGS_PANELS = new Set([
  "connect", "bibliothek",
  // Gruppen braucht man nicht in jedem Zug. Offen machten sie die linke Spalte
  // deutlich länger - das Panel listet jede Figur als Chip und wächst mit dem
  // Kampf. Ein Klick klappt es auf, die Wahl bleibt. (Nachricht / Bild /
  // Bennies ist dagegen bewusst offen: das braucht der SL mitten im Spiel.)
  "groups",
  // Aufnahme: einmal am Abend starten, danach zeigt die Kopfleiste ● und 📌.
  "aufnahme",
  // Protokolle: erst nach dem Abend, wenn Claude geschrieben hat.
  "protokolle",
]);

function section(id, title, body, defaultOpen) {
  if (defaultOpen === undefined) defaultOpen = !VORBEREITUNGS_PANELS.has(id);
  const saved = App.collapsed[id];
  const open = saved === undefined ? defaultOpen : saved !== true;
  // Erklärtexte (Klasse "hilfe") sind beim SL erst hinter dem ⓘ in der
  // Überschrift. Nach dem dritten Spielabend las sie keiner mehr, sie kosteten
  // aber in jedem Panel ein, zwei Zeilen.
  const hatHilfe = App.role === "gm" && /class="[^"]*\bhilfe\b/.test(body);
  const hilfeAn = hatHilfe && App.hilfeOffen.has(id);
  const hilfeKnopf = hatHilfe
    ? `<button type="button" class="hilfe-knopf${hilfeAn ? " on" : ""}" data-act="hilfe-umschalten" data-sec="${id}" title="Erklärung ${hilfeAn ? "ausblenden" : "einblenden"}">ⓘ</button>` : "";
  return `<details class="panel section${hilfeAn ? " hilfe-an" : ""}" data-sec="${id}"${open ? " open" : ""}>` +
    // SL: an der Ueberschrift ziehbar (Panels selbst anordnen, siehe PANEL_BAU).
    `<summary class="sec-head"${App.role === "gm" && PANEL_BAU[id] ? ` draggable="true" data-panel-zieh="${id}" title="Klicken: auf-/zuklappen · Ziehen: an andere Stelle verschieben"` : ""}>` +
    `<span class="sec-title">${title}</span>${hilfeKnopf}<span class="sec-caret">▸</span></summary>` +
    `<div class="panel-body">${body}</div></details>`;
}
// Klappzustand merken (toggle bubbelt nicht -> capture).
document.addEventListener("toggle", (e) => {
  const d = e.target;
  if (!d.matches) return;
  if (d.matches("details.section[data-sec]")) {
    App.collapsed[d.dataset.sec] = !d.open;   // true = eingeklappt
    try { localStorage.setItem("collapsed", JSON.stringify(App.collapsed)); } catch { /* ignore */ }
    slAnsichtSichern();
  }
  if (d.matches("details[data-merk]")) {
    if (d.open) App.offeneUnter.add(d.dataset.merk); else App.offeneUnter.delete(d.dataset.merk);
  }
  // (Die Zustands-Leiste einer Figur ist kein <details> mehr, sondern wird per
  // "⋯"-Knopf umgeschaltet - siehe "zustand-umschalten".)
}, true);

// --- Aufdeck-Stile ----------------------------------------------------------
// Pro Gerät wählbar (wie die Skins). „random" würfelt je Karte einen Stil aus –
// die Wahl wird pro Karte gemerkt, damit ein Neu-Rendern sie nicht ändert.
const REVEALS = ["flip", "slide", "wipe", "shatter", "mist", "iris", "random"];
const REVEAL_NAMES = {
  flip: "🎴 Umdrehen", slide: "🃏 Abziehen", wipe: "✨ Lichtwisch",
  shatter: "💥 Zersplittern", mist: "🌫️ Glutnebel", iris: "🧭 Kompass-Blende",
  random: "🎲 Zufall",
};
const _revealPick = new Map();   // Karten-Key -> gewürfelter Stil

function revealSetting() {
  const v = localStorage.getItem("reveal");
  return REVEALS.includes(v) ? v : "random";
}
function revealStyleFor(key) {
  const s = revealSetting();
  if (s !== "random") return s;
  if (!_revealPick.has(key)) {
    const pool = REVEALS.filter((x) => x !== "random");
    _revealPick.set(key, pool[Math.floor(Math.random() * pool.length)]);
    if (_revealPick.size > 200) _revealPick.clear();   // simpel begrenzt
  }
  return _revealPick.get(key);
}

// Zersplittern: die Rückseite wird in Scherben zerlegt, die auseinanderdriften.
const SHARDS = [
  ["polygon(50% 50%, 0% 0%, 52% 0%)", -34, -52, "-16deg"],
  ["polygon(50% 50%, 52% 0%, 100% 0%, 100% 34%)", 42, -44, "14deg"],
  ["polygon(50% 50%, 100% 34%, 100% 100%, 62% 100%)", 52, 40, "18deg"],
  ["polygon(50% 50%, 62% 100%, 12% 100%)", 6, 62, "-8deg"],
  ["polygon(50% 50%, 12% 100%, 0% 100%, 0% 44%)", -48, 38, "-20deg"],
  ["polygon(50% 50%, 0% 44%, 0% 0%)", -46, -14, "10deg"],
];
function shatterBack(node) {
  const back = node.querySelector(".flip-back");
  const inner = node.querySelector(".flip-inner");
  if (!back || !inner) return;
  const frag = document.createDocumentFragment();
  const shards = SHARDS.map(([clip, dx, dy, rot]) => {
    const d = document.createElement("div");
    d.className = "shard";
    d.style.clipPath = clip;
    d.style.webkitClipPath = clip;
    d.style.setProperty("--dx", dx + "%");
    d.style.setProperty("--dy", dy + "%");
    d.style.setProperty("--rot", rot);
    d.innerHTML = back.innerHTML;
    frag.appendChild(d);
    return d;
  });
  inner.appendChild(frag);
  // Erst knackt es kurz (Zittern der Rueckseite), dann brechen die Scherben weg.
  setTimeout(() => shards.forEach((s) => s.classList.add("go")), 230);
  setTimeout(() => shards.forEach((s) => s.remove()), 1500);
}

// Wie lange ein Aufdeck-Stil laeuft (ms). „flip" = die 3D-Drehung der kleinen
// Karten samt Pop-Leuchten.
function revealDauer(style) {
  return style === "mist" ? 1400 : style === "shatter" ? 1500 : style === "flip" ? 850 : 1000;
}

// Aufdecken mit dem gewählten Stil starten (setzt „revealing" für die Dauer).
function playReveal(node) {
  const style = (node.className.match(/\brv-(\w+)\b/) || [])[1] || "flip";
  // Die EIGENE große Karte bekommt Licht, Ring und Glut dazu (Kalle
  // 03.12.2026: „alte Ideen aufwerten, soll am Handy nicht ruckeln"). Die
  // kleinen Karten in der Liste bleiben schlicht - da laufen oft sieben
  // gleichzeitig.
  if (node.closest("#bigcard")) revealPracht(node, style);
  if (style === "flip") return;
  // Ohne 3D-Drehung darf die (stillstehende) Vorderseite ihren Filter behalten.
  node.classList.remove("flipping", "reveal-pop");
  node.classList.add("revealing");
  const inner = node.querySelector(".flip-inner");
  const extras = [];
  if (style === "shatter") {
    shatterBack(node);
  } else if (style === "mist" && inner) {
    ["mistfx", "mistfx b"].forEach((cls) => {
      const m = document.createElement("div");
      m.className = cls;
      inner.appendChild(m); extras.push(m);
    });
  }
  // Nebel und Scherben fliegen über die Karte hinaus - an einer Karte am
  // rechten Rand (Reihenfolge am Handy) wurde die Seite dadurch kurz 200 px
  // breiter und ließ sich seitwärts wischen (Tiefenprüfung 26.11.2026).
  // Solange das läuft, schneidet die Seite waagerecht ab; mehrere Karten
  // zählen mit.
  App._nebel = (App._nebel || 0) + 1;
  document.documentElement.classList.add("nebel-laeuft");
  const dur = revealDauer(style);
  setTimeout(() => {
    node.classList.remove("revealing");
    extras.forEach((el) => el.remove());
    if (--App._nebel <= 0) {
      App._nebel = 0;
      document.documentElement.classList.remove("nebel-laeuft");
    }
  }, dur);
}

// Aufgewertetes Aufdecken der eigenen Karte: eine Ebene über der Karte mit
// Ring, aufsteigender Glut und je Stil einem eigenen Akzent (Risse vor dem
// Zersplittern, Kompassrose bei der Blende, Funkenspur beim Lichtwisch).
// Alles fest gemalt, bewegt wird nur transform/opacity - der Browser schiebt
// fertige Ebenen, statt pro Frame neu zu malen (Handy-Lag 25.10.2026).
// Zeitpunkte: wann die Karte „liegt" (Ring + Glut), je Stil.
const PRACHT_LANDUNG = { flip: 1250, slide: 620, wipe: 600, shatter: 300, mist: 650, iris: 640 };
const PRACHT_FARBE = { mist: "gruen" };
function revealPracht(node, style) {
  const holder = node.closest(".card-holder") || node;
  const alt = holder.querySelector(":scope > .pracht");
  if (alt) alt.remove();
  const p = document.createElement("div");
  p.className = `pracht pr-${style}${PRACHT_FARBE[style] ? " pr-" + PRACHT_FARBE[style] : ""}`;
  p.style.setProperty("--landung", (PRACHT_LANDUNG[style] || 600) + "ms");
  let html = `<i class="pr-ring"></i><i class="pr-schein"></i>`;
  // Glut: zufällige Bahnen, aber als CSS-Variablen - die Animation selbst
  // ist eine einzige Keyframe-Regel für alle Funken.
  for (let i = 0; i < 16; i++) {
    const x = 8 + Math.random() * 84, dx = (Math.random() - 0.5) * 70, dy = -(70 + Math.random() * 130);
    html += `<i class="pr-funke" style="left:${x.toFixed(1)}%;top:${(38 + Math.random() * 52).toFixed(1)}%;--dx:${dx.toFixed(0)}px;--dy:${dy.toFixed(0)}px;--s:${(0.6 + Math.random()).toFixed(2)};--v:${Math.round(Math.random() * 260)}ms"></i>`;
  }
  if (style === "shatter") {
    // Risse leuchten auf, bevor die Scherben wegbrechen.
    html += `<svg class="pr-risse" viewBox="0 0 100 140" preserveAspectRatio="none">${[
      "M50 66 L42 52 L46 38 L36 23 L40 6", "M50 66 L62 55 L65 40 L77 30 L81 12", "M50 66 L65 73 L82 70 L94 82",
      "M50 66 L52 83 L45 99 L51 117 L46 134", "M50 66 L36 75 L22 70 L6 80", "M45 99 L31 107 L22 125"]
      .map((d, i) => `<path class="pr-r${i % 3}" d="${d}"/>`).join("")}</svg>`;
  }
  if (style === "iris") {
    // Kompassrose: Ring mit Strichen, dreht sich auf und verblasst.
    let striche = "";
    for (let i = 0; i < 32; i++) striche += `<line x1="50" y1="${i % 4 ? 6 : 2}" x2="50" y2="10" transform="rotate(${i * 11.25} 50 50)"/>`;
    html += `<svg class="pr-kompass" viewBox="0 0 100 100"><circle cx="50" cy="50" r="46"/><circle cx="50" cy="50" r="38" class="pr-k2"/>${striche}
      <path d="M50 14 L54 50 L50 86 L46 50 Z" class="pr-nadel"/></svg>`;
  }
  if (style === "wipe") html += `<i class="pr-spur"></i>`;
  p.innerHTML = html;
  holder.appendChild(p);
  // Glut und Ring ragen über die Karte hinaus: so lange waagerecht abschneiden
  // wie beim Glutnebel (sonst ließ sich die Seite kurz seitwärts wischen).
  App._nebel = (App._nebel || 0) + 1;
  document.documentElement.classList.add("nebel-laeuft");
  const ende = (PRACHT_LANDUNG[style] || 600) + 1500;
  setTimeout(() => {
    p.remove();
    if (--App._nebel <= 0) {
      App._nebel = 0;
      document.documentElement.classList.remove("nebel-laeuft");
    }
  }, ende);
}

// Filter (Schatten/Glühen) sehen im Ruhezustand toll aus und kosten dort nichts –
// solange sich die Karte aber DREHT, müsste der Browser sie pro Frame neu rastern.
// Darum markieren wir die laufende Drehung; die CSS schaltet die Filter dann ab.
document.addEventListener("transitionstart", (e) => {
  const t = e.target;
  if (t.classList && t.classList.contains("flip-inner")) {
    const f = t.closest(".flip");
    if (f) f.classList.add("flipping");
  }
}, true);
// Die Einflug-Klasse bleibt sonst dauerhaft am Element kleben (und würde den
// schönen Ruhe-Filter für immer abschalten) -> nach der Animation entfernen.
document.addEventListener("animationend", (e) => {
  const t = e.target;
  if (t.classList && t.classList.contains("dealin") && e.animationName === "dealIn") {
    t.classList.remove("dealin");
  }
}, true);
["transitionend", "transitioncancel"].forEach((ev) => {
  document.addEventListener(ev, (e) => {
    const t = e.target;
    if (t.classList && t.classList.contains("flip-inner")) {
      const f = t.closest(".flip");
      if (f) f.classList.remove("flipping");
    }
  }, true);
});

// --- Signale (kurzer Ton + Vibration) ---------------------------------------
let _actx = null;
function playBeep(freq, ms) {
  try {
    _actx = _actx || new (window.AudioContext || window.webkitAudioContext)();
    if (_actx.state === "suspended") _actx.resume();
    const o = _actx.createOscillator(), g = _actx.createGain();
    o.type = "sine"; o.frequency.value = freq || 880;
    o.connect(g); g.connect(_actx.destination);
    const t = _actx.currentTime;
    g.gain.setValueAtTime(0.06, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + (ms || 120) / 1000);
    o.start(t); o.stop(t + (ms || 120) / 1000);
  } catch { /* Audio ohne Nutzergeste evtl. blockiert – egal */ }
}
// iPhone: Ton gibt es nur, wenn der AudioContext bei einer BERÜHRUNG geweckt
// wurde. Bisher entstand er erst beim „Du bist dran" - ohne Berührung - und
// blieb auf iPhones stumm. Darum bei jedem Antippen wecken (kostet nichts,
// wenn er schon läuft); iOS legt ihn nach Sperrbildschirm wieder schlafen.
// pointerdown zählt auf Touch-Geräten nicht als Geste, pointerup/touchend schon.
function tonWecken() {
  try {
    _actx = _actx || new (window.AudioContext || window.webkitAudioContext)();
    if (_actx.state === "running") return;
    _actx.resume();
    const q = _actx.createBufferSource();          // stiller Mini-Ton schaltet iOS frei
    q.buffer = _actx.createBuffer(1, 1, 22050);
    q.connect(_actx.destination); q.start(0);
  } catch { /* ohne Web Audio eben ohne Ton */ }
}
["pointerup", "touchend", "keydown"].forEach((ev) => document.addEventListener(ev, tonWecken, { capture: true, passive: true }));
// Vibration kann das iPhone im Browser gar nicht (navigator.vibrate fehlt).
const kannVibrieren = typeof navigator !== "undefined" && typeof navigator.vibrate === "function";
// Ersatz, den jeder sieht: der Bildschirmrand blitzt golden auf.
// Dein-Zug-Moment (Kalle, Studio-Runde 3, 15.11.2026): eine Sekunde lang
// die eigene Karte groß mit „DU BIST DRAN", dann die normale „Mein Zug"-Ansicht.
// Schwebt über allem, fängt keine Tipps ab (pointer-events aus) - wer schnell
// ist, kann schon „Angreifen" drücken.
// Überblendungen nacheinander statt übereinander (Kalle, 26.11.2026, V2 „Will
// alles"): „Du bist dran", „Angeschlagen"/„−1 Wunde" und die SL-Nachricht
// kamen oft im selben Augenblick und lagen dann alle gleichzeitig über dem
// Handy - lesen konnte man keins. Jetzt eins nach dem anderen; die Nachricht
// wartet, bis die Reihe leer ist (msgBanner in spieler.js).
App._momente = [];
function momentZeigen(zeigen, dauer) {
  App._momente.push([zeigen, dauer]);
  if (!App._momentLaeuft) naechsterMoment();
}
function naechsterMoment() {
  const m = App._momente.shift();
  if (!m) {
    App._momentLaeuft = false;
    // Wartende Nachricht jetzt zeigen - aber nicht mitten in eine Aufdeckung.
    if (App.revealLockUntil && Date.now() < App.revealLockUntil) App.pendingRender = true;
    else render();
    return;
  }
  App._momentLaeuft = true;
  m[0]();
  setTimeout(naechsterMoment, m[1]);
}
const momentLaeuft = () => !!App._momentLaeuft;

function zugMoment() {
  const s = App.state, mine = myCombatant();
  if (!s || !mine) return;
  document.querySelectorAll(".zug-moment").forEach((n) => n.remove());
  const karte = mine.card ? Cards.renderCardSVG(mine.card, mine.image || null) : "";
  const n = el(`<div class="zug-moment" aria-live="assertive">
    ${karte ? `<div class="zm-karte">${karte}</div>` : ""}
    <div class="zm-titel">DU BIST DRAN</div>
    <div class="zm-zier"></div>
    <div class="zm-unter">Runde ${s.round} · ${esc(mine.name)}</div>
    <div class="zm-balken"><i></i></div>
  </div>`);
  document.body.appendChild(n);
  setTimeout(() => n.remove(), 1500);
}

// Runden-Banner (Studio-Runde 3): „RUNDE 3" schwebt kurz quer über SL und
// Handys, wenn eine neue Runde beginnt. Fester Platz oben, nichts rückt.
function rundenBanner() {
  const s = App.state;
  if (!s) return;
  // Misch-Moment (Kalle 15.12.2026, Vorschlag B): Nach einem Joker wird vor
  // der nächsten Runde komplett gemischt (SWADE) – das merkte am Tisch keiner.
  // Stand im letzten Zustand „reshuffleNext", hat der Server beim Austeilen
  // gemischt; dann zeigt das Band den Stapel. Sonst bleibt es schlicht.
  const gemischt = !!App._prevMischen;
  App._prevMischen = !!s.reshuffleNext;
  if (App._prevRunde === undefined) { App._prevRunde = s.round; return; }
  const neu = s.round > App._prevRunde && s.round > 0;
  App._prevRunde = s.round;
  if (!neu) return;
  document.querySelectorAll(".runden-band, .mi-band").forEach((n) => n.remove());
  if (gemischt) {
    const karten = Array.from({ length: 10 }, (_, i) =>
      `<i class="mi-k ${i % 2 ? "r" : "l"}" style="--i:${i}"></i>`).join("");
    const m = el(`<div class="mi-band" aria-hidden="true">
      <div class="mi-stapel">${karten}<span class="mi-glanz"></span></div>
      <div class="mi-zeile"><i class="mi-z"></i><b>RUNDE ${s.round}</b><i class="mi-z r"></i></div>
      <div class="mi-unter">neu gemischt</div></div>`);
    document.body.appendChild(m);
    setTimeout(() => m.remove(), 2700);
    return;
  }
  const n = el(`<div class="runden-band" aria-hidden="true"><i class="rb-z"></i><b>RUNDE ${s.round}</b><i class="rb-z rb-r"></i></div>`);
  document.body.appendChild(n);
  setTimeout(() => n.remove(), 1600);
}

// --- Haptik-Runde (Kalle, 19.11.2026: Vorschläge 4, 5, 6) --------------------
// Wer „weniger Bewegung" im System eingestellt hat, bekommt die Zahl einfach neu.
function wenigBewegung() {
  try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch { return false; }
}

// 4 Rollende Zahlen: Bennies, Wunden, Runde, Geld springen nicht mehr, sie
// rollen wie ein Zählwerk (alte Zahl raus, neue rein) und leuchten kurz golden.
// Der Wert steht im Attribut (data-wert), nicht im Text - sonst läse der
// Vergleich während des Rollens die alte und die neue Zahl zusammen.
// Fester Platz: die alte Zahl liegt absolut darüber (::after), nichts rückt.
function rollZahl(key, text) {
  const t = String(text);
  return `<span class="rollzahl" data-roll="${esc(key)}" data-wert="${esc(t)}"><span class="rz-neu">${esc(t)}</span></span>`;
}
function _zahlWert(t) {
  const n = parseFloat(String(t).replace(/\./g, "").replace(",", ".").replace("−", "-").replace(/[^\d.-]/g, ""));
  return isNaN(n) ? null : n;
}
function zahlenRollen(root) {
  const gemerkt = App._rollWerte || (App._rollWerte = new Map());
  const jeKey = new Map();
  (root || document).querySelectorAll("[data-roll]").forEach((e) => {
    const k = e.dataset.roll;
    if (!jeKey.has(k)) jeKey.set(k, []);
    jeKey.get(k).push(e);
  });
  const ruhig = wenigBewegung();
  jeKey.forEach((els, k) => {
    const wert = els[0].dataset.wert;
    const alt = gemerkt.get(k);
    gemerkt.set(k, wert);
    // Erstes Auftauchen (Laden, Reiterwechsel, Zahl war vorher nicht zu sehen):
    // nichts rollen, sonst „zählt" jede Ansicht beim Öffnen hoch.
    if (alt === undefined || alt === wert || ruhig) return;
    const a = _zahlWert(alt), n = _zahlWert(wert);
    // Wunden stehen als „−2": mehr Wunden heißt trotzdem „nach oben" rollen.
    const hoch = a == null || n == null ? true : Math.abs(n) >= Math.abs(a);
    els.forEach((e) => {
      e.classList.remove("roll-hoch", "roll-runter");
      void e.offsetWidth;                         // Animation neu starten
      // Die alte Zahl malt ::after aus data-alt - als echter Text stünde sie
      // während des Rollens mit im Seitentext („Runde 21" statt „Runde 2").
      e.dataset.alt = alt;
      e.classList.add(hoch ? "roll-hoch" : "roll-runter");
      clearTimeout(e._rollZeit);
      e._rollZeit = setTimeout(() => { e.classList.remove("roll-hoch", "roll-runter"); delete e.dataset.alt; }, 800);
    });
  });
}

// 5 Benny-Flug (Handy): kommt ein Benny dazu, erscheint eine goldene Münze
// über der eigenen Karte und fliegt mit Funkenspur in den Münz-Zähler oben,
// dort ein Ring-Schein. Ausgeben: eine Münze steigt aus dem Zähler auf und
// verglimmt. Schwebt über allem, fängt keine Tipps ab (pointer-events aus),
// bewegt nur transform/opacity - nichts rückt, nichts wird neu gemalt.
function bennyFlug() {
  const s = App.state;
  if (!s || App.role === "gm" || !App.joined) return;
  const mine = myCombatant();
  if (!mine || !mine.isWildCard) { App._bennyVorher = undefined; return; }
  const n = mine.bennies || 0;
  const vorher = App._bennyVorher && App._bennyVorher.id === mine.id ? App._bennyVorher.n : undefined;
  App._bennyVorher = { id: mine.id, n };
  if (vorher === undefined || vorher === n || wenigBewegung() || !funktionAn("bennies")) return;
  if (n > vorher && App._jlHalt > Date.now()) return;   // 🃏 Joker-Lohn zeigt seine eigene Münze
  const ziele = [...document.querySelectorAll(".handy-kopf .muenzen .muenze")]
    .filter((m) => m.getBoundingClientRect().width > 0);
  const zielEl = ziele[ziele.length - 1] || document.querySelector(".handy-kopf .muenzen");
  if (!zielEl) return;
  const z = zielEl.getBoundingClientRect();
  const zx = z.left + z.width / 2, zy = z.top + z.height / 2;
  const ebene = (cls, x, y) => {
    const d = document.createElement("div");
    d.className = cls;
    d.setAttribute("aria-hidden", "true");
    d.style.left = x + "px"; d.style.top = y + "px";
    document.body.appendChild(d);
    return d;
  };
  if (n > vorher) {
    // Start: Mitte der eigenen Karte, sonst Bildschirmmitte.
    const k = document.querySelector("#bigcard");
    const kr = k && k.getBoundingClientRect();
    const sichtbar = kr && kr.width && kr.bottom > 60 && kr.top < innerHeight - 60;
    const sx = sichtbar ? kr.left + kr.width / 2 : innerWidth / 2;
    const sy = sichtbar ? Math.min(Math.max(kr.top + kr.height * 0.55, 120), innerHeight - 120) : innerHeight * 0.45;
    const dx = zx - sx, dy = zy - sy;
    // Leichter Bogen statt gerader Linie: über einen Zwischenpunkt.
    const bahn = (sk) => [
      { transform: `translate(-50%,-50%) translate(0,0) scale(${0.3 * sk})`, opacity: 0, offset: 0 },
      { transform: `translate(-50%,-50%) translate(0,-8px) scale(${1.25 * sk})`, opacity: 1, offset: 0.22 },
      { transform: `translate(-50%,-50%) translate(0,0) scale(${1.15 * sk})`, opacity: 1, offset: 0.4 },
      { transform: `translate(-50%,-50%) translate(${dx * 0.35}px,${dy * 0.6}px) scale(${0.85 * sk})`, opacity: 1, offset: 0.7 },
      { transform: `translate(-50%,-50%) translate(${dx}px,${dy}px) scale(${0.32 * sk})`, opacity: 0.9, offset: 1 },
    ];
    const dauer = 1100;
    const muenze = ebene("benny-flug", sx, sy);
    muenze.textContent = "✦";
    muenze.animate(bahn(1), { duration: dauer, easing: "cubic-bezier(.45,0,.3,1)", fill: "forwards" });
    for (let i = 1; i <= 4; i++) {
      const f = ebene("benny-funke", sx, sy);
      f.animate(bahn(1).map((kf) => ({ ...kf, opacity: kf.opacity * (1 - i * 0.18) })),
        { duration: dauer, delay: i * 45, easing: "cubic-bezier(.45,0,.3,1)", fill: "forwards" });
      setTimeout(() => f.remove(), dauer + i * 45 + 50);
    }
    setTimeout(() => {
      muenze.remove();
      [0, 120].forEach((v, i) => {
        const r = ebene("benny-ring" + (i ? " zwei" : ""), zx, zy);
        r.animate([{ transform: "translate(-50%,-50%) scale(.4)", opacity: 0.95 },
          { transform: `translate(-50%,-50%) scale(${i ? 2.4 : 1.7})`, opacity: 0 }],
        { duration: 520, delay: v, easing: "ease-out", fill: "forwards" });
        setTimeout(() => r.remove(), 700 + v);
      });
    }, dauer - 30);
  } else {
    const m = ebene("benny-flug klein", zx, zy);
    m.textContent = "✦";
    m.animate([{ transform: "translate(-50%,-50%) scale(.5)", opacity: 1 },
      { transform: "translate(-50%,-50%) translate(0,22px) scale(1.1)", opacity: 1, offset: 0.35 },
      { transform: "translate(-50%,-50%) translate(0,70px) scale(.7)", opacity: 0 }],
    { duration: 750, easing: "cubic-bezier(.3,0,.3,1)", fill: "forwards" });
    setTimeout(() => m.remove(), 800);
  }
}

// 6 Drücken fühlbar: große Knöpfe sinken ein, unter dem Finger blüht ein
// warmer Lichtfleck auf und verglimmt beim Loslassen. Nur opacity wird
// übergeblendet (Lichtfleck liegt fest auf ::after), der Innenschatten
// springt ohne Übergang - animierte Schatten ruckeln am Handy.
const DRUECK_SEL = "button.big, button.primary, .g-zeile, .es-link";
document.addEventListener("pointerdown", (e) => {
  const b = e.target.closest && e.target.closest(DRUECK_SEL);
  if (!b || b.disabled) return;
  const r = b.getBoundingClientRect();
  b.style.setProperty("--fx", (e.clientX - r.left) + "px");
  b.style.setProperty("--fy", (e.clientY - r.top) + "px");
  // ::after braucht einen Bezug; schon positionierte Knöpfe (fest/absolut)
  // behalten ihre Lage.
  if (getComputedStyle(b).position === "static") b.classList.add("drueck-rel");
  clearTimeout(b._drueckZeit);
  b.classList.add("drueck-licht", "gedrueckt");
}, { capture: true, passive: true });
["pointerup", "pointercancel"].forEach((ev) => document.addEventListener(ev, () => {
  document.querySelectorAll(".gedrueckt").forEach((b) => {
    b.classList.remove("gedrueckt");
    b._drueckZeit = setTimeout(() => b.classList.remove("drueck-licht", "drueck-rel"), 450);
  });
}, { capture: true, passive: true }));

function dranBlitz() {
  document.querySelectorAll(".dran-blitz").forEach((n) => n.remove());
  const n = el(`<div class="dran-blitz" aria-hidden="true"></div>`);
  document.body.appendChild(n);
  setTimeout(() => n.remove(), 1800);
}

// SL: kurzer Doppelton, wenn eine NEUE Spieler-Anfrage eintrifft (nichts verpassen).
function checkRequestAlert() {
  if (App.role !== "gm" || !App.state) return;
  const ids = new Set((App.state.requests || []).map((r) => r.id));
  const prev = App._prevReqIds || new Set();
  let isNew = false;
  ids.forEach((id) => { if (!prev.has(id)) isNew = true; });
  if (isNew && App._reqInit) { playBeep(880, 90); setTimeout(() => playBeep(1170, 110), 120); }
  App._prevReqIds = ids;
  App._reqInit = true;
}

// Rundenzähler: „Runde 3" gut sichtbar - beim SL in der Leiste unten, beim
// Spieler oben rechts. Wechselt die Runde, pulsiert er einmal kurz (nur beim
// ersten Zeichnen nach dem Wechsel, sonst würde jedes Update ihn neu anstoßen).
function rundenZaehler(s) {
  if (!s || !s.round) return "";
  const neu = App._gezeigteRunde !== undefined && App._gezeigteRunde !== s.round;
  App._gezeigteRunde = s.round;
  return `<span class="runden-zaehler${neu ? " neu" : ""}" title="Aktuelle Kampfrunde">Runde <b>${rollZahl("runde", s.round)}</b></span>`;
}

// Wer kommt nach dem aktiven Akteur dran? Pausierte, ausgeschiedene, schon
// fertige, abwartende und kartenlose Figuren werden uebersprungen - genau wie
// am Server (_kann_dran_sein), sonst kündigte die Leiste jemand anderen an,
// als dann drankam. (SL-Leiste „danach:" und „Gleich bist du dran" am Handy.)
function naechsterAkteur(s) {
  if (!s || !s.activeId) return null;
  const platz = s.combatants.findIndex((c) => c.id === s.activeId);
  if (platz < 0) return null;
  // Teilt der Aktive eine Gruppenkarte, sind die übrigen Mitglieder nicht
  // „danach" - sie handeln gerade mit.
  const gruppe = new Set(kartenGruppeVon(s.combatants[platz]).map((x) => x.id));
  return s.combatants.slice(platz + 1).find((c) => !gruppe.has(c.id) && !c.benched && !(c.status || {}).out && !c.done
    && !c.held && (c.card || s.round === 0)) || null;
}

// „Ork 11" -> „Ork" (wie _grundname am Server).
function grundname(name) {
  const m = /^(.*?)\s+(\d+)$/.exec(String(name || "").trim());
  return m ? m[1] : String(name || "").trim();
}
// Gruppenkarte (optional): Statisten derselben Seite mit gleichem Namen, die
// dieselbe Karte halten, handeln gemeinsam. Ohne Schalter: jeder für sich.
function kartenGruppeVon(c) {
  const s = App.state;
  if (!c || !s || !s.gruppenKarte || !c.card || c.kind !== "npc" || c.isWildCard) return c ? [c] : [];
  const g = grundname(c.name);
  return s.combatants.filter((x) => x.card && x.card.id === c.card.id && x.kind === "npc"
    && !x.isWildCard && !!x.ally === !!c.ally && grundname(x.name) === g);
}
// Wer darf fürs Erholen einen Benny ausgeben - und woher kommt er?
// Nur Wild Cards. Gegner-Wild-Cards zahlen aus dem SL-Pool, alle anderen selbst.
function bennyQuelle(c) {
  if (!c || !c.isWildCard || !funktionAn("bennies")) return null;
  const feind = c.kind === "npc" && !c.ally;
  return { feind, n: feind ? ((App.state && App.state.slBennies) || 0) : (c.bennies || 0) };
}
// Parade / Robustheit / Panzer: bei NSC aus der Vorlage, bei Spielern aus dem
// Charakterbogen (eingetragen oder - wie dort - aus Kämpfen/Konstitution gerechnet).
function kampfwerte(c) {
  if (!c) return {};
  if (c.kind !== "npc" && c.bogen) {
    const b = c.bogen;
    const zahl = (v) => { const n = parseInt(v, 10); return isNaN(n) ? null : n; };
    let p = zahl(b.parade), r = zahl(b.robustheit);
    try { if (p === null) p = autoParade(b); if (r === null) r = autoRobustheit(b); } catch { /* unvollständig */ }
    return { p, r, panzer: zahl(b.panzer) };
  }
  return { p: c.parade ?? null, r: c.robustheit ?? null, panzer: c.panzer ?? null };
}
function kampfwerteText(c) {
  const w = kampfwerte(c);
  const teile = [];
  if (w.p != null) teile.push(`P ${w.p}`);
  if (w.r != null) teile.push(`R ${w.r}${w.panzer ? `(${w.panzer})` : ""}`);
  return teile.join(" · ");
}
// Eingabefelder Parade/Robustheit/Panzer für die Formulare.
function kampfwerteFelder(prefix, c) {
  const feld = (k, titel, hilfe) => `<label class="field kampfwert"><span>${titel}</span>
    <input id="${prefix}-${k}" type="number" min="0" max="30" inputmode="numeric" value="${c && c[k] != null ? c[k] : ""}" title="${hilfe}"></label>`;
  return `<div class="row tight kampfwerte-felder">
    ${feld("parade", "Parade", "z. B. 6")}
    ${feld("robustheit", "Robustheit", "Gesamtwert inkl. Panzer, z. B. 8")}
    ${feld("panzer", "davon Panzer", "nur zur Anzeige: 8(2)")}
  </div>
  <label class="field spielwerte-feld"><span>📜 Spielwerte (Spickzettel, nur SL)</span>
    <textarea id="${prefix}-spielwerte" rows="5" maxlength="3000"
      placeholder="Attribute: GE W6, VE W4, WI W6, ST W8, KO W8&#10;Fertigkeiten: Kämpfen W8, Einschüchtern W6&#10;• Kurzschwert: St+W6&#10;• Zäh: +1 Robustheit">${esc((c && c.spielwerte) || "")}</textarea></label>`;
}
function kampfwerteLesen(prefix) {
  const w = {};
  ["parade", "robustheit", "panzer", "spielwerte"].forEach((k) => { const el = $(`${prefix}-${k}`); w[k] = el ? el.value : ""; });
  return w;
}

// SL: abgelaufene Dauer-Effekte kurz einblenden (nur neue, nicht beim Laden).
function checkEffektMeldungen() {
  if (App.role !== "gm" || !App.state) return;
  const liste = App.state.effektMeldungen || [];
  const gesehen = App._effektGesehen || new Set();
  if (App._effektInit) {
    liste.filter((m) => !gesehen.has(m.id)).forEach((m, i) =>
      setTimeout(() => toast((m.icon || "⏱") + " " + m.text), i * 1600));
  }
  App._effektGesehen = new Set(liste.map((m) => m.id));
  App._effektInit = true;
}

// Spieler: Vibration + Ton, wenn man dran wird (abschaltbar, pro Handy gemerkt).
function checkTurnNotify() {
  const s = App.state;
  if (!s || App.role === "gm") return;
  const mine = myCombatant();
  const myTurn = !!(mine && s.activeId === mine.id && s.phase === "running");
  if (myTurn && !App._prevMyTurn && App._turnInit && localStorage.getItem("notifyTurn") !== "off") {
    try { if (navigator.vibrate) navigator.vibrate([130, 70, 130]); } catch { /* ignore */ }
    playBeep(660, 150); setTimeout(() => playBeep(990, 170), 170);
  }
  // Wer dran ist, soll es auch SEHEN: nach oben springen, egal wo im Handy
  // gerade gescrollt wurde. Läuft unabhängig vom Ton/Vibration - die kann man
  // abschalten, verpassen darf man seinen Zug trotzdem nicht.
  if (myTurn && !App._prevMyTurn && App._turnInit) {   // (Spieler-Ansicht)
    dranBlitz();
    momentZeigen(zugMoment, 1500);
    // Erst nach dem Neuzeichnen springen, sonst zielt es auf die alte Seite.
    setTimeout(() => {
      try { window.scrollTo({ top: 0, behavior: "smooth" }); } catch { /* s. u. */ }
      // Nachfassen: manche Browser ignorieren "smooth" KOMMENTARLOS - kein
      // Fehler, es passiert nur nichts. Deshalb kurz darauf nachsehen und
      // notfalls hart springen. Lieber ruckartig oben als gar nicht.
      setTimeout(() => { if (window.scrollY > 0) window.scrollTo(0, 0); }, 450);
    }, 60);
  }
  // Vorwarnung: man ist als Naechster dran -> einmal kurz vibrieren (leiser
  // als beim eigenen Zug), damit man das Handy schon mal in die Hand nimmt.
  const binNaechster = !!(mine && !myTurn && !mine.benched && (naechsterAkteur(s) || {}).id === mine.id
    && s.phase !== "idle");
  if (binNaechster && !App._prevNaechster && App._turnInit && localStorage.getItem("notifyTurn") !== "off") {
    try { if (navigator.vibrate) navigator.vibrate(90); } catch { /* ignore */ }
  }
  App._prevNaechster = binNaechster;
  App._prevMyTurn = myTurn;
  App._turnInit = true;
}
