// 🗺 Himmelskarte (Kalle 06.12.2026): die Reiseroute der Gruppe auf einer
// gezeichneten Karte, Orte zum Antippen. Gewählt: Variante A „Pergament-Karte"
// (Tusche-Inseln auf altem Papier, rote gestrichelte Route mit Nummern, das
// Luftschiff am jetzigen Halt).
// Ein Ort auf der Karte IST eine 👥 Orte-Notiz (Steckbrief seit PR #84) – die
// Karte kennt nur Lage + Reihenfolge (server/karte.py). Antippen zeigt den
// Steckbrief der Notiz unten als Blatt, „Zur Notiz" springt in die Notizen.
// Den Weg legt der SL fest („Weiterreisen nach …" in der Seitenleiste);
// ein neuer Ort liegt dabei von selbst neben dem letzten, ziehen geht, muss
// aber nicht. Spieler sehen die Karte im Reiter „Gruppe", sobald es einen
// Halt gibt. Alles reines SVG, kein Bild nötig.
// Teil der Client-Logik, klassische <script>-Datei nach schiff.js
// (Reihenfolge in index.html).

const KARTE_B = 360, KARTE_H = 470;
const KARTE_START = [46, 432];       // Route beginnt an der Barriere (wie server/karte.py)

function karteStand() {
  const k = App.state && App.state.karte;
  return k && k.orte && Array.isArray(k.route) ? k : { orte: {}, route: [] };
}
function karteOrteNotizen() {
  return ((App.state && App.state.gruppenNotizen) || []).filter((e) => e && e.thema === "Orte");
}
function karteNotiz(id) { return karteOrteNotizen().find((e) => e.id === id) || null; }
// Route nur mit Orten, die es noch gibt (Notiz gelöscht = Halt weg) und die
// auf der Karte liegen. Doppelte hintereinander fallen dabei zusammen.
function karteHalte() {
  const k = karteStand();
  const da = new Set(karteOrteNotizen().map((e) => e.id));
  const out = [];
  k.route.forEach((id) => { if (da.has(id) && k.orte[id] && out[out.length - 1] !== id) out.push(id); });
  return out;
}
function karteHalteVon(id) {
  return karteHalte().map((x, i) => (x === id ? i + 1 : 0)).filter(Boolean);
}
function karteSichtbar() {
  return funktionAn("karte") && karteHalte().length > 0;
}

// --- Zeichnung ----------------------------------------------------------------
// Jede Insel sieht anders aus, aber immer gleich: Zufall aus der Notiz-ID.
function karteZufall(text) {
  let h = 1779033703 ^ text.length;
  for (let i = 0; i < text.length; i++) { h = Math.imul(h ^ text.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
  return () => {
    h = Math.imul(h ^ (h >>> 16), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909);
    return ((h ^= h >>> 16) >>> 0) / 4294967296;
  };
}
const _k = (n) => Math.round(n * 10) / 10;

function karteInselForm(id) {
  const r = karteZufall(id);
  const u = (a, b) => a + (b - a) * r();
  const s = u(0.92, 1.2);
  const w = 34 * s;
  const tiefe = w * u(1.25, 1.6);
  const oben = [];
  for (let i = 0; i <= 12; i++) {
    const a = Math.PI + (Math.PI * i) / 12;
    oben.push([Math.cos(a) * w * (1 + u(-0.06, 0.06)), Math.sin(a) * w * 0.26 * (1 + u(-0.15, 0.2))]);
  }
  const vorn = [];
  for (let i = 0; i <= 12; i++) vorn.push([Math.cos((Math.PI * i) / 12) * w, Math.sin((Math.PI * i) / 12) * w * 0.286]);
  const unten = [];
  const n = 9;
  for (let i = 1; i < n; i++) {
    const t = i / n;
    const fall = Math.pow(Math.sin(Math.PI * t), 0.8);
    unten.push([w - 2 * w * t + u(-3, 3) * s, fall * tiefe * (1 + u(-0.18, 0.12)) + u(0, 3) * s]);
  }
  unten.splice(Math.floor(n / 2), 0, [u(-6, 6) * s, tiefe * 1.12]);
  const pfad = (pts) => pts.map(([x, y], i) => `${i ? "L" : "M"}${_k(x)} ${_k(y)}`).join(" ");
  const teller = pfad(oben) + " " + vorn.map(([x, y]) => `L${_k(x)} ${_k(y)}`).join(" ") + "Z";
  const fels = pfad([[w, 0], ...unten, [-w, 0]]) + "Z";
  let furchen = "";
  for (let k = 0; k < 4; k++) furchen += `M${_k(u(-w * 0.6, w * 0.6))} ${_k(w * 0.3)} q${_k(u(-6, 6))} ${_k(tiefe * 0.3)} ${_k(u(-4, 4))} ${_k(tiefe * u(0.45, 0.75))} `;
  const baeume = [];
  const zahl = 2 + Math.floor(r() * 3);
  for (let k = 0; k < zahl; k++) baeume.push([u(-w * 0.7, w * 0.7), u(-w * 0.18, w * 0.05), u(0.7, 1.2)]);
  return { s, w, tiefe, teller, fels, furchen, baeume };
}

function karteInselSvg(p, id, x, y, besucht, sl) {
  const f = karteInselForm(id);
  const baeume = f.baeume.map(([dx, dy, k]) =>
    `<path d="M${_k(dx)} ${_k(dy)} l${_k(-3 * k)} 0 l${_k(3 * k)} ${_k(-8 * k)} l${_k(3 * k)} ${_k(8 * k)}z" fill="#5e7a3e" stroke="#3a2a14" stroke-width=".5"/>`).join("");
  let schraff = "";
  for (let i = 0; i < 10; i++) schraff += `<path d="M${_k(-30 * f.s + i * 6 * f.s)} ${_k(6 * f.s)} l${_k(-6 * f.s)} ${_k(f.tiefe * 0.5)}"/>`;
  // Unsichtbare Trefferfläche: die ganze Insel samt Namen, nicht nur der Fels.
  const flaeche = `<rect x="${_k(-f.w - 8)}" y="-26" width="${_k(2 * f.w + 16)}" height="${_k(f.tiefe * 1.15 + 50)}" fill="transparent"/>`;
  const act = sl ? `data-karte-zieh="${esc(id)}"` : `data-act="karte-ort" data-id="${esc(id)}" role="button"`;
  return `<g class="hm-insel${besucht ? "" : " fremd"}" transform="translate(${x} ${y})" ${act}>${flaeche}
    <ellipse cx="0" cy="${_k(f.tiefe * 0.85)}" rx="${_k(30 * f.s)}" ry="${_k(5 * f.s)}" fill="#6a4a22" opacity=".12"/>
    <path d="${f.fels}" fill="url(#${p}fels)" stroke="#3a2412" stroke-width=".9" stroke-linejoin="round"/>
    <g stroke="#6a4a22" stroke-width=".5" opacity=".5">${schraff}</g>
    <path d="${f.furchen}" stroke="#4a2e14" stroke-width=".7" fill="none" opacity=".7"/>
    <path d="${f.teller}" fill="url(#${p}gras)" stroke="#3a2412" stroke-width=".9"/>${baeume}</g>`;
}

// Catmull-Rom durch die Halte -> weiche Kurve.
function karteKurve(pts) {
  let d = `M${pts[0][0]} ${pts[0][1]}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
    d += ` C${_k(p1[0] + (p2[0] - p0[0]) / 6)} ${_k(p1[1] + (p2[1] - p0[1]) / 6)} ${_k(p2[0] - (p3[0] - p1[0]) / 6)} ${_k(p2[1] - (p3[1] - p1[1]) / 6)} ${p2[0]} ${p2[1]}`;
  }
  return d;
}

function karteKompassSvg(x, y, r) {
  let z = "";
  for (let i = 0; i < 8; i++) {
    const a = ((i * 45 - 90) * Math.PI) / 180, b = ((i * 45) * Math.PI) / 180;
    const lang = i % 2 ? r * 0.55 : r;
    const bx = _k(Math.cos(b) * r * 0.12), by = _k(Math.sin(b) * r * 0.12);
    const tx = _k(Math.cos(a) * lang), ty = _k(Math.sin(a) * lang);
    z += `<path d="M0 0 L${bx} ${by} L${tx} ${ty}Z" fill="#5a2a12"/><path d="M0 0 L${-bx} ${-by} L${tx} ${ty}Z" fill="#a8762a"/>`;
  }
  return `<g transform="translate(${x} ${y})" opacity=".85"><circle r="${_k(r * 1.12)}" fill="none" stroke="#5a2a12" stroke-width=".6"/>${z}
    <circle r="2.2" fill="#a8762a" stroke="#5a2a12" stroke-width=".6"/>
    <text y="${_k(-r * 1.25)}" text-anchor="middle" font-family="Cinzel,serif" font-size="9" font-weight="700" fill="#5a2a12">N</text></g>`;
}

function karteSchiffSvg(p, x, y) {
  return `<g transform="translate(${x} ${y})" class="hm-schiff">
    <circle cx="0" cy="10" r="34" fill="url(#${p}puls)"/>
    <ellipse cx="0" cy="22" rx="16" ry="3.5" fill="#000" opacity=".22"/>
    <path d="M-22 -2 C-22 -11 -8 -14 4 -14 C16 -14 24 -8 24 -2 C24 4 16 9 4 9 C-8 9 -22 6 -22 -2Z" fill="url(#${p}huelle)" stroke="#3a2008" stroke-width="1"/>
    <path d="M-14 -12 C-12 -4 -12 4 -14 8 M-4 -14 C-2 -4 -2 4 -4 9 M8 -14 C10 -4 10 4 8 9" stroke="#8a6a3a" stroke-width=".6" fill="none" opacity=".8"/>
    <path d="M-22 -2 l-7 -8 l3 8 l-3 8z" fill="#7a1c0e" stroke="#3a0a04" stroke-width=".6"/>
    <rect x="-7" y="10" width="15" height="5" rx="2" fill="#6a3a14" stroke="#2a1206" stroke-width=".7"/>
    <path d="M-4 9 l-1 2 M5 9 l1 2" stroke="#2a1206" stroke-width=".6"/>
    <path d="M-6 -12 C0 -15 10 -15 16 -11" stroke="#fff6d8" stroke-width="1.6" fill="none" opacity=".7" stroke-linecap="round"/></g>`;
}

// Die ganze Karte. p = eindeutiger Präfix für die SVG-IDs (Handy und Laptop
// können zwei Karten gleichzeitig zeigen). sl = Inseln ziehbar.
function karteSvg(p, sl) {
  const k = karteStand();
  const halte = karteHalte();
  const notizen = karteOrteNotizen();
  const letzter = halte[halte.length - 1];
  // Spieler sehen nur Orte, an denen die Gruppe war (oder die der SL schon
  // hingelegt hat – das ist dann Absicht, ein Ziel am Horizont).
  const orte = notizen.filter((e) => k.orte[e.id]);
  const pts = [KARTE_START, ...halte.map((id) => [k.orte[id][0], k.orte[id][1] - 4])];
  const weg = pts.length > 1 ? karteKurve(pts) : "";
  let gitter = "";
  for (let i = 1; i < 8; i++) gitter += `<line x1="${i * 45}" y1="0" x2="${i * 45}" y2="${KARTE_H}"/>`;
  for (let i = 1; i < 10; i++) gitter += `<line x1="0" y1="${i * 47}" x2="${KARTE_B}" y2="${i * 47}"/>`;
  let strahlen = "";
  for (let a = 0; a < 360; a += 22) {
    const r = (a * Math.PI) / 180;
    strahlen += `<line x1="300" y1="404" x2="${_k(300 + 600 * Math.cos(r))}" y2="${_k(404 + 600 * Math.sin(r))}"/>`;
  }
  const wolken = [[300, 380], [150, 60], [24, 250], [318, 130], [200, 448]].map(([x, y]) =>
    `<path d="M${x} ${y} q6 -9 14 -4 q6 -8 14 -1 q8 -3 10 5 q-19 3 -38 0z" fill="#fbf2dc" stroke="#7a5a36" stroke-width=".6" opacity=".85"/>`).join("");
  let inseln = "", schilder = "";
  orte.forEach((e) => {
    const [x, y] = k.orte[e.id];
    const nr = karteHalteVon(e.id);
    const besucht = nr.length > 0;
    inseln += karteInselSvg(p, e.id, x, y, besucht, sl);
    const f = karteInselForm(e.id);
    const name = notizTitel(e).trim() || "?";
    schilder += `<text class="hm-name${besucht ? "" : " fremd"}" x="${x}" y="${_k(y + f.tiefe * 1.1 + 15)}" text-anchor="middle">${esc(name.length > 22 ? name.slice(0, 21) + "…" : name)}</text>`;
    if (besucht) {
      schilder += `<g class="hm-nr" transform="translate(${_k(Math.max(14, x - f.w - 4))} ${y - 10})"><circle r="8.5"/><text y="3.5" text-anchor="middle">${nr[nr.length - 1]}</text></g>`;
    }
  });
  const schiff = letzter ? karteSchiffSvg(p, k.orte[letzter][0] + 2, k.orte[letzter][1] - 40) : "";
  return `<svg viewBox="0 0 ${KARTE_B} ${KARTE_H}" class="hm-svg" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="${p}fels" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b08a58"/><stop offset=".6" stop-color="#8a6436"/><stop offset="1" stop-color="#5a3c1a"/></linearGradient>
    <linearGradient id="${p}gras" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9cb46a"/><stop offset="1" stop-color="#6a8442"/></linearGradient>
    <radialGradient id="${p}huelle" cx=".4" cy=".3" r=".8"><stop offset="0" stop-color="#fff2d0"/><stop offset=".5" stop-color="#e2c48a"/><stop offset="1" stop-color="#9a7444"/></radialGradient>
    <radialGradient id="${p}papier" cx=".5" cy=".45" r=".75"><stop offset="0" stop-color="#f4e6c4"/><stop offset=".7" stop-color="#e6cf9e"/><stop offset="1" stop-color="#b8925a"/></radialGradient>
    <radialGradient id="${p}puls"><stop offset="0" stop-color="#d23a1e" stop-opacity=".45"/><stop offset="1" stop-color="#d23a1e" stop-opacity="0"/></radialGradient>
    <filter id="${p}rau"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="4" seed="3"/><feColorMatrix values="0 0 0 0 .45  0 0 0 0 .3  0 0 0 0 .12  0 0 0 .35 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
    <filter id="${p}faser"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 .3  0 0 0 0 .2  0 0 0 0 .1  0 0 0 .18 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
    <filter id="${p}tusche"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="2" seed="11"/><feDisplacementMap in="SourceGraphic" scale="2.2"/></filter>
  </defs>
  <rect width="${KARTE_B}" height="${KARTE_H}" fill="url(#${p}papier)"/>
  <rect width="${KARTE_B}" height="${KARTE_H}" fill="#fff" filter="url(#${p}rau)"/>
  <rect width="${KARTE_B}" height="${KARTE_H}" fill="#fff" filter="url(#${p}faser)"/>
  <g stroke="#7a5a36" stroke-width=".35" opacity=".35">${gitter}</g>
  <g stroke="#7a5a36" stroke-width=".4" opacity=".28">${strahlen}</g>
  <path d="M-10 470 C 20 440, 10 410, 40 390 C 60 376, 30 350, -10 345" fill="none" stroke="#7a5aa8" stroke-width="7" opacity=".18"/>
  <path d="M-10 470 C 20 440, 10 410, 40 390 C 60 376, 30 350, -10 345" fill="none" stroke="#5a3a8a" stroke-width="1.2" stroke-dasharray="1 3" opacity=".8"/>
  <text x="16" y="458" class="hm-barriere" transform="rotate(-62 16 458)">Die Barriere</text>
  ${wolken}
  ${weg ? `<path d="${weg}" fill="none" stroke="#f1e1bc" stroke-width="6" stroke-linecap="round" opacity=".9"/>
  <path d="${weg}" fill="none" stroke="#9a2412" stroke-width="2.4" stroke-dasharray="7 5" stroke-linecap="round" filter="url(#${p}tusche)"/>` : ""}
  <circle cx="${KARTE_START[0]}" cy="${KARTE_START[1]}" r="5" fill="#9a2412" stroke="#f1e1bc" stroke-width="1.5"/>
  ${inseln}${schilder}${schiff}
  ${karteKompassSvg(322, 436, 17)}
  <rect x="5" y="5" width="${KARTE_B - 10}" height="${KARTE_H - 10}" fill="none" stroke="#5a3a1a" stroke-width="1.2" opacity=".65"/>
  <rect x="9" y="9" width="${KARTE_B - 18}" height="${KARTE_H - 18}" fill="none" stroke="#5a3a1a" stroke-width=".5" opacity=".5"/>
</svg>`;
}

// Runde Vignette: die Insel im Abendhimmel (Blatt am Handy, Liste beim SL).
function karteMedaillonSvg(p, id) {
  const f = karteInselForm(id);
  const sk = 0.62 / f.s * 1.0;
  const baeume = f.baeume.map(([dx, dy, k]) =>
    `<path d="M${_k(dx)} ${_k(dy)} l${_k(-3 * k)} 0 l${_k(3 * k)} ${_k(-8 * k)} l${_k(3 * k)} ${_k(8 * k)}z" fill="#24361e"/>`).join("");
  return `<svg viewBox="0 0 100 100" class="hm-med" aria-hidden="true"><defs>
    <linearGradient id="${p}mh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3a66"/><stop offset=".6" stop-color="#9a6a72"/><stop offset="1" stop-color="#f0bc84"/></linearGradient>
    <linearGradient id="${p}mf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a5070"/><stop offset="1" stop-color="#2a1e30"/></linearGradient>
    <linearGradient id="${p}mg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a8a4a"/><stop offset="1" stop-color="#3a5a2a"/></linearGradient>
    <radialGradient id="${p}mr" cx=".35" cy=".28" r=".85"><stop offset="0" stop-color="#fff0b8"/><stop offset=".3" stop-color="#d9a84c"/><stop offset=".75" stop-color="#7a5018"/><stop offset="1" stop-color="#3e2606"/></radialGradient>
    <clipPath id="${p}mc"><circle cx="50" cy="50" r="41"/></clipPath>
  </defs>
  <circle cx="50" cy="50" r="49" fill="url(#${p}mr)"/><circle cx="50" cy="50" r="43" fill="#2a1606"/>
  <g clip-path="url(#${p}mc)"><rect width="100" height="100" fill="url(#${p}mh)"/>
    <ellipse cx="30" cy="86" rx="40" ry="7" fill="#ffe0c0" opacity=".35"/><ellipse cx="80" cy="92" rx="40" ry="8" fill="#ffe0c0" opacity=".35"/>
    <g transform="translate(50 40) scale(${_k(sk * 100) / 100})"><path d="${f.fels}" fill="url(#${p}mf)"/><path d="${f.furchen}" stroke="#1a1020" stroke-width=".8" fill="none" opacity=".5"/><path d="${f.teller}" fill="url(#${p}mg)"/>${baeume}</g>
  </g>
  <circle cx="50" cy="50" r="41" fill="none" stroke="#000" stroke-opacity=".5" stroke-width="1"/></svg>`;
}

function karteHaltText(nr) {
  if (!nr.length) return "Noch nicht dort gewesen";
  return nr.length === 1 ? `${nr[0]}. Halt` : `${nr.slice(0, -1).join("., ")}. und ${nr[nr.length - 1]}. Halt`;
}

// --- Handy: Reiter „Gruppe" ---------------------------------------------------
function karteGruppeHtml() {
  if (!karteSichtbar()) return "";
  const halte = karteHalte();
  const jetzt = karteNotiz(halte[halte.length - 1]);
  return `<div class="hm-wrap"><h2 class="gr-titel">Himmelskarte</h2><div class="gr-zier"></div>
    <div class="hm-rahmen">${karteSvg("hmh", false)}
      <div class="hm-unter"><span><span class="hm-wo">Wir sind in</span><b>${esc(notizTitel(jetzt).trim())}</b></span><span class="hm-halt">${halte.length}. Halt</span></div>
    </div></div>`;
}

// Blatt unten mit dem Steckbrief des angetippten Orts.
function karteBogenHtml() {
  if (App.role !== "player" || !App.karteOrt || !App.state) return "";
  const e = karteNotiz(App.karteOrt);
  if (!e) { App.karteOrt = null; return ""; }
  const ziele = notizZiele();
  const key = notizKey({ id: e.id, gruppe: true });
  const felder = notizFelder(e).filter(([k, v]) => k !== "Haltung" && String(v).trim()).map(([k, v]) =>
    `<div class="hm-feld"><span>${esc(k)}</span><div>${notizWertHtml(v, "", ziele, key)}</div></div>`).join("");
  const koerper = notizKoerper(e)
    ? `<div class="hm-feld"><span>Infos</span><div>${notizWertHtml(notizKoerper(e), "", ziele, key)}</div></div>` : "";
  return `<div class="hm-schleier" data-act="karte-zu"></div>
    <section class="hm-bogen" role="dialog" aria-label="${esc(notizTitel(e))}">
      <button type="button" class="hm-griff" data-act="karte-zu" data-zurueck aria-label="Schließen"><i></i></button>
      <div class="hm-kopf">${karteMedaillonSvg("hmb", e.id)}<div><b>${esc(notizTitel(e).trim())}</b><small>${karteHaltText(karteHalteVon(e.id))}</small></div></div>
      ${felder || koerper ? `<div class="hm-felder">${felder}${koerper}</div>` : ""}
      <button type="button" class="hm-knopf" data-act="karte-notiz" data-id="${esc(e.id)}">Zur Notiz ›</button>
    </section>`;
}

// --- SL: Schublade „Karte" ----------------------------------------------------
function renderKartePanel() {
  const k = karteStand();
  const halte = karteHalte();
  const notizen = karteOrteNotizen();
  const jetzt = halte[halte.length - 1];
  const reise = App.karteReise
    ? `<div class="hm-reise">
        <input type="text" class="hm-neu" id="karte-neu" maxlength="80" placeholder="Neuer Ort" data-act="karte-neu-tippen" autocomplete="off">
        ${notizen.filter((e) => e.id !== jetzt).map((e) =>
          `<button type="button" class="hm-ziel" data-act="karte-reisen" data-id="${esc(e.id)}">${karteMedaillonSvg("hmr" + e.id, e.id)}<span>${esc(notizTitel(e).trim())}</span></button>`).join("")}
      </div>` : "";
  const liste = notizen.map((e) => {
    const nr = karteHalteVon(e.id);
    const drauf = !!k.orte[e.id];
    const rechts = drauf
      ? `${nr.length ? `<span class="hm-nr-pille">${nr[nr.length - 1]}</span>` : ""}<button type="button" class="hm-klein" data-act="karte-weg" data-id="${esc(e.id)}" title="Von der Karte nehmen" aria-label="Von der Karte nehmen">×</button>`
      : `<button type="button" class="hm-klein" data-act="karte-hinlegen" data-id="${esc(e.id)}" title="Auf die Karte legen" aria-label="Auf die Karte legen">＋</button>`;
    return `<div class="hm-sl-ort${drauf ? "" : " ab"}">${karteMedaillonSvg("hms" + e.id, e.id)}<span class="n">${esc(notizTitel(e).trim())}</span>${rechts}</div>`;
  }).join("");
  return section("karte", "Himmelskarte", `<div class="hm-sl">
    <div class="hm-rahmen hm-sl-karte">${karteSvg("hml", true)}</div>
    <div class="hm-sl-knoepfe">
      <button type="button" class="hm-knopf gold${App.karteReise ? " an" : ""}" data-act="karte-reise-auf">${symbolSvg("luftschiff")} Weiterreisen nach …</button>
      ${halte.length ? `<button type="button" class="hm-knopf" data-act="karte-zurueck" title="Letzten Halt wieder weg">${symbolSvg("undo-2")}</button>` : ""}
    </div>${reise}
    ${liste ? `<div class="hm-sl-liste">${liste}</div>` : ""}
  </div>`);
}

function karteReisenNeu(name) {
  name = String(name || "").trim();
  if (!name) return;
  App.karteReise = false;
  gmAction({ type: "karte", op: "neu", name });
  render();
}

document.addEventListener("click", (ev) => {
  const t = ev.target.closest("[data-act^='karte-']");
  if (!t) return;
  const act = t.dataset.act;
  if (act === "karte-ort") {
    App.karteOrt = t.dataset.id;
    render();
  } else if (act === "karte-zu") {
    App.karteOrt = null;
    render();
  } else if (act === "karte-notiz") {
    // In die Notizen springen, Eintrag aufgeklappt (wie ein Namens-Chip).
    const id = t.dataset.id;
    App.karteOrt = null;
    App.handyReiter = "notizen";
    try { localStorage.setItem("handyReiter", "notizen"); } catch { /* privates Fenster */ }
    App.notizSuche = null;
    App.notizFilter = "Orte";
    notizSpeicherSchreiben("notizFilter", App.notizFilter);
    notizAuf().add(notizKey({ id, gruppe: true }));
    render();
    window.scrollTo(0, 0);
    const li = document.querySelector(`.panel.notizen li.karte[data-id="${CSS.escape(id)}"]`);
    if (li) li.scrollIntoView({ block: "center" });
  } else if (App.role !== "gm") {
    return;
  } else if (act === "karte-reise-auf") {
    App.karteReise = !App.karteReise;
    render();
    if (App.karteReise) { const f = $("karte-neu"); if (f) f.focus(); }
  } else if (act === "karte-reisen") {
    App.karteReise = false;
    gmAction({ type: "karte", op: "reisen", id: t.dataset.id });
    render();
  } else if (act === "karte-zurueck") {
    gmAction({ type: "karte", op: "zurueck" });
  } else if (act === "karte-hinlegen") {
    gmAction({ type: "karte", op: "setzen", id: t.dataset.id });
  } else if (act === "karte-weg") {
    gmAction({ type: "karte", op: "weg", id: t.dataset.id });
  }
});
document.addEventListener("keydown", (ev) => {
  if (ev.key !== "Enter" || !ev.target.matches || !ev.target.matches("#karte-neu")) return;
  ev.preventDefault();
  karteReisenNeu(ev.target.value);
});

// SL zieht Inseln mit der Maus (oder dem Finger am Tablet). Während des
// Ziehens nur die eine Insel verschieben; erst beim Loslassen geht der neue
// Platz an den Server – sonst kämen bei jedem Mauszucken Stände zurück.
(function karteZiehen() {
  let zug = null;
  function punkt(svg, ev) {
    const m = svg.getScreenCTM();
    if (!m) return null;
    const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
    return [p.x, p.y];
  }
  document.addEventListener("pointerdown", (ev) => {
    if (App.role !== "gm" || ev.button > 0) return;
    const g = ev.target.closest && ev.target.closest("[data-karte-zieh]");
    if (!g) return;
    const svg = g.ownerSVGElement;
    const start = punkt(svg, ev);
    const pos = karteStand().orte[g.dataset.karteZieh];
    if (!start || !pos) return;
    ev.preventDefault();
    zug = { id: g.dataset.karteZieh, svg, start, pos, jetzt: pos, g };
    g.classList.add("zieht");
    try { g.setPointerCapture(ev.pointerId); } catch { /* egal */ }
  });
  document.addEventListener("pointermove", (ev) => {
    if (!zug) return;
    const p = punkt(zug.svg, ev);
    if (!p) return;
    zug.jetzt = [zug.pos[0] + p[0] - zug.start[0], zug.pos[1] + p[1] - zug.start[1]];
    // Nach einem Neuzeichnen mitten im Zug die Insel neu suchen.
    if (!zug.g.isConnected) zug.g = document.querySelector(`[data-karte-zieh="${CSS.escape(zug.id)}"]`) || zug.g;
    zug.g.setAttribute("transform", `translate(${_k(zug.jetzt[0])} ${_k(zug.jetzt[1])})`);
  });
  function ende() {
    if (!zug) return;
    const z = zug;
    zug = null;
    z.g.classList.remove("zieht");
    if (Math.abs(z.jetzt[0] - z.pos[0]) + Math.abs(z.jetzt[1] - z.pos[1]) < 2) return;
    gmAction({ type: "karte", op: "setzen", id: z.id, x: Math.round(z.jetzt[0]), y: Math.round(z.jetzt[1]) });
  }
  document.addEventListener("pointerup", ende);
  document.addEventListener("pointercancel", ende);
})();
