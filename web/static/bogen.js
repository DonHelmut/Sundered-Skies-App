// Charakterbogen (Spickzettel) – rechnet mit, speichert beim Verlassen.
// Teil der Client-Logik (früher alles in app.js, aufgeteilt 01.10.2026).
// Klassische <script>-Dateien mit gemeinsamem globalem Bereich: Reihenfolge in
// index.html zählt (app.js zuerst, start.js zuletzt) – Code, der beim LADEN
// läuft, darf nur auf Dinge aus früheren Dateien zugreifen.

// ---------- Charakterbogen (Spickzettel) ----------
// Der Spieler pflegt ihn selbst (Stefan: „nur die Spieler tragen es ein").
// Vier Reiter wie ein kleiner Bogen. Bearbeitet wird ein Entwurf
// (App.bogenEntwurf); erst „Speichern" schickt ihn an den Server.
// Vorschläge fürs Eingabefeld - frei tippbar bleibt es trotzdem, damit auch
// „W6+2" oder „W8-1" gehen (der Server prüft und schreibt es einheitlich).
const WUERFEL = ["W4", "W6", "W8", "W10", "W12", "W12+1", "W12+2"];
const ATTRIBUTE = [["ge", "GE", "Geschicklichkeit"], ["ve", "VE", "Verstand"], ["wi", "WI", "Willenskraft"],
  ["st", "ST", "Stärke"], ["ko", "KO", "Konstitution"]];
const BOGEN_REITER = [["kampf", "Kampf"], ["werte", "Werte"], ["talente", "Talente"], ["zeug", "Ausrüstung"]];

function leererBogen() {
  return { parade: "", robustheit: "", panzer: "", tempo: "", rennen: "",
    attribute: { ge: "", ve: "", wi: "", st: "", ko: "" },
    fertigkeiten: [], waffen: [], talente: [], handicaps: [], ausruestung: [], foto: "" };
}
function bogenVon(c) {
  const b = c && c.bogen;
  return b ? { ...leererBogen(), ...JSON.parse(JSON.stringify(b)) } : leererBogen();
}
function bogenIstLeer(b) {
  return !b.parade && !b.robustheit && !b.tempo && !b.waffen.length && !b.fertigkeiten.length
    && !Object.values(b.attribute).some(Boolean) && !b.talente.length && !b.handicaps.length && !b.ausruestung.length
    && !b.foto;
}
// platz: Rennen ist nur ein Würfel - „6 oder 6+2" wurde dort am Handy zu „6 oder" abgeschnitten.
const wuerfelWahl = (pfad, wert, breite, platz) =>
  `<input class="wuerfel-feld" list="wuerfel-vorschlaege" data-bogen="${pfad}" value="${esc(wert || "")}" placeholder="${platz || "6 oder 6+2"}" inputmode="text"${breite ? ` style="width:${breite}"` : ""}>`;
// Gleiche Grenzen wie der Server (_bogen_sauber) - sonst schnitt er nach dem
// Speichern still ab, und keiner merkte es beim Tippen (Nachtlauf 3, 16.12.2026).
const BOGEN_MAX = { parade: 6, robustheit: 6, panzer: 6, tempo: 6, name: 60, fertigkeit: 40, schaden: 30, info: 120 };
const bogenFeld = (pfad, wert, platz, breite) =>
  `<input data-bogen="${pfad}" value="${esc(wert || "")}" placeholder="${esc(platz || "")}" maxlength="${BOGEN_MAX[pfad.split(".").pop()] || 60}"${breite ? ` style="width:${breite}"` : ""}>`;

function renderBogen(mine) {
  if (!mine) return "";
  const reiter = App.bogenReiter || "kampf";
  const edit = !!App.bogenEntwurf;
  const b = edit ? App.bogenEntwurf : bogenVon(mine);
  const leiste = bogenReiterLeiste(reiter, "bogen-reiter");
  let inhalt;
  if (reiter === "foto" && !(bogenIstLeer(b) && !edit && !(mine.talents || []).length)) {
    // Das Foto wird sofort gespeichert (kein Entwurf) - darum hier auch beim
    // Bearbeiten kein „Speichern", nur zurück zu den anderen Reitern.
    return section("bogen", "📜 Mein Charakter", `<div class="bogen">${leiste}${bogenFotoEigenHtml(b)}${edit
      ? `<div class="row" style="margin-top:10px; gap:8px"><button class="primary" data-act="bogen-speichern" data-zurueck>✓ Speichern</button>
         <button class="ghost" data-act="bogen-abbrechen">Abbrechen</button></div>` : ""}</div>`);
  }
  // Ganz leerer Bogen: EIN Knopf statt Reiter + Erklärtext + Regeltipp (Kalle,
  // 25.10.2026) - das nahm am Handy einen halben Bildschirm für „nichts da".
  // Seit 11.11.2026 auch ohne zweiten Knopf „Foto vom Papierbogen": das Foto
  // ist ein Reiter im Bogen, der Knopf öffnet ihn.
  // Seit 14.11.2026 (Studio-Runde 2 Vorschlag 5, Kalle): ein richtiger
  // Leerzustand statt einsamem Knopf – Symbol, ein Satz, zwei Wege (Werte
  // tippen oder Papierbogen fotografieren). Bleibt kompakt, kein Erklärtext.
  if (!edit && bogenIstLeer(b) && !(mine.talents || []).length) {
    return `<div class="panel bogen-leer">
      <div class="leer-sym">${symbolSvg("scroll-text")}</div>
      <div class="leer-titel">Dein Charakterbogen</div>
      <div class="leer-knoepfe">
        <button class="primary" data-act="bogen-bearbeiten">✏ Werte eintragen</button>
        <button class="ghost" data-act="bogen-bearbeiten" data-reiter="foto">📷 Foto vom Papierbogen</button>
      </div>
      </div>`;
  }
  if (!edit && bogenIstLeer(b) && reiter !== "talente" && reiter !== "foto") {
    inhalt = `<div class="muted small" style="padding:6px 0">Noch leer. Tippe auf <b>✎ Bearbeiten</b> und trag deine Werte ein – dann hast du sie im Kampf immer griffbereit.</div>`;
    if (reiter === "kampf") inhalt += regelTipp(b);
    return section("bogen", "📜 Mein Charakter", `<div class="bogen">${leiste}${inhalt}<div class="row" style="margin-top:8px"><button class="ghost small" data-act="bogen-bearbeiten">✎ Bearbeiten</button></div></div>`);
  } else if (!edit) {
    inhalt = bogenLesenHtml(b, mine, reiter);
  } else if (reiter === "kampf") {
    inhalt = `<div class="bogen-raster">
           <label title="Leer lassen: 2 + halbes Kämpfen">Parade ${bogenFeld("parade", b.parade, autoParade(b) !== null ? `auto ${autoParade(b)}` : "z. B. 7", "4.5em")}</label>
           <label title="Leer lassen: 2 + halbe Konstitution + Panzer">Robustheit ${bogenFeld("robustheit", b.robustheit, autoRobustheit(b) !== null ? `auto ${autoRobustheit(b)}` : "z. B. 8", "4.5em")}</label>
           <label>davon Panzer ${bogenFeld("panzer", b.panzer, "z. B. 2", "4.5em")}</label>
           <label>Tempo ${bogenFeld("tempo", b.tempo, "z. B. 6", "4.5em")}</label>
           <label>Rennen ${wuerfelWahl("rennen", b.rennen, "4.5em", "z. B. 6")}</label>
         </div>
         <div class="bogen-titel">Waffen</div>
         ${b.waffen.map((w, i) => `<div class="waffe-block">
           <div class="bogen-reihe">
             <select data-bogen="waffen.${i}.art" title="Nahkampf oder Fernkampf">
               <option value="nah"${w.art !== "fern" ? " selected" : ""}>⚔ Nahkampf</option>
               <option value="fern"${w.art === "fern" ? " selected" : ""}>🏹 Fernkampf</option>
             </select>
             ${bogenFeld(`waffen.${i}.name`, w.name, "Name")}
             <button class="st-btn" data-act="bogen-weg" data-liste="waffen" data-i="${i}" title="Entfernen">✕</button>
           </div>
           <div class="bogen-reihe">
             ${bogenFeld(`waffen.${i}.fertigkeit`, w.fertigkeit, w.art === "fern" ? "Schießen" : "Kämpfen", "8em")}
             ${bogenFeld(`waffen.${i}.schaden`, w.schaden, w.art === "fern" ? "z. B. 2W6" : "z. B. St+W6", "7em")}
             ${bogenFeld(`waffen.${i}.info`, w.info, w.art === "fern" ? "Reichweite 12/24/48" : "Notiz, z. B. Parade +1")}
           </div>
         </div>`).join("")}
         <button class="ghost small" data-act="bogen-dazu" data-liste="waffen">+ Waffe</button>`;
  } else if (reiter === "werte") {
    inhalt = `<div class="attr-liste">${ATTRIBUTE.map(([k, kurz, lang]) =>
        `<div class="attr-zeile"><span>${lang} <span class="muted small">(${kurz})</span></span>
          ${wuerfelWahl(`attribute.${k}`, b.attribute[k])}</div>`).join("")}</div>
      <div class="muted small">Nur die Zahl reicht: <b>6</b> wird zu W6, <b>6+2</b> zu W6+2.</div>
      <div class="bogen-titel">Fertigkeiten</div>
      ${b.fertigkeiten.map((f, i) => `<div class="bogen-reihe">${bogenFeld(`fertigkeiten.${i}.name`, f.name, "z. B. Kämpfen")}${wuerfelWahl(`fertigkeiten.${i}.wert`, f.wert)}
            <button class="st-btn" data-act="bogen-weg" data-liste="fertigkeiten" data-i="${i}" title="Entfernen">✕</button></div>`).join("")}
      <button class="ghost small" data-act="bogen-dazu" data-liste="fertigkeiten">+ Fertigkeit</button>`;
  } else if (reiter === "talente") {
    // Initiative-Talente (Schnell, Kühler Kopf …) und Glück: wirken direkt aufs
    // Kartenziehen bzw. die Bennies - der Spieler hakt sie hier selbst an.
    const alle = App.state.talents || {};
    const te = App.talentEntwurf;
    const initEdit = Object.keys(alle).map((k) =>
        `<label class="talent-wahl"><input type="checkbox" data-talent="${k}"${te.talents.includes(k) ? " checked" : ""}> ${esc(alle[k].label)}</label>`).join("")
      + `<label class="talent-wahl"><input type="checkbox" data-talent="gluck"${te.gluck ? " checked" : ""}> Glück (+1 Benny)</label>`
      + `<label class="talent-wahl"><input type="checkbox" data-talent="grosses_gluck"${te.grosses_gluck ? " checked" : ""}> Großes Glück (+2)</label>`;
    inhalt = `<div class="bogen-titel">Initiative &amp; Glück</div>
      <div class="talent-raster">${initEdit}</div>
      <div class="bogen-titel">Talente</div>
      <textarea data-bogen="talente" rows="4" placeholder="Ein Talent pro Zeile">${esc(b.talente.join("\n"))}</textarea>
      <div class="bogen-titel">Handicaps</div>
      <textarea data-bogen="handicaps" rows="3" placeholder="Ein Handicap pro Zeile">${esc(b.handicaps.join("\n"))}</textarea>`;
  } else {
    inhalt = `<textarea data-bogen="ausruestung" rows="6" placeholder="Ein Gegenstand pro Zeile, z. B. Heiltrank ×3">${esc(b.ausruestung.join("\n"))}</textarea>`;
  }
  // Regel-Spickzettel nur im Kampf-Reiter und nicht beim Bearbeiten.
  if (reiter === "kampf" && !edit) inhalt += regelTipp(b);
  const knoepfe = edit
    ? `<div class="row" style="margin-top:10px; gap:8px"><button class="primary" data-act="bogen-speichern" data-zurueck>✓ Speichern</button>
         <button class="ghost" data-act="bogen-abbrechen">Abbrechen</button></div>`
    : `<div class="row" style="margin-top:8px"><button class="ghost small" data-act="bogen-bearbeiten">✎ Bearbeiten</button></div>`;
  return section("bogen", "📜 Mein Charakter", `<div class="bogen${edit ? " bogen-form" : ""}">${leiste}${inhalt}${knoepfe}${edit ? "" : ""}</div>`);
}

// Die Bögen der anderen am Tisch - sonst nur über das Token in den Zonen.
// Der Reiter „📷 Foto" kommt beim eigenen Bogen immer dazu (dort lädt man es
// hoch), bei fremden nur, wenn es ein Foto gibt.
function bogenReiterLeiste(reiter, act, mitFoto = true) {
  return `<div class="reiter">${BOGEN_REITER.concat(mitFoto ? [["foto", "📷 Foto"]] : []).map(([k, n]) =>
    `<button class="${k === reiter ? "an" : ""}" data-act="${act}" data-reiter="${k}">${n}</button>`).join("")}</div>`;
}

// Bogen nur ansehen - der eigene (ohne Bearbeiten) und der fremde (SL und
// Mitspieler, Kalle 05.10.2026: „sollen andere aber auch sehen können").
// ``c`` ist Figur oder Roster-Charakter: von dort kommen die Initiative-Talente.
function bogenLesenHtml(b, c, reiter) {
  if (reiter === "foto") return bogenFotoBildHtml(b) || `<div class="muted small" style="padding:6px 0">Kein Foto.</div>`;
  // Würfel-Bogen (Kalle 16.12.2026, Präfix wb-): Werte als Messing-Würfel in
  // Würfelform, Waffen als Karte „Treffen | Schaden". Sonst stand da eine
  // Textzeile („Kämpfen W10 + Wild-Würfel W6 gegen die Parade · Schaden
  // W8+W6"), die man mitten im Kampf erst lesen musste.
  if (reiter === "kampf") {
    const p = b.parade || autoParade(b), r = b.robustheit || autoRobustheit(b);
    const rText = String(r ?? ""), rKlammer = (rText.match(/\(([^)]*)\)/) || [])[1] || (b.panzer && !panzerSchonDrin(b) ? b.panzer : "");
    const med = (zahl, name, klein) => `<div class="wb-med"><b>${esc(String(zahl ?? "").trim() || "–")}${klein ? `<small>${esc(klein)}</small>` : ""}</b><span>${name}</span></div>`;
    return `<div class="wb-meds">${med(p, "Parade")}${med(rText.replace(/\s*\(.*\)/, ""), "Robustheit", rKlammer ? `(${rKlammer})` : "")}${med(b.tempo, "Tempo", b.rennen ? `+${b.rennen}` : "")}</div>
      ${b.waffen.map((w) => wbWaffeHtml(w, b)).join("")}`;
  }
  if (reiter === "werte") {
    return `<div class="wb-attr">${ATTRIBUTE.map(([k, , lang]) => `<div class="wb-a">${wbWuerfel(b.attribute[k], true)}<span>${lang}</span></div>`).join("")}</div>
      <div class="bogen-titel">Fertigkeiten</div>
      ${b.fertigkeiten.length
        ? `<div class="wb-fert">${b.fertigkeiten.map((f) => `<div class="wb-f"><span>${esc(f.name)}</span>${wbWuerfel(f.wert)}</div>`).join("")}</div>`
        : `<div class="muted small">–</div>`}`;
  }
  if (reiter === "talente") {
    const alle = App.state.talents || {};
    const initAnzeige = [
      ...(c.talents || []).map((t) => (alle[t] || {}).label || t),
      ...(c.gluck ? ["Glück"] : []), ...(c.grosses_gluck ? ["Großes Glück"] : []),
    ].map((n) => `<span class="tag">${esc(n)}</span>`).join("");
    return `<div class="bogen-titel">Initiative &amp; Glück</div>
      <div class="chips">${initAnzeige || `<span class="muted small">–</span>`}</div>
      <div class="bogen-titel">Talente</div>
      <div class="chips">${b.talente.map((t) => `<span class="tag">${esc(t)}</span>`).join("") || `<span class="muted small">–</span>`}</div>
      <div class="bogen-titel">Handicaps</div>
      <div class="chips">${b.handicaps.map((t) => `<span class="tag handicap">${esc(t)}</span>`).join("") || `<span class="muted small">–</span>`}</div>`;
  }
  return b.ausruestung.map((z) => `<div class="zeile2"><span>${esc(z)}</span></div>`).join("") || `<div class="muted small">–</div>`;
}

// --- 📷 Foto vom Papierbogen ---------------------------------------------------
// Kalle 10.11.2026 (Variante A: eigener Reiter im Bogen). Wer seinen Bogen auf
// Papier führt, tippt ihn nicht ab - also blieb „Mein Charakter" leer und der
// SL sah nichts. Ein Foto reicht zum Nachschauen; Werte eintragen geht
// weiterhin (dann rechnet die App mit). Sichtbar wie der Bogen: für einen
// selbst, den SL und die Mitspieler.
// 2400 px statt der üblichen 1600: auf einem Bogen muss man Kleingedrucktes
// noch lesen können, wenn man hineinzoomt.
const BOGEN_FOTO_KANTE = 2400;

function bogenFotoWahl(text, klasse) {
  return `<label class="${klasse} knopf-label bogen-foto-knopf">${text}
    <input type="file" accept="image/*" data-act="bfoto-wahl" style="display:none"></label>`;
}
function bogenFotoBildHtml(b) {
  if (!b.foto) return "";
  return `<button type="button" class="bogen-foto" data-act="bfoto-gross" data-url="${esc(b.foto)}" title="Groß ansehen">
    <img src="${esc(b.foto)}" alt="Foto vom Charakterbogen" loading="lazy"></button>`;
}
function bogenFotoEigenHtml(b) {
  if (App.bogenFotoLaedt) return `<div class="muted small" style="padding:10px 0">Foto wird hochgeladen …</div>`;
  if (!b.foto) {
    return `${bogenFotoWahl("📷 Foto aufnehmen oder auswählen", "primary")}`;
  }
  return `${bogenFotoBildHtml(b)}
    <div class="row tight" style="margin-top:8px; flex-wrap:wrap">
      ${bogenFotoWahl("📷 Neues Foto", "ghost small")}
      <button class="ghost small bad" data-act="bfoto-weg">🗑 Foto entfernen</button></div>`;
}

// Sofort speichern, ohne den Umweg über „Bearbeiten": der gespeicherte Bogen
// plus Foto. Läuft gerade ein Entwurf, bekommt er das Foto auch - sonst nähme
// „✓ Speichern" es gleich wieder weg.
function bogenFotoSetzen(url) {
  const mine = myCombatant();
  if (!mine) return;
  if (App.bogenEntwurf) App.bogenEntwurf.foto = url;
  gmActionOrPlayer({ type: "sheet_update", id: mine.id, bogen: { ...bogenVon(mine), foto: url } });
}
async function bogenFotoHochladen(file) {
  if (!file) return;
  App.bogenFotoLaedt = true; App.bogenReiter = "foto"; render();
  let fehler = "";
  try {
    const fd = new FormData();
    fd.append("file", await bildFuersHochladen(file, BOGEN_FOTO_KANTE));
    const res = await fetch("/api/upload", { method: "POST", body: fd });
    if (res.ok) bogenFotoSetzen((await res.json()).url);
    else fehler = res.status === 413 ? "Das Foto ist zu groß (max. 8 MB)." : res.status === 507 ? "Festplatte am Laptop ist voll." : "Upload fehlgeschlagen.";
  } catch { fehler = "Upload fehlgeschlagen."; }
  App.bogenFotoLaedt = false; render();
  if (fehler) hinweis(fehler);
}

// Groß ansehen: hängt wie die Dialoge an <body>, damit das Neuzeichnen (jedes
// Update vom Server) es nicht mitten im Lesen wegwischt. Antippen wechselt
// zwischen „ganze Seite" und „hineingezoomt, verschiebbar".
function bogenFotoGross(url) {
  const box = el(`<div class="foto-gross-hg" role="dialog" aria-modal="true">
    <button type="button" class="zurueck-knopf foto-gross-zu" data-zurueck><span aria-hidden="true">‹</span> Zurück</button>
    <div class="foto-gross-rahmen"><img src="${esc(url)}" alt="Foto vom Charakterbogen"></div></div>`);
  const zu = () => { box.remove(); document.removeEventListener("keydown", taste, true); };
  function taste(e) { if (e.key === "Escape") { e.stopImmediatePropagation(); zu(); } }
  box.addEventListener("click", (e) => {
    e.stopPropagation();
    if (e.target.tagName === "IMG") box.classList.toggle("zoom"); else zu();
  });
  document.addEventListener("keydown", taste, true);
  document.body.appendChild(box);
}

document.addEventListener("change", (e) => {
  const t = e.target;
  if (!t || !t.dataset || t.dataset.act !== "bfoto-wahl") return;
  const datei = t.files && t.files[0];
  t.value = "";                     // dasselbe Foto nochmal wählen können
  bogenFotoHochladen(datei);
});
document.addEventListener("click", async (e) => {
  const t = e.target.closest("[data-act^='bfoto-']");
  if (!t || t.dataset.act === "bfoto-wahl") return;
  e.preventDefault();
  if (t.dataset.act === "bfoto-gross") bogenFotoGross(t.dataset.url);
  else if (t.dataset.act === "bfoto-weg") {
    if (await frage("Foto vom Bogen entfernen?", "Entfernen", true)) bogenFotoSetzen("");
  }
});

// --- Fremde Bögen und Spielwerte ansehen (Blatt über allem) -----------------
// App.bogenAnsicht = { id, quelle: "kampf" | "roster" }. Spieler-Figuren
// zeigen ihren Bogen (Reiter wie am Handy), Gegner/Verbündete ihre
// Spielwerte aus der Bibliothek (Freitext). Gegner-Spielwerte bekommen die
// Handys gar nicht erst (Server streicht sie).
function bogenAnsichtFigur() {
  const a = App.bogenAnsicht;
  if (!a || !App.state) return null;
  const liste = a.quelle === "roster" ? App.state.roster : App.state.combatants;
  return (liste || []).find((x) => x.id === a.id) || null;
}
function hatBogen(c) {
  return !!(c && c.kind !== "npc" && c.bogen && !bogenIstLeer(bogenVon(c)));
}
function hatSpielwerte(c) {
  return !!(c && c.kind === "npc" && c.spielwerte);
}

// Freitext hübsch: „Attribute:" als Raster aus fünf Kacheln, „Fertigkeiten:"
// als Liste Name/Würfel (wie im Spielerbogen) - als Fließtext war das ein
// unaufgeräumter Block (Kalle). Sonst „Wort:" am Zeilenanfang fett und
// „•"/„-"/„*" als Punkt.
const ATTR_KURZ = { geschicklichkeit: "GE", verstand: "VE", willenskraft: "WI", stärke: "ST", staerke: "ST", konstitution: "KO" };
function spielwerteListe(rest) {
  // „Kämpfen W8, Schießen W6+1" -> [["Kämpfen", "W8"], ["Schießen", "W6+1"]]
  return rest.split(/[,;]/).map((t) => t.trim()).filter(Boolean).map((t) => {
    const m = /^(.*?)\s*(\d{0,2}[wWdD]\d{1,2}(?:\s*[+-]\s*\d+)?)$/.exec(t);
    return m && m[1] ? [m[1], m[2].replace(/\s+/g, "").replace(/^(\d*)[wdD]/, "$1W")] : [t, ""];
  });
}
function spielwerteHtml(text) {
  return String(text || "").split("\n").map((z) => z.trim()).filter(Boolean).map((z) => {
    const kopf = /^(attribute|fertigkeiten)\s*:\s*(.+)$/i.exec(z);
    if (kopf && /^a/i.test(kopf[1])) {
      const teile = spielwerteListe(kopf[2]);
      if (teile.every(([, w]) => w)) {
        return `<div class="sw-attr">${teile.map(([n, w]) =>
          `<div class="sw-attr-kachel"><span>${esc(ATTR_KURZ[n.toLowerCase()] || n)}</span><b>${esc(w)}</b></div>`).join("")}</div>`;
      }
    }
    if (kopf) {
      const teile = spielwerteListe(kopf[2]);
      return `<div class="bogen-titel">${esc(kopf[1])}</div><div class="fert">${teile.map(([n, w]) =>
        `<span>${esc(n)}</span><span class="w">${esc(w || "")}</span>`).join("")}</div>`;
    }
    // Nur eine Überschrift („Sonderfähigkeiten:") - wie die anderen Titel.
    const titel = /^([^:•*–-][^:]{1,29}):$/.exec(z);
    if (titel) return `<div class="bogen-titel">${esc(titel[1])}</div>`;
    const punkt = /^[•\-*–]\s*/.test(z);
    let t = esc(z.replace(/^[•\-*–]\s*/, ""));
    t = t.replace(/^([^:]{2,30}):/, "<b>$1:</b>");
    return `<div class="${punkt ? "sw-punkt" : "sw-zeile"}">${t}</div>`;
  }).join("");
}

function bogenAnsichtHtml() {
  const c = bogenAnsichtFigur();
  if (!c) { App.bogenAnsicht = null; return ""; }
  let inhalt;
  if (c.kind === "npc") {
    const werte = kampfwerteText(c);
    inhalt = `${werte ? `<div class="zeile2"><span>Kampfwerte</span><b>${esc(werte)}</b></div>` : ""}
      <div class="spielwerte">${c.spielwerte ? spielwerteHtml(c.spielwerte) : `<div class="muted small">Keine Spielwerte eingetragen.</div>`}</div>`;
  } else {
    const b = bogenVon(c);
    // Hat jemand nur das Foto (Papierbogen, nichts abgetippt): gleich das zeigen.
    const nurFoto = b.foto && bogenIstLeer({ ...b, foto: "" });
    let reiter = App.bogenAnsichtReiter || (nurFoto ? "foto" : "kampf");
    if (reiter === "foto" && !b.foto) reiter = "kampf";
    inhalt = bogenReiterLeiste(reiter, "bogen-ansicht-reiter", !!b.foto)
      + (bogenIstLeer(b) && reiter !== "talente" ? `<div class="muted small" style="padding:6px 0">Noch nichts eingetragen.</div>` : bogenLesenHtml(b, c, reiter));
  }
  const wer = c.kind === "npc" ? (c.ally ? "Verbündeter" : "Gegner") : (c.playerName && c.playerName !== c.name ? `gespielt von ${esc(c.playerName)}` : "Charakter");
  return `<div class="bogen-ansicht-hg" data-act="bogen-ansicht-zu">
    <div class="bogen-ansicht panel" data-act="">
      <div class="row spread" style="align-items:center; margin-bottom:8px">
        <div><strong>📜 ${esc(c.name)}</strong> <span class="muted small">${wer}</span></div>
        <button class="ghost small" data-act="bogen-ansicht-zu">Schließen</button>
      </div>
      <div class="bogen">${inhalt}</div>
    </div>
  </div>`;
}

// --- 🎲 Würfel-Bogen ----------------------------------------------------------
// Würfel in ihrer echten Form (W4 Dreieck … W12 Fünfeck), damit man am Tisch
// den richtigen greift, ohne zu lesen. Bonus („W8+1") als rotes Siegel.
const WB_FORM = {
  4: '<polygon points="20,3 37,35 3,35"/>',
  6: '<rect x="5" y="5" width="30" height="30" rx="5"/>',
  8: '<polygon points="20,2 38,20 20,38 2,20"/>',
  10: '<polygon points="20,2 37,16 20,38 3,16"/>',
  12: '<polygon points="20,2 38,15 31,37 9,37 2,15"/>',
};
let wbZaehler = 0;
function wbWuerfel(wert, gross) {
  const roh = String(wert || "").replace(/\s/g, "");
  const m = /^[wWdD](4|6|8|10|12)([+-]\d+)?$/.exec(roh);
  // Freitext („W8 (Elan)") nicht verschlucken – dann eben als Text.
  if (!m) return `<span class="wb-w wb-leer${gross ? " gross" : ""}">${esc(roh ? String(wert) : "–")}</span>`;
  const n = m[1], bonus = m[2] || "";
  // Eigene Verlaufs-id je Würfel: sonst verweisen alle auf den ersten, und
  // steckt der in einem versteckten Bereich, malt Chrome die Würfel leer.
  const id = `wbg${++wbZaehler}`;
  return `<span class="wb-w${gross ? " gross" : ""}" title="${esc(roh)}"><svg viewBox="0 0 40 40" aria-hidden="true">
    <defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3dc9a"/><stop offset=".55" stop-color="#c99a45"/><stop offset="1" stop-color="#8a6224"/></linearGradient></defs>
    <g class="wb-form" fill="url(#${id})">${WB_FORM[n]}</g><text x="20" y="${n === "4" ? 29 : 25}" text-anchor="middle">${n}</text></svg>${bonus ? `<i class="wb-bonus">${esc(bonus)}</i>` : ""}<span class="wb-text">W${n}${esc(bonus)}</span></span>`;
}
function wbWaffeHtml(w, b) {
  const fern = w.art === "fern";
  const fert = (name) => (b.fertigkeiten.find((f) => f.name.trim().toLowerCase() === String(name || "").trim().toLowerCase()) || {}).wert;
  const fw = fert(w.fertigkeit) || fert(fern ? "schießen" : "kämpfen") || fert(fern ? "schiessen" : "kaempfen");
  const und = '<i class="wb-und">+</i>';
  // „St+W6": Stärke-Würfel eingesetzt, „2W8": zwei Würfel nebeneinander.
  const schaden = String(w.schaden || "").split("+").map((t) => t.trim()).filter(Boolean).map((t) => {
    if (/^(st|str|stärke|staerke)$/i.test(t)) return b.attribute.st ? wbWuerfel(b.attribute.st) : `<b class="wb-plus">Stärke</b>`;
    const m = /^(\d*)[wWdD](4|6|8|10|12)$/.exec(t);
    if (m) return Array.from({ length: Math.min(parseInt(m[1] || "1", 10) || 1, 6) }, () => wbWuerfel("W" + m[2])).join(und);
    return `<b class="wb-plus">${esc(t)}</b>`;
  }).join(und);
  return `<div class="wb-waffe"><div class="wb-wkopf"><span class="wb-art">${fern ? "🏹" : "⚔"}</span><b>${esc(w.name)}</b>${w.info ? `<em>${esc(w.info)}</em>` : ""}</div>
    <div class="wb-wurf"><div class="wb-teil"><span class="wb-lab">Treffen</span><span class="wb-reihe">${fw ? wbWuerfel(fw) : `<b class="wb-plus">${esc(w.fertigkeit || (fern ? "Schießen" : "Kämpfen"))}</b>`}<span class="wb-wild">${wbWuerfel("W6")}</span></span><span class="wb-gegen">gegen <b>${fern ? "4" : "Parade"}</b></span></div>
    ${schaden ? `<div class="wb-teil"><span class="wb-lab">Schaden</span><span class="wb-reihe">${schaden}</span></div>` : ""}</div></div>`;
}

// „Womit würfle ich?" - aus den eigenen Werten für GENAU diese Waffe.
// Beispiel: „Kämpfen W8+1 + Wild-Würfel W6 gegen Parade · Schaden W6+W6".
function wuerfelTipp(w, b) {
  const fern = w.art === "fern";
  const fert = (name) => (b.fertigkeiten.find((f) => f.name.trim().toLowerCase() === String(name).trim().toLowerCase()) || {}).wert;
  // Eigene Angabe an der Waffe hat Vorrang, sonst die uebliche Fertigkeit.
  const wert = fert(w.fertigkeit) || fert(fern ? "schießen" : "kämpfen") || fert(fern ? "schiessen" : "kaempfen") || "";
  const fertName = w.fertigkeit || (fern ? "Schießen" : "Kämpfen");
  // „St+W6" heisst: Stärke-Würfel plus Waffenwürfel - hier gleich einsetzen.
  const st = b.attribute.st;
  const schaden = (w.schaden || "").replace(/\b(St|ST|Stärke|Staerke)\b/g, st || "Stärke");
  const angriff = `${esc(fertName)}${wert ? ` <b>${esc(wert)}</b>` : ""} + Wild-Würfel W6 ${fern ? "gegen <b>4</b>" : "gegen die <b>Parade</b>"}`;
  return `🎲 ${angriff}${schaden ? ` · Schaden <b>${esc(schaden)}</b>` : ""}${
    fern && w.info ? ` · ${esc(w.info)} (mittel −2, weit −4)` : ""}`;
}

// Kurzregeln zu Angriff und Schaden (Savage Worlds, wie in Sundered Skies).
// Setzt die eigenen Werte ein, wo der Bogen sie kennt - sonst allgemein.
function regelTipp(b) {
  const fert = (name) => (b.fertigkeiten.find((f) => f.name.trim().toLowerCase() === name) || {}).wert;
  const kaempfen = fert("kämpfen") || fert("kaempfen");
  const schiessen = fert("schießen") || fert("schiessen");
  const st = b.attribute.st;
  const w = (x, allg) => (x ? `<b>${esc(x)}</b>` : allg);
  const parade = b.parade || autoParade(b);
  const robust = b.robustheit || autoRobustheit(b);
  return `<details class="regel-tipp"${App.regelOffen ? " open" : ""}>
    <summary>❔ So geht Angriff &amp; Schaden</summary>
    <div class="regel-block"><b>1 · Treffen</b>
      <ul>
        <li><b>Nahkampf:</b> ${w(kaempfen && `Kämpfen ${kaempfen}`, "Kämpfen")} würfeln – erreichen oder übertreffen der <b>Parade</b> des Gegners = Treffer.</li>
        <li><b>Fernkampf:</b> ${w(schiessen && `Schießen ${schiessen}`, "Schießen")} gegen <b>4</b>. Mittlere Reichweite −2, weite −4, Deckung zieht ab.</li>
        <li>Als Wild Card würfelst du den <b>Wild-Würfel (W6)</b> mit, der höhere zählt. Jede gewürfelte Höchstzahl darf nochmal (<b>Ass</b>).</li>
        <li><b>4 oder mehr darüber</b> (Steigerung) = <b>+1W6 Schaden</b>.</li>
      </ul></div>
    <div class="regel-block"><b>2 · Schaden</b>
      <ul>
        <li><b>Nahkampf:</b> ${w(st && `Stärke ${st}`, "Stärke")} + Waffenwürfel (z. B. St+W6). <b>Fernkampf:</b> fester Waffenschaden (z. B. 2W6). Kein Wild-Würfel beim Schaden.</li>
        <li>Verglichen wird mit der <b>Robustheit</b> des Ziels:
          erreicht = <b>Angeschlagen</b>, je 4 darüber = <b>1 Wunde</b>.
          Ist das Ziel schon angeschlagen, wird aus „Angeschlagen" eine Wunde.</li>
        <li>Normale Gegner (Statisten) sind bei der <b>${App.state.statistenKo || 1}. Wunde</b> draußen, Wild Cards (Spieler, Bosse) bei der <b>4.</b></li>
      </ul></div>
    ${parade || robust ? `<div class="regel-block"><b>Deine Werte</b>
      <ul>${parade ? `<li><b>Parade ${esc(String(parade))}</b> – so schwer ist es, dich im Nahkampf zu treffen.</li>` : ""}
        ${robust ? `<li><b>Robustheit ${esc(String(robust))}</b> – so viel Schaden steckst du weg, bevor du angeschlagen bist.</li>` : ""}</ul></div>` : ""}
    <div class="regel-block"><b>Gut zu wissen</b>
      <ul>
        <li><b>Joker:</b> +2 auf alle Würfe <i>und</i> den Schaden.</li>
        <li>Jede eigene Wunde: <b>−1</b> auf alle Würfe.</li>
        <li><b>Mehrere gegen einen</b> (Nahkampf): +1 aufs Kämpfen je weiterem Angreifer am Ziel (höchstens +4), −1 je Mitstreiter des Ziels, der danebensteht.</li>
        <li><b>Wilder Angriff</b> (Nahkampf): +2 aufs Kämpfen und den Schaden, dafür Verwundbar bis Ende deines nächsten Zugs.</li>
        <li><b>Benny für Wunden:</b> sofort nach dem Treffer Konstitution würfeln – Erfolg und jede Steigerung heben je eine Wunde auf.</li>
      </ul></div>
  </details>`;
}

// Auf-/Zugeklappt merken - sonst klappte ihn jedes Update vom Tisch wieder zu.
document.addEventListener("toggle", (e) => {
  if (e.target.classList && e.target.classList.contains("regel-tipp")) App.regelOffen = e.target.open;
}, true);

// Wie der Server (wuerfel_wert): W4-W12, optional mit Zuschlag; beim Schaden
// auch mehrere Wuerfel. Rot markieren statt stillschweigend verwerfen.
const WUERFEL_PRUEFUNG = /^(\d{0,2})[wWdD]?(4|6|8|10|12)\s*([+-]\s*\d{1,2})?$/;
// Aus „W8" bzw. „W12+1" die Bestandteile holen (fuer Parade/Robustheit).
function wuerfelTeile(wert) {
  const m = WUERFEL_PRUEFUNG.exec(String(wert || "").trim().replace(/\s+/g, ""));
  if (!m) return null;
  return { seiten: parseInt(m[2], 10), plus: parseInt((m[3] || "0").replace(/\s+/g, ""), 10) || 0 };
}

// Savage Worlds: Parade = 2 + halbes Kaempfen, Robustheit = 2 + halbe
// Konstitution + Panzerung. Ein Plus zaehlt nur oberhalb von W12 mit (W12+1).
// Die App rechnet das nur, wenn der Spieler das Feld LEER laesst - wer eigene
// Werte eintraegt (Talente, Ausruestung), behaelt sie.
function halberWuerfel(wert) {
  const t = wuerfelTeile(wert);
  if (!t) return null;
  return t.seiten / 2 + (t.seiten === 12 ? t.plus : 0);
}
function autoParade(b) {
  const h = halberWuerfel((b.fertigkeiten.find((f) => /^k(ä|ae)mpfen$/i.test(f.name.trim())) || {}).wert);
  return h === null ? null : 2 + h;
}
// Viele schreiben die Robustheit wie auf dem Bogen: „7 (2)". Dann den Panzer
// nicht nochmal anhängen - im Test 02.11.2026 stand „7 (2) (2)" da.
function panzerSchonDrin(b) { return /\(/.test(String(b.robustheit || "")); }

function autoRobustheit(b) {
  const h = halberWuerfel(b.attribute.ko);
  if (h === null) return null;
  const panzer = parseInt(b.panzer, 10);
  return 2 + h + (isNaN(panzer) ? 0 : panzer);
}

function wuerfelNorm(text, mehrere) {
  const roh = String(text || "").trim().replace(/\s+/g, "");
  if (!roh) return "";
  const m = WUERFEL_PRUEFUNG.exec(roh);
  if (!m) return null;                       // null = unbrauchbar
  let anzahl = m[1];
  if (["", "0", "1"].includes(anzahl)) anzahl = "";
  else if (!mehrere) return null;            // mehrere Würfel nur beim Schaden
  return `${anzahl}W${m[2]}${(m[3] || "").replace(/\s+/g, "")}`;
}

function wuerfelFeldPruefen(t) {
  const pfad = t.getAttribute("data-bogen") || "";
  if (!t.classList.contains("wuerfel-feld")) return;
  const wert = wuerfelNorm(t.value, /schaden/.test(pfad));
  t.classList.toggle("ungueltig", wert === null);
}

// Beim Verlassen des Felds sauber schreiben: aus „6" wird sichtbar „W6", aus
// „w8 +1" wird „W8+1". Der Spieler soll das „W" nicht tippen müssen.
function wuerfelFeldAufraeumen(t) {
  if (!t.classList || !t.classList.contains("wuerfel-feld")) return;
  const wert = wuerfelNorm(t.value, /schaden/.test(t.getAttribute("data-bogen") || ""));
  if (wert !== null && wert !== t.value) {
    t.value = wert;
    bogenEingabe(t);
    t.classList.remove("ungueltig");
  }
}
document.addEventListener("focusout", (e) => {
  if (e.target.closest && e.target.closest(".bogen-form")) wuerfelFeldAufraeumen(e.target);
}, true);

// Eingabe im Entwurf mitschreiben (Pfad wie „waffen.0.name").
function bogenEingabe(t) {
  const pfad = t.getAttribute("data-bogen");
  if (!pfad || !App.bogenEntwurf) return;
  const teile = pfad.split(".");
  if (["talente", "handicaps", "ausruestung"].includes(pfad)) {
    App.bogenEntwurf[pfad] = t.value.split("\n").map((z) => z.trim()).filter(Boolean);
    return;
  }
  let ziel = App.bogenEntwurf;
  for (let i = 0; i < teile.length - 1; i++) ziel = ziel[teile[i]];
  ziel[teile[teile.length - 1]] = t.value;
}
document.addEventListener("input", (e) => {
  if (!e.target.closest || !e.target.closest(".bogen-form")) return;
  bogenEingabe(e.target);
  wuerfelFeldPruefen(e.target);
});
document.addEventListener("change", (e) => {
  const t = e.target;
  if (!t.closest || !t.closest(".bogen-form")) return;
  const k = t.getAttribute("data-talent");
  if (k && App.talentEntwurf) {
    if (k === "gluck" || k === "grosses_gluck") App.talentEntwurf[k] = t.checked;
    else {
      const l = App.talentEntwurf.talents.filter((x) => x !== k);
      if (t.checked) l.push(k);
      App.talentEntwurf.talents = l;
    }
    return;
  }
  bogenEingabe(t);
});
// Solange im Bogen getippt wird, NICHT neu aufbauen (sonst waeren Fokus und
// Cursor weg, sobald irgendwer am Tisch etwas tut). Nach dem Verlassen des
// Felds den zurueckgehaltenen Stand nachholen.
function tipptImBogen() {
  const a = document.activeElement;
  // Auch das Schadensfeld der Treffer-Auswahl (SL): sonst wäre die Eingabe
  // bei jedem Server-Update weg.
  // Und die Beitrittsseite: kam dort ein Update (jemand anderes trat bei),
  // verlor man mitten im Tippen Fokus und Tastatur.
  // Haken/Schalter zählen nicht als Tippen: sonst hielt der „Zug danach
  // beenden"-Schalter der Duell-Karte nach dem Antippen jedes Update zurück.
  return !!(a && a.closest && a.closest(".bogen-form, .al-treffer, .angriff-popup, .join-form, .kampf-bau, .protokoll-form") && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)
    && !/^(checkbox|radio)$/.test(a.type));
}
document.addEventListener("input", (e) => {
  if (e.target && e.target.id === "treffer-schaden") App.trefferSchaden = e.target.value;
  if (e.target && e.target.id === "joinneu") App.joinEntwurf.neuName = e.target.value;
  if (e.target && e.target.id === "kb-name" && App.kampfEntwurf) App.kampfEntwurf.name = e.target.value;
  if (e.target && e.target.id === "kb-notiz" && App.kampfEntwurf) App.kampfEntwurf.note = e.target.value;
  if (e.target && e.target.id === "joinname") App.joinEntwurf.spielerName = e.target.value;
  // Angriffs-Fenster: Vorschlag sofort neu rechnen (einmal neu zeichnen, Fokus
  // und Cursor danach wiederherstellen).
  if (e.target && e.target.id === "angriff-schaden") {
    App.angriffSchaden = e.target.value;
    const pos = e.target.selectionStart;
    render();
    const neu = $("angriff-schaden");
    if (neu) { neu.focus(); try { neu.setSelectionRange(pos, pos); } catch { /* type=number */ } }
  }
});
// ABER nicht, solange Finger/Maus noch unten sind: Tippt man vom Feld direkt
// auf einen Knopf (Reiter, Speichern), verliert das Feld den Fokus schon beim
// Herunterdruecken. Ein Neuaufbau in diesem Moment tauschte den Knopf unter
// dem Finger aus - der Klick ging ins Leere. Darum erst nach dem Loslassen.
let zeigerUnten = false;
function bogenNachholen() {
  if (App.bogenWartet && !tipptImBogen() && !zeigerUnten && !blattScrollt()) { App.bogenWartet = false; render(); }
}
// Scrollt der Spieler gerade in der Zielwahl? Dann nicht neu aufbauen - ein
// Neuaufbau mitten im Schwung stoppt das Scrollen (das „Hängen").
function blattScrollt() {
  return !!(App._blattScrollZeit && Date.now() - App._blattScrollZeit < 700);
}
document.addEventListener("scroll", (e) => {
  if (e.target && e.target.classList && e.target.classList.contains("angriff-blatt")) App._blattScrollZeit = Date.now();
}, true);
document.addEventListener("pointerdown", () => { zeigerUnten = true; }, true);
// Beitritt: „Los" auf der Handy-Tastatur tritt direkt bei.
document.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target && e.target.id === "joinneu") { e.preventDefault(); e.target.blur(); doJoin(null, true); }
  // Spielername (Porträt-Auswahl): Enter klappt das Feld wieder zum Chip zu.
  if (e.key === "Enter" && e.target && e.target.id === "joinname" && App.joinEntwurf.nameOffen) { e.preventDefault(); App.joinEntwurf.nameOffen = false; render(); }
});
const zeigerOben = () => { zeigerUnten = false; setTimeout(bogenNachholen, 60); };
document.addEventListener("pointerup", zeigerOben, true);
document.addEventListener("pointercancel", zeigerOben, true);
document.addEventListener("focusout", () => setTimeout(bogenNachholen, 0));
