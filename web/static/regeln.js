// Regel-Spickzettel am Handy (📖) und die Kurzansicht „Mein Zug".
// Teil der Client-Logik, klassische <script>-Datei mit gemeinsamem globalem
// Bereich (Reihenfolge in index.html zählt: nach protokoll.js, vor start.js).
//
// Warum: am Tisch kamen immer dieselben Fragen („Wie ging nochmal Test?",
// „Was kostet die zweite Aktion?"). Der Angriff-&-Schaden-Tipp im Bogen deckt
// nur das Treffen ab - hier steht der Rest, kurz und zum Aufklappen.
// Begriffe wie in der deutschen Savage-Worlds-Ausgabe; im Zweifel gilt, was
// der SL sagt (steht unten auch so).

const Regeln = {
  offen: false,
  auf: new Set(["zug"]),     // aufgeklappte Abschnitte (überleben das Neuzeichnen)
};

// [Schlüssel, Titel, Regeln]. Bewusst knapp: ein Blick, nicht das Regelbuch.
// Die Sätze selbst stehen in regeltexte.js.
const REGEL_ABSCHNITTE = [
  ["zug", "▶ Dein Zug", ["bewegen", "rennen", "mehrfach", "frei", "abwarten"]],
  ["wuerfel", "🎲 Würfeln", ["erfolg", "ass", "wildwuerfel", "patzer"]],
  ["angriff", "⚔ Angriff & Schaden", ["treffen", "steigerungTreffer", "schaden", "gegenEinen", "wilderAngriff", "zurueckziehen"]],
  ["abzuege", "🎯 Zielen, Deckung, gezielte Treffer", ["zielen", "deckung", "gezielt", "dunkelheit"]],
  ["test", "🎭 Tricks & Tests", ["test", "testBeispiele", "testErfolg", "testSteigerung", "unterstuetzen"]],
  ["angeschlagen", "😵 Angeschlagen & Wunden", ["angeschlagen", "angeschlagenBenny", "wunde", "ausserGefecht"]],
  ["bennies", "🪙 Bennies", ["bennyWurf", "bennyErholen", "wegstecken", "bennyKarte"]],
  ["joker", "🃏 Joker", ["jokerWann", "jokerBonus"]],
];

function regelnOeffnen(abschnitt) {
  Regeln.offen = true;
  if (abschnitt) Regeln.auf.add(abschnitt);
  // Das Einstellungen-Blatt (dort steht „Regeln nachschlagen") zuklappen -
  // sonst ging das Regel-Fenster dahinter auf und man sah nur das Blatt.
  const bar = document.getElementById("skinbar");
  if (bar) bar.classList.remove("open");
  render();
}

function regelnFensterHtml() {
  if (!Regeln.offen || App.role !== "player") return "";
  const teile = REGEL_ABSCHNITTE.map(([k, titel, regeln]) => {
    const auf = Regeln.auf.has(k);
    return `<div class="pt-abend${auf ? " auf" : ""}">
      <button type="button" class="pt-kopf" data-act="regeln-auf" data-k="${k}">
        <span class="pt-name">${titel}</span><span class="pt-pfeil">▸</span></button>
      ${auf ? `<div class="pt-text regel-text"><ul>${regelPunkte(...regeln)}</ul></div>` : ""}</div>`;
  }).join("");
  return `<div class="protokoll-hg" data-act="regeln-zu">
    <div class="protokoll-fenster panel" data-act="" data-scroll-merk="regeln">
      <div class="pt-titelzeile">${zurueckKnopf("regeln-zu")}<strong>📖 Regeln kurz</strong></div>
      ${teile}
      <div class="muted small" style="margin-top:8px">Im Zweifel entscheidet der Spielleiter.</div>
    </div></div>`;
}

// --- Kurzansicht „Mein Zug" ---------------------------------------------------
// Ist man dran, zählt nur: was kann ich, wie stehe ich, was tippe ich. Statt
// der großen Karte (die liegt da schon offen) stehen oben die eigenen
// Kampfwerte, Waffen mit Würfel-Tipp und alle Abzüge; Reihenfolge, Bogen und
// Nachrichten treten zurück (ein Tipp holt sie). Abschaltbar im ⚙.
function kurzAnsichtAn() {
  try { return localStorage.getItem("zugKurz") !== "off"; } catch { return true; }
}
// „Alles zeigen" gilt nur für DIESEN Zug - beim nächsten ist es wieder kurz.
function zugSchluessel(s, mine) { return `${s.round}:${mine.id}:${mine.card ? mine.card.id : ""}`; }
function kurzAnsichtJetzt(s, mine, isMyTurn) {
  // Ohne Charakterbögen (🎛) hätte „Mein Zug" nur leere Kacheln.
  return isMyTurn && funktionAn("boegen") && kurzAnsichtAn() && !mine.benched && !!mine.revealed
    && App.zugAllesZeigen !== zugSchluessel(s, mine);
}

// Parade/Robustheit/Tempo als Kacheln - in „Mein Zug" und in der ruhigen
// Ansicht zwischen den Kämpfen (spieler.js).
function werteKachelnHtml(mine) {
  const b = bogenVon(mine);
  const parade = b.parade || autoParade(b);
  const robust = b.robustheit || autoRobustheit(b);
  const kachel = (name, wert, zusatz = "") => `<div class="zk-kachel"><span>${name}</span><b>${wert ? esc(String(wert)) : "–"}</b>${zusatz}</div>`;
  return kachel("Parade", parade) + kachel("Robustheit", robust, b.panzer && !panzerSchonDrin(b) ? `<i>Panzer ${esc(b.panzer)}</i>` : "")
    + kachel("Tempo", b.tempo, b.rennen ? `<i>Rennen ${esc(b.rennen)}</i>` : "");
}
// Alle Abzüge auf einen Blick: Wunden zählen bis −3.
function wundAbzugHtml(mine) {
  if (!funktionAn("wunden")) return "";
  const st = mine.status || {};
  const wundAbzug = Math.min(3, st.wounds || 0);
  return (wundAbzug ? `<div class="zk-abzug">−${wundAbzug} auf alle Würfe <span class="muted small">(${st.wounds} Wunde${st.wounds > 1 ? "n" : ""})</span></div>` : "")
    + (typeof verletzungenHandyHtml === "function" ? verletzungenHandyHtml(mine) : "");
}

function zugPanelHtml(mine, extras) {
  const b = bogenVon(mine);
  const kacheln = werteKachelnHtml(mine);
  const abzug = wundAbzugHtml(mine);
  const waffen = b.waffen.map((w) => `<div class="zk-waffe"><div class="zk-wname">${w.art === "fern" ? "🏹" : "⚔"} ${esc(w.name)}</div>
      <div class="wuerfel-tipp">${wuerfelTipp(w, b)}</div></div>`).join("");
  const fert = b.fertigkeiten.filter((f) => f.name && f.wert)
    .map((f) => `<span class="zk-fert">${esc(f.name)} <b>${esc(f.wert)}</b></span>`).join("");
  const leer = bogenIstLeer(b)
    ? `<div class="muted small zk-leer">Trag im Charakterbogen deine Werte ein – dann stehen sie hier, wenn du dran bist.</div>` : "";
  return `<div class="panel zug-kurz">
    <div class="zk-oben">
      <div class="zk-karte">${cardSlot(mine.id, mine.card, mine.status, "", { open: true })}</div>
      <div class="zk-werte">${kacheln}</div>
    </div>
    ${abzug}
    ${extras.hints || ""}
    ${extras.timer ? `<div style="margin-top:8px">${extras.timer}</div>` : ""}
    ${extras.angeschlagenHinweis || ""}
    ${waffen ? `<div class="zk-waffen">${waffen}</div>` : ""}
    ${fert ? `<div class="zk-ferts">${fert}</div>` : ""}
    ${leer}
    <div class="row zk-knoepfe">
      ${funktionAn("regeln") ? `<button type="button" class="ghost small" data-act="regeln-oeffnen">📖 Regeln</button>` : ""}
      <button type="button" class="ghost small" data-act="zug-alles">Alles zeigen ▾</button>
    </div>
    ${extras.anfragen || ""}
  </div>`;
}

// Eigener Klick-Handler (wie protokoll.js): der große in ereignisse.js kennt
// diese Knöpfe nicht.
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-act]");
  if (!t) return;
  const act = t.dataset.act;
  if (act === "regeln-zu") { e.preventDefault(); Regeln.offen = false; render(); }
  else if (act === "regeln-oeffnen") { e.preventDefault(); regelnOeffnen(); }
  else if (act === "regeln-auf") {
    e.preventDefault();
    const k = t.dataset.k;
    if (Regeln.auf.has(k)) Regeln.auf.delete(k); else Regeln.auf.add(k);
    render();
  } else if (act === "zug-alles") {
    e.preventDefault();
    const mine = myCombatant();
    if (mine) App.zugAllesZeigen = zugSchluessel(App.state, mine);
    render();
  }
});
document.addEventListener("change", (e) => {
  if (e.target && e.target.dataset && e.target.dataset.act === "toggle-zug-kurz") {
    try { localStorage.setItem("zugKurz", e.target.checked ? "on" : "off"); } catch { /* privates Fenster */ }
    render();
  }
});
