// Weitere Joker-Stile: Blitz, Schwingen, Astrolab (seit 2.0.54, 08.12.2026).
//
// Bis dahin lagen hier geparkte Stile (im Spiel nur Riss, Siegel, Glyphen,
// Orbit). Mit der Prachtkarte kamen erst alle ins Spiel; Kalle hat danach
// ausgesiebt: Ritual ging im Siegel auf, Zerrissen, Entladung, Splitter und
// Aura sind ganz raus.
//
// Nutzt Bausteine aus cards.js (jokerMotiv, jokerTitel, jokerRahmen,
// jokerFunken, randLichtDefs, VIGNETTE) – muss also direkt NACH cards.js
// geladen werden (index.html, tv.html, _lab.html).

// --- Blitz – schlägt in den Stein, Strom läuft durch den Messingrahmen ------
// Überarbeitet 08.12.2026: vorher sprangen drei kleine Bögen am Rand, kaum zu
// sehen. Jetzt fährt alle 3,2 s ein Blitz von oben in den Stein, das Licht
// läuft in beide Richtungen um den Rahmen, dazwischen knistert es kurz.
const BL_T = 3.2;
function jokerBlitz(uid, p, image) {
  const rl = randLichtDefs(uid, p);
  const z = (w, k) => `values="${w}" keyTimes="${k}" dur="${BL_T}s" repeatCount="indefinite"`;
  const formen = [0, 1, 2].map((k) => blitzPfad(108 + k * 10, -70, 120, 2, (k - 1) * 22, 211 + k * 13));
  const form = (farbe, w, op) => `<path d="${formen[0]}" stroke="${farbe}" stroke-width="${w}" opacity="${op}">
      <animate attributeName="d" values="${formen.join(";")}" dur="${BL_T * 3}s" repeatCount="indefinite" calcMode="discrete"/></path>`;
  const einschlag = `<g opacity="0" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <animate attributeName="opacity" ${z("0;1;0.3;1;0;0", "0;0.02;0.05;0.08;0.22;1")}/>
      ${form(p.glow, 16, 0.16)}${form(p.glow, 5, 0.6)}${form(p.hot, 2, 1)}
      <circle cx="120" cy="4" r="26" fill="url(#${uid}kranz)"/></g>`;
  const umlauf = `M120,4 H220 Q236,4 236,20 V316 Q236,332 220,332 H20 Q4,332 4,316 V20 Q4,4 20,4 Z`;
  const strom = (richtung) => `<path d="${umlauf}" pathLength="100" fill="none" stroke-linecap="round" stroke="${p.hot}" stroke-width="3"
      stroke-dasharray="10 90" stroke-dashoffset="0" opacity="0">
      <animate attributeName="stroke-dashoffset" ${z(`0;0;${richtung * 50};${richtung * 50}`, "0;0.04;0.36;1")}/>
      <animate attributeName="opacity" ${z("0;0;1;1;0;0", "0;0.04;0.06;0.32;0.38;1")}/></path>
    <path d="${umlauf}" pathLength="100" fill="none" stroke="${p.glow}" stroke-width="12" stroke-dasharray="14 86" opacity="0">
      <animate attributeName="stroke-dashoffset" ${z(`2;2;${richtung * 50 + 2};${richtung * 50 + 2}`, "0;0.04;0.36;1")}/>
      <animate attributeName="opacity" ${z("0;0;0.4;0.4;0;0", "0;0.04;0.06;0.32;0.38;1")}/></path>`;
  // Restknistern auf dem Rahmen: kleine Bögen, die kurz aufflackern.
  const knistern = [[4, 90, 4, 128, 10, 0.6], [236, 220, 236, 258, -10, 1.5], [60, 332, 100, 332, -9, 2.3], [180, 4, 214, 4, 9, 1.0]]
    .map(([x1, y1, x2, y2, b, d], i) => `<path d="${blitzPfad(x1, y1, x2, y2, b, 31 + i * 17)}" fill="none" stroke="${p.hot}" stroke-width="1.3" opacity="0">
      <animate attributeName="opacity" values="0;1;0;0.8;0;0" keyTimes="0;0.03;0.06;0.09;0.14;1" dur="${BL_T}s" begin="${d}s" repeatCount="indefinite"/></path>`).join("");
  return `${rl}
    ${jokerMotiv(uid, p, image)}
    <rect x="4" y="4" width="${CARD_W - 8}" height="${CARD_H - 8}" fill="url(#${uid}rand)" clip-path="url(#${uid}k)"/>${VIGNETTE(uid)}
    <rect x="4" y="4" width="${CARD_W - 8}" height="${CARD_H - 8}" fill="url(#${uid}rl)" opacity="0" clip-path="url(#${uid}k)">
      <animate attributeName="opacity" ${z("0;0.3;0.08;0.24;0;0", "0;0.02;0.05;0.08;0.22;1")}/></rect>
    ${jokerFunken(p, [[40, 300, 110, 1.8, 2.6, 0], [120, 318, 140, 1.5, 3.1, 1.1], [196, 306, 120, 2, 2.8, 0.5]])}
    ${jokerTitel(uid, p)}
    ${jokerRahmen(uid, p)}
    ${strom(1)}${strom(-1)}${knistern}
    <g class="joker-aussen">${einschlag}</g>`;
}


function blitzPfad(x1, y1, x2, y2, bauch, saat) {
  let s = saat;
  const zufall = () => { s = (s * 9301 + 49297) % 233280; return s / 233280 - 0.5; };
  const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
  const nx = -dy / len, ny = dx / len;
  let d = `M${x1},${y1}`;
  for (let i = 1; i < 6; i++) {
    const t = i / 6, aus = bauch * 4 * t * (1 - t) + zufall() * 16;
    d += ` L${(x1 + dx * t + nx * aus).toFixed(1)},${(y1 + dy * t + ny * aus).toFixed(1)}`;
  }
  return d + ` L${x2},${y2}`;
}

// --- Schwingen – zwei Lichtflügel ------------------------------------
// Kalle 08.12.2026 (aus A/B/C gewählt): Flügel aus Lichtfedern ragen links und
// rechts hinter der Karte hervor und schlagen langsam (rotate um den Ansatz).
// Liegen außen (joker-aussen), das Charakterbild bleibt frei.
function jokerSchwingen(uid, p, image) {
  const feder = (i, n) => {
    const w = -58 + i * (82 / (n - 1));            // Fächerwinkel
    const len = 165 - i * 14;
    return `<g transform="rotate(${w.toFixed(1)})">
      <path d="M0 0 C ${len * 0.25} -13, ${len * 0.8} -16, ${len} -1 C ${len * 0.72} 7, ${len * 0.3} 9, 0 0 Z"
        fill="url(#${uid}fe)" stroke="${p.hot}" stroke-width="0.9" stroke-opacity="0.7"/>
      <path d="M4 0 L${len - 8} -3" stroke="${p.hot}" stroke-width="0.6" opacity="0.6"/></g>`;
  };
  const fluegel = (seite) => `<g transform="translate(${seite < 0 ? 40 : 200} 120) scale(${seite < 0 ? -1 : 1} 1)">
      <g><animateTransform attributeName="transform" type="rotate" values="6;-8;6" dur="3.6s" repeatCount="indefinite"/>
        ${Array.from({ length: 7 }, (_, i) => feder(i, 7)).join("")}
        ${Array.from({ length: 4 }, (_, i) => `<g transform="rotate(${-40 + i * 16}) scale(0.62)">${feder(i, 4).replace(/^<g transform="rotate\([^)]*\)">/, "<g>")}</g>`).join("")}
      </g></g>`;
  return `
    <defs><linearGradient id="${uid}fe" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="${p.hot}" stop-opacity="0.95"/><stop offset="45%" stop-color="${p.glow}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="${p.glow}" stop-opacity="0.05"/></linearGradient></defs>
    <g class="joker-aussen">
      <ellipse cx="120" cy="140" rx="190" ry="90" fill="url(#${uid}kranz)" opacity="0.5">
        <animate attributeName="opacity" values="0.3;0.6;0.3" dur="3.6s" repeatCount="indefinite"/></ellipse>
      ${fluegel(-1)}${fluegel(1)}
    </g>
    ${jokerMotiv(uid, p, image)}
    <rect x="4" y="4" width="${CARD_W - 8}" height="${CARD_H - 8}" fill="url(#${uid}rand)" clip-path="url(#${uid}k)"/>
    ${jokerFunken(p, [[30, 140, 110, 1.6, 3.4, 0.2], [210, 130, 120, 1.8, 3.8, 1.3], [120, 250, 130, 1.4, 4.2, 2.1]])}
    ${jokerTitel(uid, p)}
    ${jokerRahmen(uid, p)}`;
}

// --- Astrolab – Messingringe hinter der Karte -------------------------
// Kalle 08.12.2026: wie ein Navigationsgerät auf dem Luftschiff - zwei
// Messingringe (Skala, römische Ziffern) drehen gegeneinander, ein Zeiger läuft
// außen um. Messing aus jokerDefs (${uid}ms), alles nur rotate.
function jokerAstrolab(uid, p, image) {
  const striche = (r, n, lang) => Array.from({ length: n }, (_, i) =>
    `<line x1="0" y1="${-r}" x2="0" y2="${-r + (i % 5 ? lang * 0.5 : lang)}" transform="rotate(${(i * 360) / n})"/>`).join("");
  const zeichen = (r) => ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"].map((t, i) =>
    `<text transform="rotate(${i * 30}) translate(0 ${-r})" font-size="9" text-anchor="middle" dominant-baseline="central"
      font-family="Cinzel, Georgia, serif" fill="#3a2508">${t}</text>`).join("");
  const ring = (r, breite, dur, richtung, inhalt) => `<g><animateTransform attributeName="transform" type="rotate" values="0;${360 * richtung}" dur="${dur}s" repeatCount="indefinite"/>
      <circle r="${r}" fill="none" stroke="#2a1a06" stroke-width="${breite + 2.5}"/>
      <circle r="${r}" fill="none" stroke="url(#${uid}ms)" stroke-width="${breite}"/>
      ${inhalt}</g>`;
  return `
    <g class="joker-aussen" transform="translate(120 160)">
      <circle r="200" fill="url(#${uid}kranz)" opacity="0.3"><animate attributeName="opacity" values="0.2;0.45;0.2" dur="4s" repeatCount="indefinite"/></circle>
      ${ring(184, 9, 60, 1, `<g stroke="#3a2508" stroke-width="1">${striche(184, 72, 7)}</g>`)}
      ${ring(168, 12, 44, -1, zeichen(168))}
      <g><animateTransform attributeName="transform" type="rotate" values="0;360" dur="20s" repeatCount="indefinite"/>
        <path d="M-4 -196 L0 -212 L4 -196 Z M-4 196 L0 212 L4 196 Z" fill="url(#${uid}ms)" stroke="#2a1a06" stroke-width="0.8"/>
        <circle cx="0" cy="-203" r="3" fill="${p.glow}"/></g>
    </g>
    ${jokerMotiv(uid, p, image)}
    <rect x="4" y="4" width="${CARD_W - 8}" height="${CARD_H - 8}" fill="url(#${uid}rand)" clip-path="url(#${uid}k)"/>
    ${jokerFunken(p, [[60, 240, 110, 1.5, 3.6, 0.3], [180, 230, 120, 1.7, 4, 1.6]])}
    ${jokerTitel(uid, p)}
    ${jokerRahmen(uid, p)}`;
}

// Anmelden: alle Stile sind wählbar (⚙ → Joker), neu Angehakte gelten sofort.
// Kalle 08.12.2026: Ritual (in Siegel aufgegangen), Zerrissen, Entladung,
// Splitter und Aura sind raus - gemerkte Auswahl filtert setJokerAuswahl.
Object.assign(JOKER_BAU, { blitz: jokerBlitz, schwingen: jokerSchwingen, astrolab: jokerAstrolab });
Object.assign(JOKER_NAMEN, { blitz: "⚡ Blitz", schwingen: "🪽 Schwingen", astrolab: "🧭 Astrolab" });
JOKER_STILE.push("blitz", "schwingen", "astrolab");
Cards.setJokerAuswahl(null);   // Standard = alle
