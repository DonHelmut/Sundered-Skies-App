// 👥 Unser Schiff (Kalle 04.12.2026): das Luftschiff der Gruppe.
// Ein Steampunk-Zeppelin (Hülle mit Messingbändern, Gondel, Propeller, Dampf) -
// der erste Entwurf zeigte ein Segelschiff, das „sieht komisch aus". Gewählt
// wurde Variante A (Prachtkarte) mit den vier Teilen aus Variante B
// (Hülle, Gondel, Antrieb, Steuer) als Marken direkt am Schiff.
// Der SL stellt alles im Panel „Unser Schiff" ein, die Spieler sehen die Karte
// im Reiter „Gruppe" nur an. Die Zeichnung ist reines SVG (kein Bild nötig);
// lädt der SL ein eigenes Bild hoch, steht das an ihrer Stelle.
// Daten + Prüfung: server/schiff.py. Teil der Client-Logik, klassische
// <script>-Datei nach gruppe.js (Reihenfolge in index.html).

const SCHIFF_TEILE = [["huelle", "Hülle"], ["gondel", "Gondel"], ["antrieb", "Antrieb"], ["steuer", "Steuer"]];
const SCHIFF_ZUSTAND = { heil: "heil", beschaedigt: "beschädigt", zerstoert: "zerstört" };
// Wo die Marke 1-4 am Schiff sitzt (Koordinaten der Zeichnung, Bug rechts).
const SCHIFF_MARKE = { huelle: [244, 50], gondel: [300, 156], antrieb: [150, 150], steuer: [66, 32] };
const SCHIFF_HUELLE = "M28 84 C44 64 118 44 212 44 C312 44 378 60 378 84 C378 108 312 124 212 124 C118 124 44 104 28 84 Z";

function schiffStand() {
  return (App.state && App.state.schiff) || null;
}
function schiffWrack(s) { return s.schaden > s.haelt; }

const _f = (n) => Math.round(n * 10) / 10;

// Risse, Rauch, Feuer je nach Schaden; der Antrieb raucht, sobald er nicht heil ist.
function schiffSchadenSvg(p, s) {
  const risse = [[258, 58], [150, 66], [318, 98]].slice(0, Math.min(s.schaden, 3));
  let out = "";
  risse.forEach(([x, y]) => {
    const d = `M${x} ${y} l7 5 -5 4 8 6 -4 5 6 3`;
    out += `<g clip-path="url(#${p}clip)"><path d="${d}" fill="none" stroke="#1a0b04" stroke-width="3.2" stroke-linejoin="round"/>
      <path d="${d}" fill="none" stroke="#f6d9a0" stroke-width=".8" stroke-linejoin="round" opacity=".7" transform="translate(1.2 -1)"/></g>`;
    out += `<g filter="url(#${p}weich)">${[0, 1, 2, 3, 4].map((k) =>
      `<circle cx="${x - 6 - k * 11}" cy="${y - 6 - k * 9}" r="${_f(4 + k * 3.2)}" fill="#2a2420" opacity="${_f(0.55 - k * 0.09)}"/>`).join("")}</g>`;
  });
  if (s.teile.antrieb !== "heil") {
    out += `<g filter="url(#${p}weich)">${[0, 1, 2, 3, 4].map((k) =>
      `<circle cx="${126 - k * 12}" cy="${140 - k * 7}" r="${_f(4 + k * 2.6)}" fill="#1e1a18" opacity="${_f(0.6 - k * 0.1)}"/>`).join("")}</g>
      <circle cx="138" cy="137" r="7" fill="url(#${p}feuer)"/>`;
  }
  if (s.schaden >= 3) out += `<circle cx="262" cy="66" r="9" fill="url(#${p}feuer)"/>`;
  return out;
}

function schiffMarkenSvg(p, s) {
  return SCHIFF_TEILE.map(([k], i) => {
    const [x, y] = SCHIFF_MARKE[k];
    const z = s.teile[k];
    const fill = z === "heil" ? `url(#${p}mg)` : z === "beschaedigt" ? `url(#${p}mr)` : "#3a3430";
    const farbe = z === "heil" ? "#2a1606" : "#fff3df";
    const schein = z === "beschaedigt" ? `<circle cx="${x}" cy="${y}" r="16" fill="url(#${p}mglow)"/>` : "";
    return `${schein}<circle cx="${x}" cy="${y}" r="10.5" fill="${fill}" stroke="#2a1206" stroke-width="1.2"/>` +
      `<text x="${x}" y="${y + 4}" text-anchor="middle" font-family="Cinzel,serif" font-weight="700" font-size="11" fill="${farbe}">${i + 1}</text>`;
  }).join("");
}

// Der Zeppelin, Seitenansicht. viewBox 0 0 400 190.
function schiffZeppelinSvg(p, s) {
  const rippen = [];
  for (let x = 56; x < 372; x += 21) rippen.push(`<path d="M${x} 40 Q${x + 6} 84 ${x} 128"/>`);
  const naehte = [-0.75, -0.45, -0.15, 0.15, 0.45, 0.75].map((k) => `<path d="M28 84 Q205 ${Math.round(84 + k * 82)} 378 84"/>`).join("");
  let baender = "";
  [112, 212, 312].forEach((x) => {
    baender += `<rect x="${x - 3}" y="38" width="6" height="92" fill="url(#${p}messV)"/>`;
    for (let y = 48; y < 124; y += 6) baender += `<circle cx="${x}" cy="${y}" r=".9" fill="#3a2408"/>`;
  });
  let nieten = "";
  for (let a = 110; a <= 250; a += 14) {
    const r = (a * Math.PI) / 180;
    nieten += `<circle cx="${_f(378 + 23 * Math.cos(r))}" cy="${_f(84 + 23 * Math.sin(r))}" r="1.1" fill="#4a2e0c"/>`;
  }
  const fenster = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `<rect x="${192 + i * 10}" y="146" width="6" height="7" rx="1.6" fill="url(#${p}licht)"/>`).join("");
  const propeller = (cx, cy) => `<ellipse cx="${cx}" cy="${cy}" rx="3.2" ry="14" fill="#fff6e0" opacity=".16"/>
    <ellipse cx="${cx}" cy="${cy}" rx="2.4" ry="14" fill="none" stroke="#fff3d6" stroke-width=".5" opacity=".35"/>
    <path d="M${cx} ${cy} l-1 -12 2 0z M${cx} ${cy} l-1 11 2 0z" fill="#3a2410" opacity=".55"/>
    <circle cx="${cx}" cy="${cy}" r="2.4" fill="url(#${p}messR)" stroke="#3a2408" stroke-width=".5"/>`;
  const motor = (cx, cy, l) => `<path d="M${cx} ${cy - 9} L${cx + 2} ${cy - 3}" stroke="#3a2408" stroke-width="1.6"/>
    <path d="M${cx - l} ${cy} C${cx - l} ${cy - 6} ${cx + l - 4} ${cy - 7} ${cx + l} ${cy} C${cx + l - 4} ${cy + 7} ${cx - l} ${cy + 6} ${cx - l} ${cy}Z" fill="url(#${p}messV)" stroke="#3a2408" stroke-width=".8"/>
    <path d="M${cx - l + 5} ${cy - 4.5} v9 M${cx - l + 9} ${cy - 5.5} v11 M${cx - l + 13} ${cy - 6} v12" stroke="#5a3a12" stroke-width=".7" opacity=".8"/>
    <rect x="${cx + 2}" y="${cy - 10}" width="3" height="5" fill="#5a3a12"/>${propeller(cx - l - 2, cy)}`;
  // Dampf nur, solange der Antrieb läuft.
  const dampf = s.teile.antrieb === "zerstoert" ? "" : `<g filter="url(#${p}weich)" fill="#fffaf0">${
    [0, 1, 2, 3, 4].map((k) => `<circle cx="${132 - k * 13}" cy="${124 - k * 6}" r="${_f(3 + k * 2.4)}" opacity="${_f(0.55 - k * 0.1)}"/>`).join("")}${
    [0, 1, 2, 3].map((k) => `<circle cx="${300 - k * 12}" cy="${118 - k * 5}" r="${_f(2.6 + k * 2)}" opacity="${_f(0.45 - k * 0.09)}"/>`).join("")}</g>`;
  const schief = schiffWrack(s) ? ` transform="rotate(7 205 95)"` : "";
  return `<g${schief}><defs>
    <linearGradient id="${p}huelle" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6e7c4"/><stop offset=".3" stop-color="#dcbd84"/><stop offset=".68" stop-color="#9c7444"/><stop offset="1" stop-color="#432b12"/></linearGradient>
    <radialGradient id="${p}glanz" cx=".58" cy=".18" r=".55"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
    <linearGradient id="${p}rand" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2a1606" stop-opacity=".55"/><stop offset=".18" stop-color="#2a1606" stop-opacity="0"/><stop offset=".85" stop-color="#2a1606" stop-opacity="0"/><stop offset="1" stop-color="#2a1606" stop-opacity=".35"/></linearGradient>
    <linearGradient id="${p}messV" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a4512"/><stop offset=".3" stop-color="#f7dc8e"/><stop offset=".55" stop-color="#c3923a"/><stop offset="1" stop-color="#4e300a"/></linearGradient>
    <radialGradient id="${p}messR" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff0b8"/><stop offset=".35" stop-color="#d9a84c"/><stop offset=".8" stop-color="#7a5018"/><stop offset="1" stop-color="#3e2606"/></radialGradient>
    <linearGradient id="${p}holz" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a4a22"/><stop offset=".5" stop-color="#5a2c12"/><stop offset="1" stop-color="#26100a"/></linearGradient>
    <linearGradient id="${p}flosse" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7d4520"/><stop offset="1" stop-color="#2e140a"/></linearGradient>
    <radialGradient id="${p}licht" cx=".5" cy=".5" r=".7"><stop offset="0" stop-color="#fff4c6"/><stop offset=".6" stop-color="#ffc35a"/><stop offset="1" stop-color="#c0701c"/></radialGradient>
    <radialGradient id="${p}feuer" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff2b0"/><stop offset=".4" stop-color="#ff9a2a" stop-opacity=".9"/><stop offset="1" stop-color="#ff5a1a" stop-opacity="0"/></radialGradient>
    <radialGradient id="${p}mg" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff0b8"/><stop offset=".45" stop-color="#d9a84c"/><stop offset="1" stop-color="#7a5018"/></radialGradient>
    <radialGradient id="${p}mr" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ff9a6a"/><stop offset=".5" stop-color="#c0301a"/><stop offset="1" stop-color="#6a1206"/></radialGradient>
    <radialGradient id="${p}mglow"><stop offset="0" stop-color="#ff6a3a" stop-opacity=".55"/><stop offset="1" stop-color="#ff6a3a" stop-opacity="0"/></radialGradient>
    <clipPath id="${p}clip"><path d="${SCHIFF_HUELLE}"/></clipPath>
    <filter id="${p}weich" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6"/></filter>
    <filter id="${p}schatten" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#120600" flood-opacity=".5"/></filter>
  </defs>${dampf}
  <g filter="url(#${p}schatten)">
    <path d="M102 54 L80 22 L56 20 L48 66 Z" fill="url(#${p}flosse)" stroke="#c99a45" stroke-width="1.4"/>
    <path d="M102 114 L80 146 L56 148 L48 102 Z" fill="url(#${p}flosse)" stroke="#c99a45" stroke-width="1.4"/>
    <path d="M64 24 L62 62 M78 26 L76 58 M64 144 L62 106 M78 142 L76 110" stroke="#c99a45" stroke-width=".7" opacity=".55"/>
    <path d="M56 20 L54 8 L72 13 Z" fill="#b8432a"/>
    <g stroke="#2e1a0a" stroke-width=".7" opacity=".8"><path d="M186 122 L192 141 M282 120 L276 141 M206 124 L200 141 M262 124 L268 141"/>
      <path d="M150 121 L152 128 M318 117 L318 124" stroke-width="1.4"/></g>
    <path d="${SCHIFF_HUELLE}" fill="url(#${p}huelle)"/>
    <g clip-path="url(#${p}clip)">
      <g fill="none" stroke="#4a2f14" stroke-width=".7" opacity=".38">${naehte}</g>
      <g fill="none" stroke="#4a2f14" stroke-width=".8" opacity=".42">${rippen.join("")}</g>
      ${baender}
      <text x="212" y="90" text-anchor="middle" font-family="Cinzel, Georgia, serif" font-weight="700" font-size="13.5" letter-spacing="3.2" fill="#4a2b10" opacity=".62">${esc((s.name || "").toUpperCase())}</text>
      <circle cx="378" cy="84" r="25" fill="url(#${p}messR)"/>${nieten}
      <circle cx="28" cy="84" r="16" fill="url(#${p}messR)" opacity=".9"/>
      <path d="${SCHIFF_HUELLE}" fill="url(#${p}rand)"/><path d="${SCHIFF_HUELLE}" fill="url(#${p}glanz)"/>
      <ellipse cx="236" cy="56" rx="110" ry="5" fill="#fff" opacity=".22"/>
    </g>
    <path d="${SCHIFF_HUELLE}" fill="none" stroke="#2e1a08" stroke-width="1.1" opacity=".8"/>
    <path d="M102 87 L56 83 L52 92 L100 93 Z" fill="url(#${p}flosse)" stroke="#c99a45" stroke-width="1.2"/>
    ${motor(152, 134, 17)}${motor(320, 130, 15)}
    <path d="M176 140 L292 140 Q296 152 284 161 Q240 169 196 163 Q180 157 176 140 Z" fill="url(#${p}holz)" stroke="#1c0c04" stroke-width=".9"/>
    <rect x="176" y="139" width="116" height="3.2" fill="url(#${p}messV)"/>
    <path d="M181 157 Q240 166 288 156" fill="none" stroke="#c99a45" stroke-width=".9" opacity=".8"/>
    ${fenster}<path d="M276 145 L288 145 Q289 151 284 155 L276 155 Z" fill="url(#${p}licht)" opacity=".95"/>
    <path d="M240 162 q2 10 -3 16" fill="none" stroke="#2e1a0a" stroke-width=".6" opacity=".7"/><circle cx="237" cy="178" r="1.6" fill="#7a5018"/>
  </g>${schiffSchadenSvg(p, s)}${schiffMarkenSvg(p, s)}</g>`;
}

// Abendhimmel mit Schwebe-Inseln, Schiff mittendrin. h = Höhe der viewBox.
function schiffSzeneSvg(p, s, h, dx, dy, mass) {
  const insel = (x, y, sk, farbe, op) => `<g transform="translate(${x} ${y}) scale(${sk})" opacity="${op}">
    <path d="M-40 0 C-30 -8 30 -9 44 -1 C38 10 20 16 12 34 C8 44 2 58 -2 66 C-6 52 -14 40 -22 24 C-30 14 -42 8 -40 0Z" fill="${farbe}"/>
    <path d="M-36 -2 C-22 -12 26 -13 42 -3 C30 -6 -20 -6 -36 -2Z" fill="#3e5a3a" opacity=".8"/>
    <path d="M-10 30 q-2 10 2 20 M6 36 q3 9 -1 16 M-20 20 q-3 8 0 14" stroke="${farbe}" stroke-width="1.2" fill="none"/>
    <path d="M18 -4 l0 -10 M14 -10 l4 -6 4 6" stroke="#3a4e34" stroke-width="1.5" fill="#3a4e34"/></g>`;
  let sterne = "";
  for (let i = 0; i < 22; i++) sterne += `<circle cx="${(i * 73) % 400}" cy="${((i * 37) % 60) + 4}" r="${_f(0.5 + (i % 3) * 0.3)}" opacity="${_f(0.3 + (i % 4) * 0.15)}"/>`;
  return `<svg viewBox="0 0 400 ${h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs>
    <linearGradient id="${p}himmel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#182543"/><stop offset=".35" stop-color="#3f4468"/><stop offset=".62" stop-color="#9a6a6a"/><stop offset=".85" stop-color="#e49a62"/><stop offset="1" stop-color="#f6c886"/></linearGradient>
    <radialGradient id="${p}sonne" cx=".78" cy=".86" r=".5"><stop offset="0" stop-color="#fff1c4" stop-opacity=".95"/><stop offset=".25" stop-color="#ffc77a" stop-opacity=".55"/><stop offset="1" stop-color="#ff9a5a" stop-opacity="0"/></radialGradient>
    <filter id="${p}wolke" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="5"/></filter>
    <filter id="${p}wolke2" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="2.4"/></filter></defs>
    <rect width="400" height="${h}" fill="url(#${p}himmel)"/><rect width="400" height="${h}" fill="url(#${p}sonne)"/>
    <g fill="#fff">${sterne}</g>
    <g filter="url(#${p}wolke)" fill="#f7d6b8" opacity=".45"><ellipse cx="80" cy="70" rx="90" ry="9"/><ellipse cx="330" cy="54" rx="80" ry="7"/></g>
    ${insel(70, 120, 1.25, "#3a3550", 0.65)}${insel(338, 98, 0.7, "#3f3956", 0.55)}${insel(300, 196, 1.6, "#2a2033", 0.9)}
    <g filter="url(#${p}wolke)" fill="#ffd9b0" opacity=".55"><ellipse cx="200" cy="${h - 38}" rx="220" ry="16"/></g>
    <g transform="translate(${dx} ${dy}) scale(${mass})">${schiffZeppelinSvg(p + "z", s)}</g>
    <g filter="url(#${p}wolke2)" fill="#fde3c6" opacity=".8"><ellipse cx="60" cy="${h - 14}" rx="110" ry="14"/><ellipse cx="360" cy="${h - 8}" rx="120" ry="16"/><ellipse cx="210" cy="${h + 4}" rx="140" ry="14"/></g>
    <path d="M300 40 l4 3 4 -3 M318 30 l3 2 3 -2 M286 52 l3 2 3 -2" stroke="#1a1426" stroke-width="1" fill="none" opacity=".6"/></svg>`;
}

function schiffBuehneHtml(s, sl) {
  const bild = s.bild
    ? `<img class="ls-foto" src="${esc(s.bild)}" alt="">`
    : sl ? schiffSzeneSvg("sfs", s, 260, 100, 52, 0.5) : schiffSzeneSvg("sfh", s, 236, 34, 26, 0.84);
  const schild = s.name || s.art
    ? `<div class="ls-schild">${s.name ? `<b class="ls-messing">${esc(s.name)}</b>` : ""}${s.art ? `<small>${esc(s.art)}</small>` : ""}</div>` : "";
  return `${bild}${schild}`;
}

function schiffTrefferHtml(s, sl) {
  let html = "";
  for (let i = 1; i <= s.haelt; i++) {
    const voll = s.schaden >= i ? " voll" : "";
    html += sl ? `<button type="button" class="ls-pip${voll}" data-act="schiff-schaden" data-n="${i}" aria-label="${i} Treffer"></button>`
      : `<i class="ls-pip${voll}"></i>`;
  }
  const wrack = schiffWrack(s) ? " an" : "";
  html += sl ? `<button type="button" class="ls-wrack${wrack}" data-act="schiff-schaden" data-n="${s.haelt + 1}">Wrack</button>`
    : `<em class="ls-wrack${wrack}">Wrack</em>`;
  return `<span class="ls-treffer">${html}</span>`;
}

function schiffTeileHtml(s, sl) {
  return SCHIFF_TEILE.map(([k, name], i) => {
    const z = s.teile[k];
    const inhalt = `<span class="nr">${i + 1}</span>${name}<em>${SCHIFF_ZUSTAND[z]}</em>`;
    const klasse = `ls-teil z-${z}`;
    if (!sl) return `<div class="${klasse}">${inhalt}</div>`;
    const offen = App.schiffTeil === k;
    const wahl = offen ? `<div class="ls-wahl">${Object.entries(SCHIFF_ZUSTAND).map(([w, t]) =>
      `<button type="button" class="z-${w}${w === z ? " an" : ""}" data-act="schiff-teil" data-teil="${k}" data-zustand="${w}"><i></i>${t}</button>`).join("")}</div>` : "";
    return `<div class="ls-teil-platz"><button type="button" class="${klasse}${offen ? " offen" : ""}" data-act="schiff-teil-auf" data-teil="${k}">${inhalt}</button>${wahl}</div>`;
  }).join("");
}

function schiffKiste(gross) { return `<i class="ls-kiste ${gross ? "g" : "k"}"></i>`; }

// Spieler: Karte im Reiter „Gruppe" unter den Mitspielern. Erst sichtbar,
// wenn der SL dem Schiff einen Namen gegeben hat (vorher gibt es keins).
function schiffKarteHtml() {
  const s = schiffStand();
  if (!s || !s.name || !funktionAn("schiff")) return "";
  const med = (wert, klein, titel) => `<div class="ls-med"><div class="ls-ring"><b>${wert}</b>${klein ? `<i>${klein}</i>` : ""}</div><span>${titel}</span></div>`;
  return `<div class="ls-wrap"><h2 class="gr-titel">Unser Schiff</h2><div class="gr-zier"></div>
    <div class="ls-karte">
      <div class="ls-buehne">${schiffBuehneHtml(s, false)}</div>
      <div class="ls-medaillen">
        ${med(s.robustheit, s.panzer ? `Panzer ${s.panzer}` : "", "Robustheit")}
        ${med(s.tempo, "", "Tempo")}
        ${med(s.crew, s.crewMax ? `von ${s.crewMax}` : "", "Crew")}
      </div>
      <div class="ls-zeile"><span class="ls-l">Schaden</span>${schiffTrefferHtml(s, false)}</div>
      <div class="ls-teile">${schiffTeileHtml(s, false)}</div>
      <div class="ls-zeile"><span class="ls-l">Proviant</span><span class="ls-wert">${s.proviant} <small>Tage</small></span></div>
      <div class="ls-zeile"><span class="ls-l">Lager</span><span class="ls-lager">
        <span class="ls-wert">${schiffKiste(true)} ${s.lagerGross} <small>groß</small></span>
        <span class="ls-wert">${schiffKiste(false)} ${s.lagerKlein} <small>klein</small></span></span></div>
      ${eigAmSchiffHtml()}
    </div></div>`;
}

// SL: Zahl mit − / Feld / +. Das Feld nimmt auch direkt getippte Zahlen
// (Tempo 30 sind sonst 30 Klicks).
function schiffStepper(feld, titel, wert) {
  // Bewusst kein <label>: ein Tipp auf die Überschrift löste sonst das „−" aus.
  return `<div class="ls-feld"><span>${titel}</span><span class="ls-st">
    <button type="button" data-act="schiff-plus" data-feld="${feld}" data-schritt="-1" aria-label="${titel} weniger">−</button>
    <input type="number" inputmode="numeric" min="0" value="${wert}" data-act="schiff-zahl" data-feld="${feld}">
    <button type="button" data-act="schiff-plus" data-feld="${feld}" data-schritt="1" aria-label="${titel} mehr">+</button></span></div>`;
}

function renderSchiffPanel() {
  const s = schiffStand();
  if (!s) return "";
  const bildKnopf = `<label class="ls-bildwahl">${typeof symbolSvg === "function" ? symbolSvg("camera") : "📷"} ${s.bild ? "Bild ändern" : "Eigenes Bild"}
      <input type="file" accept="image/*" data-act="schiff-bild" hidden></label>${s.bild ? `<button type="button" class="ls-bildwahl weg" data-act="schiff-bild-weg">Zeichnung</button>` : ""}`;
  return section("schiff", "Unser Schiff", `<div class="ls-sl">
    <div class="ls-buehne">${schiffBuehneHtml(s, true)}<div class="ls-bildknoepfe">${bildKnopf}</div></div>
    <div class="ls-form">
      <div class="ls-kopf">
        <label class="ls-feld"><span>Name</span><input type="text" class="ls-in ls-titel" maxlength="40" value="${esc(s.name)}" placeholder="Name des Schiffs" data-act="schiff-text" data-feld="name"></label>
        <label class="ls-feld"><span>Art</span><input type="text" class="ls-in" maxlength="60" value="${esc(s.art)}" placeholder="z. B. Leichter Kreuzer" data-act="schiff-text" data-feld="art"></label>
      </div>
      <div class="ls-raster">
        ${schiffStepper("robustheit", "Robustheit", s.robustheit)}${schiffStepper("panzer", "Panzer", s.panzer)}
        ${schiffStepper("tempo", "Tempo", s.tempo)}${schiffStepper("proviant", "Proviant (Tage)", s.proviant)}
        ${schiffStepper("crew", "Crew", s.crew)}${schiffStepper("crewMax", "Crew voll", s.crewMax)}
        ${schiffStepper("lagerGross", "Lager groß", s.lagerGross)}${schiffStepper("lagerKlein", "Lager klein", s.lagerKlein)}
      </div>
      <div class="ls-unten">
        <div class="ls-schaden"><span class="ls-l">Schaden</span>${schiffTrefferHtml(s, true)}</div>
        ${schiffStepper("haelt", "Hält aus (Treffer)", s.haelt)}
      </div>
      <div class="ls-teile">${schiffTeileHtml(s, true)}</div>
    </div></div>`);
}

async function schiffBildHochladen(file) {
  if (!file) return;
  const fd = new FormData();
  fd.append("file", await bildFuersHochladen(file));
  try {
    const res = await fetch("/api/upload", { method: "POST", body: fd });
    if (res.ok) { const j = await res.json(); gmAction({ type: "schiff", bild: j.url }); }
    else if (res.status === 413) hinweis("Bild ist zu groß (max. 8 MB).");
    else hinweis(res.status === 507 ? "Festplatte am Laptop ist voll." : "Upload fehlgeschlagen.");
  } catch { hinweis("Upload fehlgeschlagen."); }
}

// Eigene Klick-/Änderungs-Handler (Knöpfe heißen alle „schiff-…"), wie aufnahme.js.
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-act^='schiff-']");
  if (!t || App.role !== "gm") {
    // Klick daneben schließt die Teil-Auswahl.
    if (App.schiffTeil && !e.target.closest(".ls-wahl")) { App.schiffTeil = null; render(); }
    return;
  }
  const act = t.dataset.act;
  const s = schiffStand();
  if (!s) return;
  if (act === "schiff-plus") {
    e.preventDefault();
    gmAction({ type: "schiff", feld: t.dataset.feld, plus: Number(t.dataset.schritt) });
  } else if (act === "schiff-schaden") {
    const n = Number(t.dataset.n);
    // Noch mal auf den letzten vollen Kreis: wieder einen weniger.
    gmAction({ type: "schiff", werte: { schaden: s.schaden === n ? n - 1 : n } });
  } else if (act === "schiff-teil-auf") {
    App.schiffTeil = App.schiffTeil === t.dataset.teil ? null : t.dataset.teil;
    render();
  } else if (act === "schiff-teil") {
    App.schiffTeil = null;
    gmAction({ type: "schiff", teil: t.dataset.teil, zustand: t.dataset.zustand });
    render();
  } else if (act === "schiff-bild-weg") {
    gmAction({ type: "schiff", bild: null });
  }
});
document.addEventListener("change", (e) => {
  const t = e.target.closest("[data-act^='schiff-']");
  if (!t || App.role !== "gm") return;
  const act = t.dataset.act;
  if (act === "schiff-text") gmAction({ type: "schiff", werte: { [t.dataset.feld]: t.value } });
  else if (act === "schiff-zahl") {
    const n = parseInt(t.value, 10);
    if (!isNaN(n)) gmAction({ type: "schiff", werte: { [t.dataset.feld]: n } });
  } else if (act === "schiff-bild") {
    schiffBildHochladen(t.files[0]);
    t.value = "";                    // dasselbe Bild nochmal wählen geht sonst nicht
  }
});

// D „Treffer-Moment" (Kalle 04.12.2026: „D übrigens auch gut"): trägt der SL
// beim Schiff Schaden ein, zeigt jedes Handy kurz das getroffene Schiff groß.
// Merker ab dem ersten Stand nach dem Laden - sonst käme der letzte Treffer bei
// jedem Neuladen noch einmal (wie bei den Kampf-Meldungen, Rundgang 01.12.).
function schiffMomentPruefen() {
  const s = schiffStand();
  if (!s || !s.name || !funktionAn("schiff")) { App._schiffSchaden = s ? s.schaden : undefined; return; }
  const vorher = App._schiffSchaden;
  App._schiffSchaden = s.schaden;
  if (vorher === undefined || s.schaden <= vorher) return;
  schiffMomentZeigen(s);
}

function schiffMomentZeigen(s) {
  document.querySelectorAll(".ls-moment").forEach((e) => e.remove());
  const wrack = schiffWrack(s);
  const el = document.createElement("div");
  el.className = "ls-moment" + (wrack ? " wrack" : "");
  el.innerHTML = `<div class="ls-moment-karte">
      <svg viewBox="0 0 400 190" aria-hidden="true">${schiffZeppelinSvg("lsm", s)}</svg>
      <h3 class="ls-messing">${wrack ? "Wrack!" : "Treffer!"}</h3>
      <p>${esc(s.name)}</p>
      ${schiffTrefferHtml(s, false)}
    </div>`;
  el.addEventListener("click", () => el.remove());
  document.body.appendChild(el);
  setTimeout(() => el.classList.add("weg"), 3200);
  setTimeout(() => el.remove(), 3700);
}
