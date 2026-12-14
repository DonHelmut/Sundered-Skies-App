// Spielabend-Protokolle: der SL fügt das fertige Protokoll ein (aus Claude,
// Prompt kommt aus dem Aufnahme-Panel) und gibt es frei, wann ER will. Die
// Spieler lesen es am Handy hinter einem eigenen 📜 neben dem ⚙ (Kalle,
// 31.10.2026: „eigenes Protokoll-Zeichen wie die Einstellungen, zum Aufklappen").
// Teil der Client-Logik (Liste der Dateien oben in app.js). Lädt nach
// aktionen.js, vor start.js – beim Laden läuft hier nichts, was später kommt.
//
// Im Zustand stehen nur Titel und Stand, der Text kommt einzeln über
// /api/protokoll/<id> (1–2 Seiten je Abend gingen sonst mit JEDEM Update an
// jedes Handy). Gemerkt pro Gerät: welcher Stand schon gelesen ist (Punkt am 📜).

const Prot = {
  texte: {},            // id -> { stand, text, name, datum }
  laedt: {},            // id -> Stand, der gerade geholt wird
  offen: false,         // Lesefenster (Spieler und SL-Vorschau)
  auf: new Set(),       // aufgeklappte Abende im Lesefenster
  entwurf: null,        // SL: { id|null, name, text } im Einfüge-Fenster
  chronik: false,       // Lesefenster zeigt alle Abende am Stück (📖 Chronik)
};
// Schriftgröße beim Lesen (Studio-Runde Notizen, 16.11.2026, Vorschlag 7):
// am Handy liest man zwei Seiten am Stück - A−/A+ in vier Stufen, pro Gerät
// gemerkt.
const PROT_SCHRIFT = [0.92, 1.02, 1.14, 1.28];
function protSchrift() {
  let i = 1;
  try { i = Number(localStorage.getItem("protSchrift") ?? 1); } catch { /* privat */ }
  return Number.isInteger(i) && i >= 0 && i < PROT_SCHRIFT.length ? i : 1;
}
function protSchriftKnoepfe() {
  const i = protSchrift();
  return `<span class="pt-schrift nicht-drucken" role="group" aria-label="Schriftgröße">
    <button type="button" class="ghost small" data-act="prot-schrift" data-d="-1"${i === 0 ? " disabled" : ""} aria-label="Schrift kleiner" title="Schrift kleiner">A−</button>
    <button type="button" class="ghost small" data-act="prot-schrift" data-d="1"${i === PROT_SCHRIFT.length - 1 ? " disabled" : ""} aria-label="Schrift größer" title="Schrift größer">A+</button></span>`;
}

function protokollListe() {
  return (App.state && App.state.protokolle) || [];
}

// Text holen, wenn er fehlt oder sich geändert hat (SL hat nachgebessert).
function protokollText(p) {
  const da = Prot.texte[p.id];
  if (da && da.stand === p.stand) return da;
  if (Prot.laedt[p.id] !== p.stand) {
    Prot.laedt[p.id] = p.stand;
    fetch(`/api/protokoll/${encodeURIComponent(p.id)}`, { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (d) { Prot.texte[p.id] = d; render(); } })
      .catch(() => { /* offline - beim nächsten Zeichnen neu versuchen */ })
      .finally(() => { delete Prot.laedt[p.id]; });
  }
  return da || null;
}

function protokollDatum(d) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d || "");
  return m ? `${m[3]}.${m[2]}.${m[1]}` : "";
}

// Claude schreibt Markdown (Überschriften, Fett, Listen). Ein kleiner,
// sicherer Umsetzer: erst ALLES escapen, dann nur diese Formen erkennen –
// fremdes HTML im eingefügten Text wird so nie ausgeführt.
function protokollHtml(text) {
  const inline = (s) => esc(s)
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/(^|[\s(])[*_]([^*_\s][^*_]*?)[*_](?=[\s).,;:!?]|$)/g, "$1<i>$2</i>");
  const raus = [];
  let absatz = [], liste = null;
  const absatzZu = () => { if (absatz.length) raus.push(`<p>${absatz.join("<br>")}</p>`); absatz = []; };
  const listeZu = () => { if (liste) raus.push(`<${liste.tag}>${liste.punkte.join("")}</${liste.tag}>`); liste = null; };
  // Gemini hängt Zitiermarken an („[cite_start]…[cite: 12]") - auch wenn der
  // Prompt es verbietet, rutschen sie mal durch. Beim Anzeigen weg damit.
  String(text || "").replace(/\[cite(?:_start|_end)?(?::[^\]]*)?\]/g, "").split("\n").forEach((roh) => {
    const z = roh.trim();
    let m;
    if (/^```/.test(z)) return;   // Code-Block drumherum (Gemini) - Inhalt normal zeigen
    if (!z) { absatzZu(); listeZu(); return; }
    if ((m = /^(#{1,4})\s+(.*)$/.exec(z))) {
      absatzZu(); listeZu();
      raus.push(`<div class="pt-h${Math.min(m[1].length, 3)}">${inline(m[2].replace(/#+$/, "").trim())}</div>`);
    } else if (/^(-{3,}|\*{3,}|_{3,})$/.test(z)) {
      absatzZu(); listeZu(); raus.push("<hr>");
    } else if ((m = /^[-*•]\s+(.*)$/.exec(z)) || (m = /^\d+[.)]\s+(.*)$/.exec(z))) {
      absatzZu();
      const tag = /^\d/.test(z) ? "ol" : "ul";
      if (liste && liste.tag !== tag) listeZu();
      if (!liste) liste = { tag, punkte: [] };
      liste.punkte.push(`<li>${inline(m[1])}</li>`);
    } else if ((m = /^>\s?(.*)$/.exec(z))) {
      absatzZu(); listeZu(); raus.push(`<blockquote>${inline(m[1])}</blockquote>`);
    } else {
      listeZu(); absatz.push(inline(z));
    }
  });
  absatzZu(); listeZu();
  return raus.join("");
}

// --- Spieler: 📜 neben dem ⚙ ---------------------------------------------------

function protokollGelesen() {
  try { return Number(localStorage.getItem("protokollGelesen") || 0); } catch { return 0; }
}
function protokollNeuster() {
  return protokollListe().reduce((m, p) => Math.max(m, p.stand || 0), 0);
}

const protKnopf = document.createElement("button");
protKnopf.id = "protokoll-knopf";
protKnopf.type = "button";
protKnopf.innerHTML = symbolSvg("scroll-text");   // Linien-Symbol wie überall (symbole.js)
protKnopf.title = "Chronik der Abende";
protKnopf.hidden = true;
protKnopf.addEventListener("click", (e) => {
  e.stopPropagation();
  Prot.offen = !Prot.offen;
  Prot.wasBisher = false;
  if (Prot.offen) protokollOeffnen();
  render();
});

function protokollAutoStand() {
  try { return Number(localStorage.getItem("protokollAuto") || 0); } catch { return 0; }
}

function protokollOeffnen() {
  // Beim ersten Öffnen den neuesten Abend aufklappen.
  const erst = protokollListe()[0];
  if (erst && !Prot.auf.size) Prot.auf.add(erst.id);
  try { localStorage.setItem("protokollGelesen", String(protokollNeuster())); } catch { /* privates Fenster */ }
}

// Von render() nach jedem Zeichnen aufgerufen.
function protokollKnopfAuffrischen() {
  // Gleich hinter dem ⚙ einhängen (die Leiste läuft von rechts nach links).
  // Erst hier: das ⚙ legt start.js an, das NACH dieser Datei lädt.
  const gear = document.getElementById("skin-gear");
  if (!protKnopf.isConnected && gear) gear.after(protKnopf);
  const zeigen = App.role === "player" && protokollListe().length > 0;
  protKnopf.hidden = !zeigen;
  if (!zeigen && App.role === "player") Prot.offen = false;
  // „Was bisher geschah" (Kalle 02.11.2026): ein neu freigegebenes Protokoll
  // geht einmal von selbst auf - aber nur, wenn gerade kein Kampf läuft
  // (App.kampfRuhe, spieler.js). Mitten im Kampf bleibt es beim Punkt am 📜.
  // Nicht, solange nach einem Neustart „Fortsetzen?" wartet: der vorläufige
  // Stand hat keine Karten, sah wie Ruhe aus - mitten im Kampf ging an jedem
  // Handy die Chronik auf und lag nach dem Fortsetzen über den Knöpfen
  // (CI 14.12.2026, test_wegstecken_neustart_offline).
  if (zeigen && !Prot.offen && App.joined && App.kampfRuhe && !(App.state && App.state.hasSavedSession)
      && protokollNeuster() > protokollGelesen() && protokollNeuster() > protokollAutoStand()) {
    try { localStorage.setItem("protokollAuto", String(protokollNeuster())); } catch { /* privates Fenster */ }
    Prot.offen = true;
    Prot.wasBisher = true;
    Prot.auf = new Set();
    protokollOeffnen();
    setTimeout(render, 0);
  }
  // Fenster offen = gelesen; sonst der Punkt, sobald etwas neu freigegeben ist.
  if (zeigen && Prot.offen && protokollNeuster() > protokollGelesen()) protokollOeffnen();
  protKnopf.classList.toggle("neu", zeigen && !Prot.offen && protokollNeuster() > protokollGelesen());
  protKnopf.classList.toggle("on", Prot.offen);
}

// --- 📖 Chronik: alle Abende am Stück -------------------------------------------
// Kalle 10.11.2026: die ganze Kampagne zum Durchlesen, neueste zuerst. Vorher
// musste man jeden Abend einzeln aufklappen - wer zwei Wochen fehlte oder neu
// dazukommt, las sich die Geschichte nie zusammen. Kapitelnummern zählen vom
// ersten Abend an (das oberste Kapitel hat die höchste Nummer).
// Der SL sieht auch nicht freigegebene (markiert) und kann drucken/als PDF
// sichern; die Spieler bekommen ohnehin nur Freigegebenes vom Server.

// Claude setzt oben „# Titel" - in der Chronik steht der Titel schon als
// Kapitelüberschrift, doppelt sähe es aus wie ein Fehler.
function chronikText(text, name) {
  const zeilen = String(text || "").split("\n");
  const i = zeilen.findIndex((z) => z.trim());
  const m = i >= 0 ? /^#{1,4}\s+(.*)$/.exec(zeilen[i].trim()) : null;
  const gleich = (a, b) => a.replace(/[*#]/g, "").trim().toLowerCase() === b.trim().toLowerCase();
  if (m && gleich(m[1], name || "")) zeilen.splice(0, i + 1);
  return zeilen.join("\n");
}

function protokollChronikHtml() {
  const liste = protokollListe();
  const n = liste.length;
  let fehlt = 0;
  const kapitel = liste.map((p, i) => {
    const t = protokollText(p);
    if (!t) fehlt++;
    return `<section class="chr-kapitel" id="chr-${esc(p.id)}">
      <div class="chr-kopf"><div class="chr-orn" aria-hidden="true">✦</div><div class="chr-nr">Kapitel ${n - i}${p.datum ? ` · ${protokollDatum(p.datum)}` : ""}${
        App.role === "gm" && !p.freigegeben ? ` · <span class="nicht-drucken">nur du</span>` : ""}</div>
        <div class="chr-titel">${esc(p.name)}</div></div>
      ${t ? `<div class="pt-text">${protokollHtml(chronikText(t.text, p.name))}</div>` : `<div class="muted small pt-text">Lädt …</div>`}
    </section>`;
  }).join("");
  // Sprungmarken erst ab vier Abenden - darunter sieht man ohnehin alles.
  const marken = n >= 4 ? `<div class="chr-marken nicht-drucken">${liste.map((p, i) =>
    `<button type="button" class="ghost small" data-act="prot-sprung" data-id="${esc(p.id)}">${n - i} ${esc(p.name)}</button>`).join("")}</div>` : "";
  return `<div class="protokoll-hg" data-act="prot-zu">
    <div class="protokoll-fenster breit panel chronik" data-act="" data-scroll-merk="chronik" style="--pt-gr:${PROT_SCHRIFT[protSchrift()]}rem">
      <div class="pt-titelzeile">${App.role === "player" ? zurueckKnopf("prot-zu") : ""}<strong>📖 Chronik</strong>
        <span class="row tight nicht-drucken chr-knoepfe">${protSchriftKnoepfe()}
          ${App.role === "gm" ? `<button class="ghost small" data-act="prot-drucken"${fehlt ? " disabled" : ""} title="Drucken oder als PDF sichern (im Druckfenster „Als PDF speichern“ wählen)">🖨 Drucken / PDF</button>` : ""}
          <button class="ghost small" data-act="prot-einzeln" title="Zurück zur Liste der Abende">☰ Einzeln</button>
          ${App.role === "player" ? "" : `<button class="ghost small" data-act="prot-zu">Schließen</button>`}</span></div>
      <div class="muted small chr-zahl">${n} ${n === 1 ? "Abend" : "Abende"} · der neueste zuerst</div>
      ${marken}
      ${kapitel}
    </div></div>`;
}

// Chronik als Buch (Werktags-Vorschläge 08.12.2026, C – Kalle: „C ist gut"):
// Vorher eine schmale Liste „Abend 2: …  08.12.2026 ▸" – bis zum Text waren
// es drei Tipps, und der Titel stand im Text gleich noch einmal. Jetzt liegt
// der neueste Abend schon offen da wie ein Kapitel im Abenteuerbuch
// (römische Nummer, Initiale, Lesezeichen-Band), ältere stehen darunter als
// Medaillon mit ihrem ersten Satz - den erkennt man eher wieder als ein Datum.
const ROEMISCH = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"],
  [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
function roemisch(n) {
  let r = "";
  for (const [w, z] of ROEMISCH) while (n >= w) { r += z; n -= w; }
  return r || String(n);
}
// „Abend 2: Die Kupferklippe" → „Die Kupferklippe": die Nummer steht schon
// als „Kapitel II" darüber. Ohne Rest (nur „Abend 3") bleibt der Name.
function kapitelTitel(name) {
  const rest = String(name || "").replace(/^\s*abend\s*\d+\s*[:.–—-]\s*/i, "").trim();
  return rest || String(name || "");
}
// Erster Satz als Vorschau der zugeklappten Kapitel (ohne Markdown-Zeichen).
function kapitelAnfang(text, name) {
  const roh = chronikText(text, name).split("\n").map((z) => z.trim())
    .filter((z) => z && !/^(#|```|-{3,}|\*{3,})/.test(z)).join(" ")
    .replace(/\[cite[^\]]*\]/g, "").replace(/[*_>#]/g, "").replace(/\s+/g, " ").trim();
  const m = /^(.{12,}?[.!?…])(\s|$)/.exec(roh);
  return m ? m[1] : roh;
}

function protokollLeseHtml() {
  if (Prot.chronik && protokollListe().length) return protokollChronikHtml();
  const liste = protokollListe().filter((p) => App.role === "player" || p.freigegeben || Prot.auf.has(p.id));
  // Kapitelnummer zählt vom ersten Abend an (Liste steht neueste zuerst).
  const n = protokollListe().length;
  const nummer = new Map(protokollListe().map((p, i) => [p.id, n - i]));
  const abende = liste.map((p, i) => {
    const auf = Prot.auf.has(p.id);
    const t = protokollText(p);
    const nr = roemisch(nummer.get(p.id) || 1);
    const nurDu = App.role === "gm" && !p.freigegeben ? ` · <span class="buch-nurdu">nur du</span>` : "";
    if (!auf) {
      const anfang = t ? kapitelAnfang(t.text, p.name) : "";
      return `<div class="pt-abend buch-kap buch-zu">
        <button type="button" class="buch-zeile" data-act="prot-auf" data-id="${esc(p.id)}">
          <span class="buch-roem" aria-hidden="true">${nr}</span>
          <span class="buch-zt"><b>${esc(kapitelTitel(p.name))}</b><small>${anfang ? esc(anfang) : protokollDatum(p.datum)}${nurDu}</small></span>
          <span class="buch-pf" aria-hidden="true">›</span></button></div>`;
    }
    const inhalt = t ? `<div class="pt-text buch-text">${protokollHtml(chronikText(t.text, p.name))}</div>`
      : `<div class="muted small pt-text">Lädt …</div>`;
    return `<div class="pt-abend auf buch-kap buch-offen">${i === 0 ? `<span class="buch-band" aria-hidden="true"></span>` : ""}
      <button type="button" class="buch-kopf" data-act="prot-auf" data-id="${esc(p.id)}" title="Zuklappen">
        <span class="buch-nr">Kapitel ${nr}${nurDu}</span>
        <span class="buch-titel">${esc(kapitelTitel(p.name))}</span>
        ${p.datum ? `<span class="buch-dat">Abend vom ${protokollDatum(p.datum)}</span>` : ""}
        <span class="buch-orn" aria-hidden="true">✦</span></button>
      ${inhalt}</div>`;
  }).join("");
  return `<div class="protokoll-hg" data-act="prot-zu">
    <div class="protokoll-fenster panel buch-fenster" data-act="" data-scroll-merk="protokoll" style="--pt-gr:${PROT_SCHRIFT[protSchrift()]}rem">
      <div class="pt-titelzeile">${App.role === "player" ? zurueckKnopf("prot-zu") : ""}<strong>${Prot.wasBisher ? "Was bisher geschah" : "Chronik der Abende"}</strong>
        <span class="row tight chr-knoepfe">${protSchriftKnoepfe()}${App.role === "player" ? "" : `<button class="ghost small" data-act="prot-zu">Schließen</button>`}</span></div>
      ${abende || `<div class="muted small">Noch nichts freigegeben.</div>`}
      ${liste.length > 1 ? `<button type="button" class="ghost buch-stueck" data-act="prot-chronik">📖 Alles am Stück</button>` : ""}
    </div></div>`;
}

// --- SL: Panel + Einfüge-Fenster -----------------------------------------------

function renderProtokollPanel() {
  // Ruhige Zeilen (AAA-Runde 17.11.2026, Vorschlag 6): vorher vier Knöpfe je
  // Abend (Freigeben/Zurückziehen, Ansehen, ✎, 🗑). Jetzt: Tipp auf die Zeile =
  // lesen, rechts nur die Sichtbarkeit (der Schritt, den man wirklich braucht),
  // Bearbeiten/Löschen hinter ⋯. Die Nummer am Buchrücken zählt die Abende.
  const liste = protokollListe();
  // Liste steht neueste zuerst - umgedreht + stabil sortiert zählt auch zwei
  // Abende vom selben Tag richtig.
  const nach = [...liste].reverse().sort((x, y) => String(x.datum || "").localeCompare(String(y.datum || "")));
  const nr = new Map(nach.map((p, i) => [p.id, i + 1]));
  const zeilen = liste.map((p) => `<div class="pt-zeile pz${App.ptMenue === p.id ? " pop-offen" : ""}">
      <button type="button" class="pz-haupt" data-act="prot-ansehen" data-id="${esc(p.id)}" title="Lesen – so sehen es die Spieler">
        <span class="pz-buch" aria-hidden="true">${nr.get(p.id)}</span>
        <span class="pz-t"><b>${esc(p.name)}</b><small>${protokollDatum(p.datum)}</small></span></button>
      ${p.freigegeben
        ? `<button type="button" class="pz-sicht an" data-act="prot-frei" data-id="${esc(p.id)}" data-an="0" title="Die Spieler sehen es unter 📜 – klicken zum Zurückziehen">${symbolSvg("check")} Spieler sehen es</button>`
        : `<span class="pz-nurdu">nur du</span><button type="button" class="primary small pz-frei" data-act="prot-frei" data-id="${esc(p.id)}" data-an="1" title="Am Handy unter 📜 zeigen">Freigeben</button>`}
      <button type="button" class="bib-mehr pz-mehr${App.ptMenue === p.id ? " on" : ""}" data-act="prot-mehr" data-id="${esc(p.id)}" title="Bearbeiten, Löschen" aria-label="Mehr">⋯</button>
      ${App.ptMenue === p.id ? `<div class="bib-pop bib-pop-menue pz-pop" role="menu">
        <button type="button" class="km-zeile" data-act="prot-bearbeiten" data-id="${esc(p.id)}">${symbolSvg("pencil")} Bearbeiten</button>
        <div class="km-trenner"></div>
        <button type="button" class="km-zeile bib-loeschen" data-act="prot-loeschen" data-id="${esc(p.id)}">🗑 Löschen …</button></div>` : ""}
    </div>`).join("");
  return section("protokolle", "📜 Chronik der Abende", `
    <div class="row tight" style="flex-wrap:wrap; gap:6px">
      <button class="primary" data-act="prot-neu">＋ Protokoll einfügen</button>
      ${protokollListe().length ? `<button class="ghost" data-act="prot-chronik" title="Alle Abende am Stück lesen, drucken oder als PDF sichern">📖 Chronik</button>` : ""}
    </div>
    ${zeilen ? `<div class="pt-liste">${zeilen}</div>` : ""}
    <div class="muted small hilfe" style="margin-top:6px; line-height:1.5">
      Was Claude oder Gemini aus dem „📝 Prompt“ geschrieben hat, hier einfügen. Die Spieler
      sehen es erst nach „Freigeben“ – am Handy unter 📜 neben dem ⚙.
    </div>`);
}

function protokollEntwurfHtml() {
  const E = Prot.entwurf;
  return `<div class="protokoll-hg">
    <div class="protokoll-fenster breit panel protokoll-form">
      <div class="pt-titelzeile"><strong>📜 ${E.id ? "Protokoll bearbeiten" : "Protokoll einfügen"}</strong>
        <button class="ghost small" data-act="prot-abbrechen">Abbrechen</button></div>
      <label class="field"><span>Titel</span>
        <input id="prot-name" value="${esc(E.name)}" maxlength="80" placeholder="leer lassen = Titel aus dem Text (erste Zeile „# …“)"></label>
      <label class="field"><span>Text <small class="muted">(so wie Claude oder Gemini ihn geschrieben hat)</small></span>
        <textarea id="prot-text" rows="16" placeholder="Hier einfügen (Strg+V) …">${esc(E.text)}</textarea></label>
      <div class="row" style="gap:6px; flex-wrap:wrap; margin-top:8px">
        ${navigator.clipboard && navigator.clipboard.readText ? `<button class="ghost" data-act="prot-einfuegen" title="Text aus der Zwischenablage holen">📋 Aus Zwischenablage</button>` : ""}
        <span style="flex:1"></span>
        <button class="ghost" data-act="prot-speichern">Speichern</button>
        <button class="primary" data-act="prot-speichern" data-frei="1">Speichern &amp; freigeben</button>
      </div>
    </div></div>`;
}

// Von render() angehängt (im #app, damit Neuzeichnen es mitnimmt).
function protokollFensterHtml() {
  if (App.role === "gm" && Prot.entwurf) return protokollEntwurfHtml();
  if (Prot.offen) return protokollLeseHtml();
  return "";
}

// Drucken: nur die Chronik, schwarz auf weiß (style.css, body.chronik-druck).
// Die Klasse statt eines reinen @media print: sonst druckte auch Strg+P im
// laufenden Kampf plötzlich anders als bisher.
function chronikDrucken() {
  document.body.classList.add("chronik-druck");
  const fertig = () => { document.body.classList.remove("chronik-druck"); window.removeEventListener("afterprint", fertig); };
  window.addEventListener("afterprint", fertig);
  window.print();
}

document.addEventListener("input", (e) => {
  if (!Prot.entwurf || !e.target) return;
  if (e.target.id === "prot-name") Prot.entwurf.name = e.target.value;
  if (e.target.id === "prot-text") Prot.entwurf.text = e.target.value;
});

// Eigener Klick-Handler: alle Knöpfe heißen „prot-…", der große Handler in
// ereignisse.js kennt sie nicht.
document.addEventListener("click", async (e) => {
  // Das Fenster selbst trägt data-act="" – ein Klick hinein endet dort und
  // schließt nicht (nur der dunkle Hintergrund und „Schließen").
  const t = e.target.closest("[data-act]");
  if (!t || !t.dataset.act.startsWith("prot-")) return;
  const act = t.dataset.act, id = t.dataset.id;
  e.preventDefault();
  if (act === "prot-zu") { Prot.offen = false; Prot.wasBisher = false; Prot.chronik = false; render(); return; }
  if (act === "prot-chronik") { Prot.chronik = true; Prot.offen = true; Prot.wasBisher = false; render(); return; }
  if (act === "prot-einzeln") { Prot.chronik = false; render(); return; }
  if (act === "prot-sprung") {
    const ziel = document.getElementById(`chr-${id}`);
    if (ziel) ziel.scrollIntoView({ block: "start", behavior: "smooth" });
    return;
  }
  if (act === "prot-drucken") { chronikDrucken(); return; }
  if (act === "prot-schrift") {
    const i = Math.max(0, Math.min(PROT_SCHRIFT.length - 1, protSchrift() + Number(t.dataset.d || 0)));
    try { localStorage.setItem("protSchrift", String(i)); } catch { /* privat */ }
    render(); return;
  }
  if (act === "prot-auf") {
    if (Prot.auf.has(id)) Prot.auf.delete(id); else Prot.auf.add(id);
    render(); return;
  }
  if (App.role !== "gm") return;
  if (act === "prot-neu") {
    Prot.entwurf = { id: null, name: "", text: "" };
    render();
    const f = $("prot-text"); if (f) f.focus();
  } else if (act === "prot-abbrechen") {
    const E = Prot.entwurf;
    if (E && E.text.trim() && !E.id && !await frage("Eingefügten Text verwerfen?", "Verwerfen", true)) return;
    Prot.entwurf = null; render();
  } else if (act === "prot-einfuegen") {
    try {
      const txt = await navigator.clipboard.readText();
      if (txt && Prot.entwurf) { Prot.entwurf.text = txt; render(); }
      else hinweis("Die Zwischenablage ist leer.");
    } catch { hinweis("Kein Zugriff auf die Zwischenablage – einfach ins Feld klicken und Strg+V drücken."); }
  } else if (act === "prot-speichern") {
    const E = Prot.entwurf;
    if (!E || !E.text.trim()) { hinweis("Der Text ist noch leer."); return; }
    const aktion = { type: "protokoll_speichern", id: E.id || undefined, name: E.name, text: E.text };
    if (t.dataset.frei) aktion.freigegeben = true;
    gmAction(aktion);
    Prot.entwurf = null; render();
  } else if (act === "prot-mehr") {
    App.ptMenue = App.ptMenue === id ? null : id; render();
  } else if (act === "prot-frei") {
    gmAction({ type: "protokoll_freigeben", id, an: t.dataset.an === "1" });
  } else if (act === "prot-ansehen") {
    Prot.auf = new Set([id]); Prot.chronik = false; Prot.offen = true; render();
  } else if (act === "prot-bearbeiten") {
    App.ptMenue = null;
    const p = protokollListe().find((x) => x.id === id);
    if (!p) return;
    let d = null;
    try { d = await (await fetch(`/api/protokoll/${encodeURIComponent(id)}`, { cache: "no-store" })).json(); } catch { /* unten */ }
    if (!d || typeof d.text !== "string") { hinweis("Das Protokoll ließ sich nicht laden."); return; }
    Prot.entwurf = { id, name: d.name || p.name, text: d.text };
    render();
  } else if (act === "prot-loeschen") {
    App.ptMenue = null; render();
    const p = protokollListe().find((x) => x.id === id);
    if (await frage(`Protokoll „${p ? p.name : ""}" löschen?${p && p.freigegeben ? "\n\nDie Spieler sehen es dann auch nicht mehr." : ""}`, "Löschen", true)) {
      gmAction({ type: "protokoll_loeschen", id });
    }
  }
});

// ⋯-Menü der Protokoll-Zeile: Klick daneben / Esc schließt.
document.addEventListener("click", (e) => {
  if (!App.ptMenue || !e.target.isConnected || e.target.closest(".pz-pop, [data-act=prot-mehr]")) return;
  App.ptMenue = null; render();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && App.ptMenue) { App.ptMenue = null; render(); }
});
