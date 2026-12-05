// Mimi die Katze – ein verstecktes, rein optisches Gimmick, pro Gerät (SL und
// jedes Handy für sich). Kein Schalter mehr (Kalle, 29.11.2026: „sehr
// versteckt"): Mimi ist eine Streunerin und muss Vertrauen fassen.
//
// Vertrauen: Anfangs lugt sie nur sehr selten und ganz kurz herein, und nur,
// wenn gerade jemand aufs Gerät schaut. Wer sie antippt, solange sie lugt, hat
// sie „erwischt" – dann bleibt sie eine Weile und lässt sich streicheln,
// füttern, tränken, bespielen. Jede gute Tat gibt Vertrauen, höchstens
// TAGES_GRENZE am Tag, damit es sich über 20–40 Abende streckt (Kalle). Je
// mehr Vertrauen, desto öfter kommt sie, desto länger bleibt sie und desto
// mehr Faxen macht sie. Grob: Stufe 1 nach 2–3 Abenden, Deine Katze (Stufe 4)
// frühestens nach 10, eher nach 20–30 Abenden.
//
// Finden: (A) sie kommt von selbst, manchmal führt erst eine Pfotenspur zum
// Rand; (B) fünfmal schnell auf den eigenen Namen bzw. die freie Kopfleiste
// (Handy) oder das Logo (SL)
// ruft sie – sie kommt aber wie eine Katze nur, wenn sie will (RUF_CHANCE).
// Lange drücken schickt sie für heute weg.
//
// Schabernack („Sachen verstellen": Karte runterwerfen, Knöpfe drücken, Licht
// aus, Zeilen tauschen …) ist IMMER nur Optik auf diesem Gerät und dreht sich
// nach ein paar Sekunden selbst zurück (Stefan: danach wieder die
// Einstellungen des Nutzers). Mimi klickt nie wirklich und speichert nichts
// außer ihrem Vertrauen. Bei Eingaben/Dialogen/eigenem Zug lässt sie es.
//
// Bewegung nur über transform (translate3d) – früher left/top mit Übergang,
// das musste der Browser jedes Frame neu setzen (am Handy spürbar).

(function () {
  const TV = /\/tv/.test(location.pathname);    // TV: niemand tippt - keine Besuche
  // ---------------------------------------------------------------- Vertrauen
  const SPEICHER = "mimi";
  const STUFEN = [0, 10, 30, 60, 100];          // ab diesem Vertrauen gilt Stufe 0..4
  // Besuche je Minute, in der jemand aufs Gerät schaut. Kalle: ein Abend alle
  // zwei Wochen, ~4 h (19:30–0:30), davon grob 1,5 h aufs Handy geschaut.
  // Stufe 0: etwa einmal je Stunde Hinschauen, Stufe 4: alle ~8 min. Früher
  // 1/120 (jeder zweite Abend) - Kalle 05.12.: zu selten, „eher jede Stunde
  // mal", Kurve sonst gleich, darum alle Stufen anteilig angehoben.
  const BESUCH_PRO_MIN = [1 / 60, 1 / 40, 1 / 28, 1 / 18, 1 / 8];
  const LUGT_MS = [3500, 6000, 10000, 20000, 45000];        // so lange, bis sie wieder weg ist
  const BLEIBT_MS = [40000, 90000, 240000, 480000, 1200000]; // erwischt: so lange bleibt sie
  const RUF_CHANCE = [0.08, 0.2, 0.4, 0.65, 0.9];
  const TAGES_GRENZE = 10;
  // Ein Abend geht bis nach Mitternacht (Kalle: 19:30–0:30) - der „Tag"
  // wechselt darum erst um 6 Uhr früh, sonst gäbe es um 0 Uhr neues Vertrauen.
  const heuteStr = () => new Date(Date.now() - 6 * 3600000).toDateString();
  // v Vertrauen, heute/tag Tagesgrenze, weg = heute weggeschickt, kontakt =
  // zuletzt erwischt, erst = Tag des ersten Erwischens (Jahrestag), tage4/tag4
  // = Abende auf Stufe 4 (Kätzchen), kitz = Kätzchen schon gezeigt.
  let M = { v: 0, tag: "", heute: 0, weg: "", kontakt: 0, erst: "", tage4: 0, tag4: "", kitz: false,
    b: { futter: 70, trinken: 70, spielen: 70 }, btag: "" };
  try { Object.assign(M, JSON.parse(localStorage.getItem(SPEICHER)) || {}); } catch { /* egal */ }
  // Früher gab es den Schalter: wer sie anhatte, kennt sie schon ein bisschen.
  try {
    if (localStorage.getItem("mimi-on") === "1" && !localStorage.getItem(SPEICHER)) M.v = STUFEN[2];
    localStorage.removeItem("mimi-on");
  } catch { /* egal */ }
  // Vermisst dich: drei Wochen nicht erwischt -> eine Stufe scheuer, nie ganz von vorn.
  if (M.kontakt && Date.now() - M.kontakt > 21 * 864e5) {
    const st = STUFEN.reduce((s, g, i) => (M.v >= g ? i : s), 0);
    M.v = Math.max(STUFEN[Math.max(0, st - 1)], M.v - 10);
    M.kontakt = Date.now();
    try { localStorage.setItem(SPEICHER, JSON.stringify(M)); } catch { /* egal */ }
  }
  function sichern() { try { localStorage.setItem(SPEICHER, JSON.stringify(M)); } catch { /* egal */ } }
  const stufe = () => STUFEN.reduce((s, g, i) => (M.v >= g ? i : s), 0);
  // Bedürfnisse (Kalle): Futter, Trinken, Spielen. Pro Abend will sie jedes
  // etwa EINMAL, manches nur jeden zweiten Abend („zu lang" waren erst
  // Echtzeit-Stunden, dann 1–2 h). Darum: neuer Abend würfelt je Bedürfnis
  // aus, ob sie es heute will (75 %: halb leer) oder satt ist (25 %). Danach
  // sinkt es nur noch langsam in Hinschau-Minuten – an einem Abend kommt
  // derselbe Wunsch praktisch nicht zweimal. Unter 55 % wünscht sie es sich.
  const SINKT_PRO_MIN = { futter: 0.08, trinken: 0.1, spielen: 0.07 };
  function beduerfnisse() {
    if (!M.b) M.b = { futter: 70, trinken: 70, spielen: 70 };
    if (M.btag !== heuteStr()) {
      M.btag = heuteStr();
      for (const k in SINKT_PRO_MIN) M.b[k] = Math.random() < 0.75 ? 20 + Math.random() * 30 : 85 + Math.random() * 15;
    }
    return M.b;
  }
  function beduerfnisseSinken(min) {
    const b = beduerfnisse();
    for (const k in SINKT_PRO_MIN) b[k] = Math.max(0, b[k] - SINKT_PRO_MIN[k] * min);
    sichern();
  }
  const fehltAmMeisten = () => {
    const b = beduerfnisse();
    const k = Object.keys(SINKT_PRO_MIN).sort((x, y) => b[x] - b[y])[0];
    return b[k] < 55 ? k : null;
  };
  function vertrauen(n) {
    if (M.tag !== heuteStr()) { M.tag = heuteStr(); M.heute = 0; }
    const vorher = stufe();
    if (n > 0) { n = Math.min(n, TAGES_GRENZE - M.heute); if (n <= 0) return; M.heute += n; }
    M.v = Math.max(0, Math.min(140, M.v + n));
    sichern();
    if (stufe() > vorher) setTimeout(zwinkern, 1200);   // Katzen-Liebesbeweis: langsam blinzeln
  }

  // ---------------------------------------------------------------- Zeichnung
  // Gemalt (Kalle 29.11.2026, Variante A): Verläufe statt Umriss, Streifen,
  // Samtumhang mit Goldsaum, drei echte Posen (steh/sitz/schlaf) in einer
  // Seitenansicht nach rechts. Klassen (mi-tail, mi-leg-*, mi-head, mi-eyes,
  // mi-cape, mi-ohr-v) steuern die Animationen in style.css.
  let _id = 0;
  function catSVG(pose) {
    const u = "m" + (++_id);
    const F = { fellO: "#f7c27e", fellM: "#e89a4c", fellU: "#b8652a", bauch: "#fde9cc", streif: "#a4511d", kontur: "#7a3a12",
      cape1: "#c0392b", cape2: "#5e0f0b", gold: "#f1cf6b", iris1: "#c8f27a", iris2: "#4e9a2a", rim: "#fff3d6" };
    const defs = `<defs>
      <linearGradient id="${u}fell" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${F.fellO}"/><stop offset=".55" stop-color="${F.fellM}"/><stop offset="1" stop-color="${F.fellU}"/></linearGradient>
      <linearGradient id="${u}fellD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${F.fellM}"/><stop offset="1" stop-color="${F.fellU}"/></linearGradient>
      <radialGradient id="${u}kopf" cx=".45" cy=".3" r=".8"><stop offset="0" stop-color="${F.fellO}"/><stop offset=".6" stop-color="${F.fellM}"/><stop offset="1" stop-color="${F.fellU}"/></radialGradient>
      <radialGradient id="${u}bauch" cx=".5" cy=".2" r=".9"><stop offset="0" stop-color="${F.bauch}"/><stop offset="1" stop-color="${F.bauch}" stop-opacity="0"/></radialGradient>
      <radialGradient id="${u}iris" cx=".42" cy=".4" r=".7"><stop offset="0" stop-color="${F.iris1}"/><stop offset=".7" stop-color="${F.iris2}"/><stop offset="1" stop-color="#1d3a10"/></radialGradient>
      <linearGradient id="${u}cape" x1="0" y1="0" x2=".3" y2="1"><stop offset="0" stop-color="${F.cape1}"/><stop offset=".7" stop-color="${F.cape2}"/><stop offset="1" stop-color="${F.cape2}"/></linearGradient>
      <linearGradient id="${u}capeIn" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff7a5c" stop-opacity=".55"/><stop offset=".5" stop-color="#ff7a5c" stop-opacity="0"/></linearGradient>
      <linearGradient id="${u}gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff2b0"/><stop offset=".5" stop-color="${F.gold}"/><stop offset="1" stop-color="#8a5f1c"/></linearGradient>
      <radialGradient id="${u}schatten" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" stop-opacity=".45"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
      <radialGradient id="${u}ohr" cx=".5" cy=".7" r=".7"><stop offset="0" stop-color="#ffb3a6"/><stop offset="1" stop-color="#d9786a"/></radialGradient>
    </defs>`;
    const rimOp = 0.55;
    const streif = (d, w = 3.2, o = .55) => `<path d="${d}" stroke="${F.streif}" stroke-width="${w}" fill="none" stroke-linecap="round" opacity="${o}"/>`;
    const rim = (d, w = 1.6) => `<path d="${d}" stroke="${F.rim}" stroke-width="${w}" fill="none" stroke-linecap="round" opacity="${rimOp}"/>`;
    const kont = `stroke="${F.kontur}" stroke-opacity=".35" stroke-width=".8"`;

    // ---------- Kopf (gemeinsam), Mittelpunkt etwa (158,50) blickt nach rechts
    const auge = (cx, cy, s = 1, zu = false) => zu
      ? `<path d="M${cx - 6 * s},${cy} Q${cx},${cy + 3.4 * s} ${cx + 6 * s},${cy - .6 * s}" stroke="${"#3a1d0a"}" stroke-width="1.5" fill="none" stroke-linecap="round"/>`
      : `<g class="mi-eyes">
        <path d="M${cx - 6.5 * s},${cy + .5 * s} Q${cx - 1 * s},${cy - 5.8 * s} ${cx + 6.2 * s},${cy - 1.2 * s} Q${cx + 1 * s},${cy + 5 * s} ${cx - 6.5 * s},${cy + .5 * s} Z" fill="url(#${u}iris)"/>
        
        <ellipse class="mi-pupille" cx="${cx + .6 * s}" cy="${cy - .3 * s}" rx="${1.1 * s}" ry="${3.6 * s}" fill="#0b0f06"/>
        <ellipse cx="${cx + 2.4 * s}" cy="${cy - 2 * s}" rx="${1.3 * s}" ry="${1 * s}" fill="#fff" opacity=".95"/>
        <circle cx="${cx - 2.4 * s}" cy="${cy + 1.6 * s}" r="${.55 * s}" fill="#fff" opacity=".6"/>
        <path d="M${cx - 7 * s},${cy + .2 * s} Q${cx - 1 * s},${cy - 6.6 * s} ${cx + 6.6 * s},${cy - 1.6 * s}" stroke="#2a1506" stroke-width="${1.3 * s}" fill="none" stroke-linecap="round" opacity="${.8}"/>
      </g>`;
    const kopf = (zu) => `<g class="mi-head">
      <g class="mi-ohr-h"><path d="M140,40 C138,27 141,16 146,9 C153,15 158,24 159,32 Z" fill="url(#${u}fellD)" ${kont}/></g>
      <path d="M136,58 C132,41 143,28 158,28 C171,28 179,36 181,45 C187,48 190,54 188,60 C186,68 177,73 164,73 C149,73 139,68 136,58 Z" fill="url(#${u}kopf)" ${kont}/>
      ${rim("M140,46 C143,35 150,30 158,29.5")}
      <g class="mi-ohr-v"><path d="M161,33 C163,22 167,14 173,8 C177,17 178,28 176,37 Z" fill="url(#${u}fell)" ${kont}/>
        <path d="M164,32 C165,24 168,18 172,13.5 C174.5,20 175,27 174,34 Z" fill="${`url(#${u}ohr)`}"/>
        <path d="M167,27 l-2,-4 M170,26 l0,-5" stroke="${F.bauch}" stroke-width=".7" opacity=".7"/></g>
      <path d="M168,57 C171,51 181,50 187,54 C189,60 186,66 179,68 C172,69 167,64 168,57 Z" fill="${F.bauch}" opacity="${.95}"/>
      ${streif("M146,36 q3,-3 7,-3.5 M147,42 q4,-2.4 8,-2 M150,31 q2,-2 5,-2", 2.2, .45)}
      ${streif("M139,52 q4,1 8,0 M140,58 q4,1.4 8,.6", 2, .4)}
      ${auge(170, 46, 1, zu)}${zu ? "" : `<g class="mi-eyes-closed">${auge(170, 46, 1, true)}</g>`}
      <path d="M186.5,51.5 C188.5,51 190.2,52 189.8,53.6 C189.2,55.2 187.4,55.6 186.2,54.4 C185.4,53.4 185.6,52 186.5,51.5 Z" fill="${"#d97a72"}"/>
      <path d="M187.6,55.4 v1.6 q-1.8,2.4 -5,1.4 M187.6,57 q1,1.6 2.4,1.2" stroke="${"#6b3216"}" stroke-width=".9" fill="none" stroke-linecap="round" opacity=".8"/>
      <g opacity="${.9}" stroke="${"#fffdf5"}" stroke-width=".55" fill="none" stroke-linecap="round">
        <path d="M180,58 q-14,-6 -30,-5"/><path d="M180.5,60 q-14,-1 -29,3"/><path d="M181,62 q-11,3 -22,9"/>
        <path d="M184,58 q10,-5 20,-4"/><path d="M184.5,60 q10,0 19,3"/>
      </g>
      <g class="mi-hut"><path d="M150,27 L161,-2 L171,25 Z" fill="#3a6fd8"/><path d="M152.6,20 L168.6,18.6 M155.4,12.6 L166.2,11.6 M158,5.4 L163.6,4.8" stroke="#ffd84a" stroke-width="2.2"/>
        <path d="M150,27 Q160,30 171,25" stroke="#1c3f8f" stroke-width="1.4" fill="none"/><circle cx="161" cy="-3" r="3.6" fill="#ff6b8a"/><circle cx="160" cy="-4.2" r="1.1" fill="#fff" opacity=".8"/></g>
    </g>`;

    // ---------- Umhang
    const umhang = (d, saum, falten, fibel) => `<g class="mi-cape">
        <path d="${d}" fill="url(#${u}cape)"/>
        <path d="${d}" fill="url(#${u}capeIn)"/>
        ${falten.map((f) => `<path d="${f}" stroke="#2a0402" stroke-width="2.2" fill="none" opacity=".28" stroke-linecap="round"/>`).join("")}
        <path d="${saum}" stroke="url(#${u}gold)" stroke-width="2.4" fill="none" stroke-linecap="round"/>
        <path d="${saum}" stroke="#fff6c8" stroke-width=".7" fill="none" stroke-dasharray="1.2 3.2" opacity=".8"/>
        <circle cx="${fibel[0]}" cy="${fibel[1]}" r="4.4" fill="url(#${u}gold)"/>
        <circle cx="${fibel[0]}" cy="${fibel[1]}" r="2" fill="#8c1d14"/>
        <circle cx="${fibel[0] - .7}" cy="${fibel[1] - .8}" r=".7" fill="#fff" opacity=".8"/>
      </g>`;


    const bein = (cls, d, pfote, dunkel) => `<g class="mi-leg ${cls}"><path d="${d}" fill="url(#${u}${dunkel ? "fellD" : "fell"})" ${kont}/>
      <path d="${pfote}" fill="${F.bauch}" ${kont}/></g>`;

    let innen = "";
    if (pose === "steh") {
      innen = `
      <ellipse cx="100" cy="131" rx="66" ry="6" fill="url(#${u}schatten)"/>
      <g class="mi-tail"><path d="M52,72 C34,70 22,56 24,38 C25,26 32,16 41,15 C47,15 48,20 44,23 C36,28 33,40 36,51 C39,61 47,65 58,66 Z" fill="url(#${u}fellD)" ${kont}/>
        ${streif("M26,48 q5,-3 10,-1 M25,38 q5,-2 10,0.5 M29,28 q5,-1 9,1.5 M36,19 q3,0 6,2.5", 3, .5)}
        ${rim("M27,34 C28,24 34,17 41,16", 1.4)}</g>
      ${bein("mi-leg-b1", "M58,86 C52,100 56,112 60,116 L61,126 L71,126 L70,113 C74,104 75,94 72,86 Z", "M58.5,124 C57,130 72,131 72.5,126 C71,123.5 61,123 58.5,124 Z", 1)}
      ${bein("mi-leg-f1", "M116,90 C114,104 115,116 116,126 L125,126 C125,114 126,103 128,90 Z", "M114.5,124 C113,130 127.5,131 127,126 C125,123.5 117,123 114.5,124 Z", 1)}
      <path d="M44,78 C42,62 60,55 86,56 C108,57 126,54 140,62 C150,69 150,86 142,95 C134,103 120,101 108,99 C94,97 78,100 64,100 C51,100 45,92 44,78 Z" fill="url(#${u}fell)" ${kont}/>
      <path d="M66,99 C80,96 96,95 110,98 C120,100 132,101 140,95 C136,104 122,106 108,104 C94,102 78,104 66,99 Z" fill="url(#${u}bauch)" opacity=".9"/>
      ${streif("M60,60 q3,9 0,18 M70,58 q3,10 0,20 M80,57 q3,10 .5,21 M92,57 q2.6,9 .5,18 M104,57 q2,7 .5,14", 3.4, .45)}
      ${streif("M52,66 q4,7 3,15 M128,62 q4,8 2,16 M136,66 q3,7 1,13", 3, .4)}
      ${rim("M48,70 C52,60 66,56.5 86,56.6 C104,57 120,55 134,59", 1.8)}
      ${bein("mi-leg-b2", "M50,82 C44,98 50,110 54,114 L56,126 L66,126 L65,112 C70,103 72,92 68,82 Z", "M53.5,124 C52,130 67,131 67.5,126 C66,123.5 56,123 53.5,124 Z")}
      ${bein("mi-leg-f2", "M126,90 C124,104 125,116 126,126 L135,126 C135,114 137,103 140,90 Z", "M124.5,124 C123,130 137.5,131 137,126 C135,123.5 127,123 124.5,124 Z")}
      ${streif("M52,96 q5,2 10,.5 M54,104 q5,1.6 10,0 M125,104 q5,1.4 10,0 M125.5,111 q4.6,1.2 9.4,0", 2.6, .45)}
      ${umhang("M140,60 C124,52 104,52 88,56 C76,59 66,64 58,72 C62,79 68,81 73,78 C77,85 85,86 90,81 C96,87 105,86 110,79 C117,81 124,78 128,72 C134,69 140,65 140,60 Z",
        "M58,72 C62,79 68,81 73,78 C77,85 85,86 90,81 C96,87 105,86 110,79 C117,81 124,78 128,72",
        ["M100,55 C94,64 90,72 88,82", "M116,56 C110,64 107,71 107,79", "M84,58 C78,64 72,71 70,77"], [139, 61])}
      ${kopf(false)}`;
    } else if (pose === "sitz") {
      innen = `
      <ellipse cx="110" cy="131" rx="50" ry="6" fill="url(#${u}schatten)"/>
      <g class="mi-tail"><path d="M78,122 C66,124 56,128 58,131 C66,134 112,134 132,130 C138,128.5 138,125 133,124.5 C116,126 96,126 84,122 Z" fill="url(#${u}fellD)" ${kont}/>
        ${streif("M70,125 q1.4,3 0,6 M84,125.5 q1.4,3 0,6 M98,126.5 q1.4,2.6 0,5 M112,126.5 q1.4,2.6 0,5", 3, .5)}
        <path d="M126,125 C132,124.5 137,125.5 136,128.5 C134,130.5 128,130.6 124,130 Z" fill="${F.streif}" opacity="${.55}"/></g>
      <path d="M86,64 C80,72 76,86 74,100 C72,114 78,126 96,127 L132,127 C140,126 142,118 138,110 C134,96 130,82 128,70 C124,60 110,56 100,57 C94,58 89,60 86,64 Z" fill="url(#${u}fell)" ${kont}/>
      <path d="M78,98 C72,110 76,124 92,127 L110,127 C116,120 114,104 104,96 C96,90 84,90 78,98 Z" fill="url(#${u}fellD)" ${kont}/>
      ${streif("M82,100 q6,-2 12,2 M80,108 q6,-1 12,3 M82,116 q5,0 10,3", 3.2, .45)}
      ${rim("M80,100 C84,92 94,90 102,94", 1.6)}
      <path d="M118,70 C128,74 134,90 136,108 C137,116 134,122 128,124 C124,110 120,90 114,76 Z" fill="url(#${u}bauch)" opacity=".9"/>
      ${bein("mi-leg-f1", "M116,94 C115,106 115,116 116,125 L125,125 C125,116 126,104 128,94 Z", "M114.5,123 C113,129 127.5,130 127,125 C125,122.5 117,122 114.5,123 Z", 1)}
      ${bein("mi-leg-f2", "M126,92 C125,104 126,116 127,125 L136,125 C136,116 137,104 138,92 Z", "M125.5,123 C124,129 138.5,130 138,125 C136,122.5 128,122 125.5,123 Z")}
      ${streif("M127,104 q4.6,1.4 9.4,0 M127.5,111 q4.4,1.2 9,0", 2.6, .45)}
      ${rim("M88,64 C94,58 104,56.5 112,58", 1.8)}
      ${umhang("M126,60 C116,54 104,54 94,60 C86,66 81,76 79,90 C84,95 89,94 91,90 C94,96 100,96 102,90 C106,90 110,84 112,76 C116,70 124,66 126,60 Z",
        "M79,90 C84,95 89,94 91,90 C94,96 100,96 102,90 C106,90 110,84 112,76",
        ["M106,58 C98,68 92,80 90,96", "M118,60 C112,68 106,78 100,90"], [125, 62])}
      <g transform="translate(-38,4)">${kopf(false)}</g>`;
    } else {
      // eingerollt schlafend
      innen = `
      <ellipse cx="104" cy="131" rx="64" ry="6" fill="url(#${u}schatten)"/>
      <path d="M44,118 C40,100 52,82 76,77 C100,72 130,74 148,86 C162,96 164,114 152,124 C142,130 120,130 100,130 C76,130 50,130 44,118 Z" fill="url(#${u}fell)" ${kont}/>
      ${streif("M60,86 q4,8 2,16 M72,80 q4,9 2,18 M86,77 q4,9 2,19 M100,76 q3,9 1.6,18 M114,77 q3,8 1,16 M128,80 q2,7 .5,13", 3.4, .45)}
      ${rim("M50,100 C56,86 72,78.4 96,76 C116,74 134,78 146,86", 1.8)}
      ${umhang("M140,84 C124,74 100,72 82,76 C64,80 52,90 47,104 C58,112 74,114 88,112 C104,110 118,102 128,94 C134,90 140,88 140,84 Z",
        "M47.4,104 C58,111.6 74,113.6 88,111.6 C104,109.6 118,101.6 128,93.6",
        ["M98,74 C92,86 86,98 82,111", "M114,76 C108,86 102,96 98,106", "M80,78 C74,88 66,98 62,108"], [139, 86])}
      <g transform="translate(-36,52) rotate(8 158 50)">${kopf(true)}</g>
      <g class="mi-tail"><path d="M152,122 C162,118 168,110 164,104 C161,101 157,103 158,107 C159,112 150,118 136,124 C120,129 84,131 66,128 C60,127 58,130 62,131.5 C80,135 124,133 152,122 Z" fill="url(#${u}fellD)" ${kont}/>
        ${streif("M156,114 q3,2 4,5 M146,121 q2,2.4 2,5.4 M132,126 q1.6,2.4 1,5 M116,128.5 q1.4,2 .6,4.4 M100,129.4 q1,2 .6,4", 3, .5)}</g>
      ${bein("", "M120,118 C124,124 136,126 146,124 C150,123 150,129 145,130 C134,131.5 122,130 116,127 Z", "M141,124 C150,122.5 152,129 146,130.5 C142,131 139,128 141,124 Z")}
      <g class="mi-zzz" fill="${"#7a5a3a"}" font-family="Georgia,serif" font-style="italic" font-weight="700" opacity=".7"><text x="150" y="72" font-size="11">z</text><text x="160" y="60" font-size="14">z</text><text x="172" y="44" font-size="18">Z</text></g>`;
    }
    return `<svg class="mi-p-${pose}" viewBox="0 0 210 140" xmlns="http://www.w3.org/2000/svg">${defs}${innen}</svg>`;
  }

  window.mimiBild = (pose) => catSVG(pose || "steh");    // Musterseite

  // ---------------------------------------------------------------- Zustand
  let cat = null;
  let kitz = null;              // Kätzchen (nach vielen Abenden auf Stufe 4)
  let timer = null;
  let need = null, needSeit = 0, gefordert = false;   // Wunsch: "futter" | "trinken" | "spielen"
  let busy = false;
  let menue = null;
  let erwischt = false, bleibtBis = 0, wegTimer = null;
  let ruhigBis = 0, letzterStreich = 0;
  let launischBis = 0, stoerer = 0;    // schlechte Laune: in Ruhe lassen lohnt sich
  let streichler = [];
  let rufBereit = 0;
  const STREICH_ABSTAND = 50000;
  const pos = { x: 0, y: 0 };
  const zurueck = new Set();   // Rücksetzer für laufenden Schabernack
  function spaeterZurueck(fn, ms) {
    const einmal = () => { if (zurueck.delete(einmal)) fn(); };
    zurueck.add(einmal);
    setTimeout(einmal, ms);
  }
  const W = () => window.innerWidth;
  const H = () => window.innerHeight;
  const BREIT = 132, HOCH = 88;
  // 2D wie ein Jump'n'Run (Stefan): eine Bodenlinie am unteren Rand.
  // Steht unten eine feste Leiste (Handy: „Karte aufdecken"), ist deren
  // Oberkante der Boden - sonst stand Mimi halb hinter dem Knopf.
  const BODEN = () => {
    const l = document.querySelector(".aktionsleiste");
    const r = l && l.getBoundingClientRect();
    const unten = r && r.height && r.top > H() * 0.6 ? r.top : H();
    return unten - HOCH + 4;
  };
  const rnd = (a, b) => a + Math.random() * (b - a);
  const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
  const handy = () => { try { return window.matchMedia("(pointer: coarse)").matches || W() < 700; } catch { return W() < 700; } };
  const istSL = () => typeof App !== "undefined" && App.role === "gm";

  function setzen(x, y, ms, kurve) {
    if (!cat) return;
    pos.x = x; pos.y = y;
    cat.style.transition = ms ? `transform ${ms}ms ${kurve || "linear"}` : "none";
    cat.style.transform = `translate3d(${Math.round(x)}px, ${Math.round(y)}px, 0)`;
    if (kitz) {
      // Tapst hinterher: am Boden, ein Stück hinter Mimi, etwas verzögert.
      // Am Rand nicht aus dem Bild: dann auf der anderen Seite.
      const hinter = (cat.classList.contains("mi-flip-x") || x < 90) && x < W() - BREIT - 90 ? BREIT + 6 : -78;
      kitz.style.transition = ms ? `transform ${ms + 250}ms ${kurve || "linear"} 120ms` : "none";
      kitz.style.transform = `translate3d(${Math.round(x + hinter)}px, ${Math.round(BODEN() + HOCH - 50)}px, 0)`;
    }
  }

  // ---------------------------------------------------------------- Auftauchen
  function erschaffen(x) {
    if (cat) return;
    cat = document.createElement("div");
    cat.className = "mimi mi-sit";
    cat.innerHTML = `<div class="mi-k">${catSVG("steh")}${catSVG("sitz")}${catSVG("schlaf")}</div>`;
    // Jahrestag des ersten Erwischens: Hütchen.
    const heute = new Date(), tagMonat = heute.toISOString().slice(5, 10);
    if (M.erst && M.erst.slice(5) === tagMonat && M.erst.slice(0, 4) !== String(heute.getFullYear())) cat.classList.add("mi-hut");
    document.body.appendChild(cat);
    setzen(x, BODEN(), 0);
    let halten = null, gehalten = false;
    cat.addEventListener("pointerdown", () => {
      gehalten = false;
      clearTimeout(halten);
      halten = setTimeout(() => { gehalten = true; wegschicken(); }, 650);
    });
    ["pointerup", "pointerleave", "pointercancel"].forEach((t) => cat.addEventListener(t, () => clearTimeout(halten)));
    cat.addEventListener("contextmenu", (e) => e.preventDefault());
    cat.addEventListener("click", (e) => {
      e.stopPropagation();
      if (gehalten) return;
      if (!erwischt) fangen(); else menueUmschalten();
    });
  }
  function verschwinden() {
    clearTimeout(timer); clearTimeout(wegTimer);
    [...zurueck].forEach((fn) => fn());
    menueZu();
    if (cat) { cat.remove(); cat = null; }
    if (kitz) { kitz.remove(); kitz = null; }
    need = null; busy = false; erwischt = false; gefordert = false; streichler = []; launischBis = 0;
  }

  // Ein Besuch: lugt vom Rand herein. Scheu (Stufe 0–1) nur halb, sonst
  // kommt sie ein Stück herein. Wer nicht tippt, verpasst sie.
  function besuch(gerufen) {
    if (cat || TV) return;
    const st = stufe();
    const links = Math.random() < 0.5;
    const spur = !gerufen && st <= 2 && Math.random() < 0.45;
    const los = () => {
      erschaffen(links ? -BREIT : W());
      cat.classList.toggle("mi-flip-x", !links);
      const halb = st <= 1 ? BREIT * 0.5 : BREIT * 0.95;
      const ziel = links ? -BREIT + halb : W() - halb;
      setState("walk");
      const ms = st <= 1 ? 700 : 1100;
      setzen(ziel, BODEN(), ms, "cubic-bezier(.2,.7,.3,1)");
      setTimeout(() => { if (cat && !erwischt) setState("sit"); }, ms);
      if (st >= 2 && Math.random() < 0.5) setTimeout(() => say("miau?", 1400), 900);
      wegTimer = setTimeout(() => { if (cat && !erwischt) huschen(links); }, LUGT_MS[st] * (gerufen ? 1.6 : 1));
    };
    if (spur) { pfotenSpurZumRand(links); setTimeout(los, 1400); } else los();
  }
  function huschen(links) {
    if (!cat) return;
    setzen(links ? -BREIT - 20 : W() + 20, BODEN(), 380, "ease-in");
    setTimeout(verschwinden, 420);
  }
  function fangen() {
    if (!cat || erwischt) return;
    clearTimeout(wegTimer);
    erwischt = true;
    bleibtBis = Date.now() + BLEIBT_MS[stufe()];
    vertrauen(2);
    streichler = [];
    M.kontakt = Date.now();
    if (!M.erst) M.erst = new Date().toISOString().slice(0, 10);
    // Manchmal ist sie pissig: will nichts, faucht. Wer sie in Ruhe lässt,
    // bekommt danach Vertrauen; wer weiter nervt, verliert sie.
    if (stufe() >= 1 && Math.random() < 0.15) { launischBis = Date.now() + rnd(180000, 360000); stoerer = 0; }
    if (stufe() >= 4 && M.tag4 !== heuteStr()) { M.tage4 = (M.tage4 || 0) + 1; M.tag4 = heuteStr(); }
    sichern();
    // Nach vielen Abenden als „deine Katze" bringt sie einmal ihr Junges mit,
    // danach ab und zu.
    if (stufe() >= 4 && ((M.tage4 >= 8 && !M.kitz) || (M.kitz && Math.random() < 0.15))) {
      M.kitz = true; sichern();
      setTimeout(kaetzchen, 1500);
    }
    const ziel = Math.max(10, Math.min(W() - BREIT - 10, pos.x < W() / 2 ? rnd(30, W() * 0.35) : rnd(W() * 0.5, W() - BREIT - 20)));
    laufen(ziel, () => {
      busy = false;
      if (launischBis) { setState("sit"); cat.classList.add("mi-pissig"); say("Fttt!", 1200); schedule(); return; }
      froh("♥");
      if (fehltAmMeisten()) setTimeout(() => { if (cat && !busy && !need) want(); }, 1800);
      schedule(5000);
    });
  }
  function weggehen() {
    if (!cat) return;
    menueZu();
    erwischt = false;
    const links = pos.x < W() / 2;
    laufen(links ? -BREIT - 30 : W() + 30, verschwinden);
  }
  function wegschicken() {
    if (!cat) return;
    M.weg = heuteStr(); sichern();
    clearTimeout(timer);
    say("…", 900);
    setTimeout(weggehen, 500);
  }

  // Wache: zufällige Besuche, nur wenn jemand hinschaut.
  let zuletztAktiv = Date.now();
  ["pointerdown", "keydown", "scroll", "touchstart"].forEach((t) =>
    window.addEventListener(t, () => { zuletztAktiv = Date.now(); }, { passive: true, capture: true }));
  const schautHin = () => document.visibilityState === "visible" && Date.now() - zuletztAktiv < 90000;
  setInterval(() => {
    if (!TV && schautHin()) beduerfnisseSinken(0.25);
    if (TV || cat || M.weg === heuteStr() || !schautHin() || beschaeftigt()) return;
    if (Math.random() < BESUCH_PRO_MIN[stufe()] / 4) besuch(false);
  }, 15000);

  // Geheimtipp: fünfmal schnell auf Name/freie Kopfleiste (Handy) / das Logo (SL).
  let tipps = [];
  document.addEventListener("click", (e) => {
    // Handy: Name ODER freie Fläche der Kopfleiste. Nur der Name war zu knapp -
    // daneben liegt das Bild, und ein Fehltipp öffnete die Fotomediathek
    // (Kalle 05.12.). Bild, Münzen, Runde und Knöpfe bleiben ausgenommen.
    if (!e.target.closest) return;
    const ziel = e.target.closest(".kopf-marke") || (e.target.closest(".handy-kopf") &&
      !e.target.closest(".hk-bild, .muenzen, .hk-rechts, label, button, a, input, [data-act]"));
    if (!ziel) return;
    const jetzt = Date.now();
    tipps = tipps.filter((t) => jetzt - t < 2500).concat(jetzt);
    if (tipps.length < 5) return;
    tipps = [];
    pfoteBei(e.clientX, e.clientY);
    if (cat) { if (erwischt) froh("♥"); else fangen(); return; }
    if (jetzt < rufBereit || M.weg === heuteStr()) return;
    rufBereit = jetzt + 10 * 60000;            // Katzen kommen nicht auf Befehl
    if (Math.random() < RUF_CHANCE[stufe()]) setTimeout(() => besuch(true), rnd(1200, 4000));
  });

  // Finger jagen: Tipp auf leere Fläche - manchmal rennt sie hin und schnappt.
  document.addEventListener("pointerdown", (e) => {
    if (!cat || !erwischt || busy || menue || Math.random() > 0.35) return;
    if (e.target.closest && e.target.closest("button, a, input, textarea, select, label, summary, [data-act], .mimi, .mimi-menue, .card-holder")) return;
    clearTimeout(timer);
    laufen(Math.max(0, Math.min(W() - BREIT, e.clientX - BREIT / 2)), () => {
      cat.classList.add("mi-paw"); sprung();
      fertig();
    }, true);
  }, { passive: true });

  // ---------------------------------------------------------------- Grundlagen
  function setState(s) {
    if (!cat) return;
    cat.classList.remove("mi-sit", "mi-walk", "mi-sleep", "mi-happy", "mi-paw", "mi-eat", "mi-renn");
    cat.classList.add("mi-" + s);
    if (kitz) { kitz.className = "mimi mi-kitz mi-" + (s === "sleep" ? "sleep" : s === "walk" ? "walk" : "sit") + (cat.classList.contains("mi-flip-x") ? " mi-flip-x" : ""); }
  }
  function faceTowards(x) {
    if (cat) cat.classList.toggle("mi-flip-x", x < pos.x);
    if (kitz) kitz.classList.toggle("mi-flip-x", x < pos.x);
  }
  function schedule(ms) {
    clearTimeout(timer);
    const nacht = (() => { const h = new Date().getHours(); return h >= 23 || h < 5; })();
    if (cat) cat.classList.toggle("mi-nacht", nacht);           // Nachtkatze: große Pupillen, aktiver
    timer = setTimeout(nextAntic, ms != null ? ms : nacht ? rnd(3000, 8000) : rnd(5000, 12000));
  }
  function sprung() {
    const k = cat && cat.querySelector(".mi-k");
    if (!k) return;
    k.classList.remove("mi-jump"); void k.offsetWidth; k.classList.add("mi-jump");
    setTimeout(() => k.classList.remove("mi-jump"), 600);
  }
  function leapTo(x, y, then) {
    if (!cat) return;
    busy = true;
    faceTowards(x);
    setState("sit");
    // Anlauf: kurz ducken, dann springen (Katzen zielen erst).
    const k = cat.querySelector(".mi-k");
    k.classList.add("mi-duck");
    setTimeout(() => {
      if (!cat) return;
      k.classList.remove("mi-duck");
      setState("walk");
      sprung();
      const zielY = Math.max(-30, Math.min(BODEN(), y));
      setzen(Math.max(2, Math.min(W() - BREIT, x)), zielY, 520, "cubic-bezier(.3,.1,.3,1)");
      setTimeout(() => {
        if (!cat) return;
        setState("sit");
        if (Math.abs(zielY - BODEN()) < 4) staub();
        then();
      }, 560);
    }, 160);
  }
  function staub() {
    const d = document.createElement("div");
    d.className = "mimi-staub";
    d.style.transform = `translate3d(${pos.x + BREIT / 2 - 40}px, ${pos.y + HOCH - 14}px, 0)`;
    d.innerHTML = `<i></i><i></i>`;
    document.body.appendChild(d);
    setTimeout(() => d.remove(), 700);
  }
  const amBoden = () => cat && Math.abs(pos.y - BODEN()) < 4;
  const fertig = () => {
    if (cat && !amBoden()) { leapTo(pos.x, BODEN(), fertig); return; }
    busy = false; if (cat) setState("sit"); schedule();
  };
  function laufen(x, then, schnell) {
    if (!cat) return;
    busy = true;
    faceTowards(x);
    setState("walk");
    if (schnell) cat.classList.add("mi-renn");
    const ms = Math.max(300, Math.abs(x - pos.x) / (schnell ? 0.55 : 0.16));
    setzen(x, BODEN(), ms);
    setTimeout(() => { if (!cat) return; setState("sit"); then(); }, ms + 30);
  }

  // ---------------------------------------------------------------- Laune
  function nextAntic() {
    if (!cat || busy || menue) { schedule(); return; }
    menueZu();
    if (!erwischt) return;
    const jetzt = Date.now();
    if (launischBis) {
      if (jetzt < launischBis) { pick([sit, sit, sleep, walk])(); return; }
      launischBis = 0; cat.classList.remove("mi-pissig");
      if (!stoerer) { vertrauen(2); zwinkern(); }      // danke fürs In-Ruhe-Lassen
      bleibtBis = Math.max(bleibtBis, jetzt + 120000);
      schedule(3000); return;
    }
    if (beschaeftigt() && !amBoden()) { fertig(); return; }
    // Unerfüllter Wunsch: erst leise, dann fordernd, dann beleidigt.
    if (need && jetzt - needSeit > 120000) { need = null; say("Fttt!", 1200); vertrauen(-1); setTimeout(weggehen, 900); return; }
    if (need && !gefordert && jetzt - needSeit > 45000) { fordern(); return; }
    if (jetzt > bleibtBis && !need) { weggehen(); return; }
    const st = stufe();
    if (cat.classList.contains("mi-sleep") && Math.random() < 0.6) { strecken(); return; }
    const streichErlaubt = st >= 3 && jetzt > ruhigBis && jetzt - letzterStreich > STREICH_ABSTAND && !beschaeftigt() && Math.random() < 0.4;
    if (streichErlaubt) {
      letzterStreich = jetzt;
      const s = [knock, knopf, zeilenTausch, pfotenSpur, liegen, zoomies, geschenk, lichtAus,
        tatze, kopfleiste, kratzen, schubsen, funken, muenzeKlauen];
      if (st >= 4) s.push(knock, lichtAus, ...(handy() ? [] : [skinWechsel]), ...(istSL() ? [wandern, wandern] : []));
      pick(s)();
      return;
    }
    const bag = [
      "walk", "walk", "sit", "sit", "sit",
      ...(st >= 1 ? ["paw", "sleep"] : []),
      ...(st >= 2 ? ["wolle", "putzen"] : []),
      ...(st >= 3 && jetzt > ruhigBis ? ["knock"] : []),
      ...(Math.random() < 0.12 ? ["miau"] : []),
      ...(Math.random() < 0.06 ? ["niesen"] : []),
      "schauen", "blick",
      ...(st >= 2 && Math.random() < 0.05 ? ["hase"] : []),
      ...(!need && fehltAmMeisten() ? ["want", "want"] : []),
    ];
    ({ sleep, sit, walk, paw, knock, want, miau, wolle, putzen, niesen, schauen, blick, hase }[pick(bag)] || sit)();
  }

  function sit() { setState("sit"); schedule(); }
  function sleep() { setState("sleep"); say("Zzz", 4500, true); schedule(rnd(9000, 16000)); }
  function putzen() {
    setState("sit"); cat.classList.add("mi-paw");
    setTimeout(() => cat && cat.classList.remove("mi-paw"), 600);
    setTimeout(() => cat && cat.classList.add("mi-paw"), 900);
    schedule(rnd(4000, 8000));
  }
  function walk() {
    laufen(Math.random() < 0.5 ? rnd(10, W() * 0.4) : rnd(W() * 0.55, W() - BREIT - 10), fertig);
  }
  function want() {
    need = fehltAmMeisten();
    if (!need) { sit(); return; }
    needSeit = Date.now(); gefordert = false;
    setState("sit");
    say("miau?", 1600);
    schedule(rnd(6000, 12000));
  }
  // Fordernd: läuft zur Mitte, setzt sich vor dich, MIAU.
  function fordern() {
    gefordert = true;
    laufen(W() / 2 - BREIT / 2, () => {
      busy = false;
      setState("sit");
      say("MIAU!", 2200, false, true);
      if (window.mimiSend && istSL()) window.mimiSend("MIAU!");
      schedule(rnd(8000, 14000));
    });
  }
  function miau() {
    say("Miau!", 1400);
    if (window.mimiSend && istSL()) window.mimiSend(pick(["Miau!", "Miauuu~", "Schnurr…", "*maunzt*", "Miau? 🐾", "*gähnt* … miau"]));
    schedule();
  }
  function zwinkern() {
    if (!cat) return;
    let n = 0;
    const iv = setInterval(() => {
      if (!cat) { clearInterval(iv); return; }
      cat.classList.toggle("mi-augen-zu");
      if (++n >= 4) { clearInterval(iv); cat.classList.remove("mi-augen-zu"); say("♥", 1400); }
    }, 650);
  }

  // ---------------------------------------------------------------- Karten
  function nearestCard() {
    const cards = [...document.querySelectorAll(".card-svg")].filter((c) => sichtbar(c));
    if (!cards.length) return null;
    return pick(cards).closest(".card-holder") || cards[0];
  }
  function goToCard(holder, then) {
    const r = holder.getBoundingClientRect();
    leapTo(r.left - BREIT * 0.6, r.top + r.height * 0.35 - HOCH * 0.5, () => {
      if (!cat) return;
      cat.classList.remove("mi-flip-x");
      then(r, holder);
    });
  }
  function paw() {
    const holder = nearestCard();
    if (!holder) { walk(); return; }
    goToCard(holder, () => {
      cat.classList.add("mi-paw");
      holder.classList.add("mi-wiggle");
      setTimeout(() => holder.classList.remove("mi-wiggle"), 700);
      setTimeout(fertig, 800);
    });
  }
  // Wirft die Karte runter – sie kommt von selbst zurück.
  function knock() {
    const holder = nearestCard();
    if (!holder) { walk(); return; }
    goToCard(holder, () => {
      cat.classList.add("mi-paw");
      say("😼", 1400);
      holder.classList.add("mi-knockoff");
      spaeterZurueck(() => holder.classList.remove("mi-knockoff"), 1400);
      setTimeout(fertig, 1500);
    });
  }

  // ---------------------------------------------------------------- Schabernack
  function beschaeftigt() {
    const a = document.activeElement;
    if (a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return true;
    return !!document.querySelector(".app-dialog-hg, .bogen-ansicht-hg, .angriff-popup, .kontext-menue, .msg-overlay, .dl-blatt, .dran-leiste.ich, .kampf-bau");
  }
  function sichtbar(el) {
    const r = el.getBoundingClientRect();
    return r.width > 20 && r.height > 12 && r.top > 60 && r.bottom < H() - 20 && r.left > 0 && r.right < W();
  }
  // Pfote auf einen Knopf – nur angewackelt, NIE ein echter Klick.
  function knopf() {
    const kandidaten = [...document.querySelectorAll("#app button, #skin-gear")]
      .filter((b) => sichtbar(b) && !b.disabled && !b.closest(".aktionsleiste, .kopf-menue-inhalt"));
    if (!kandidaten.length) { walk(); return; }
    const b = pick(kandidaten);
    const r = b.getBoundingClientRect();
    leapTo(r.left - BREIT * 0.7, r.top + r.height / 2 - HOCH * 0.8, () => {
      if (!cat) return;
      cat.classList.remove("mi-flip-x");
      cat.classList.add("mi-paw");
      b.classList.add("mi-gedrueckt");
      say(pick(["*stups*", "😼", "hihi"]), 1100);
      spaeterZurueck(() => b.classList.remove("mi-gedrueckt"), 700);
      setTimeout(fertig, 900);
    });
  }
  const SKINS = ["sand", "skies", "blood", "dark", "glutstein", "nebelmeer", "pergament"];
  function skinWechsel() {
    const jetzt = SKINS.find((s) => document.body.classList.contains("theme-" + s));
    if (!jetzt) { knopf(); return; }
    const anders = pick(SKINS.filter((s) => s !== jetzt));
    document.body.classList.remove(...SKINS.map((s) => "theme-" + s));
    document.body.classList.add("theme-" + anders);
    say("😼 hihi", 1500);
    spaeterZurueck(() => {
      let eigen = null;
      try { eigen = localStorage.getItem("skin"); } catch { /* egal */ }
      const ziel = SKINS.includes(eigen) ? eigen : jetzt;
      document.body.classList.remove(...SKINS.map((s) => "theme-" + s));
      document.body.classList.add("theme-" + ziel);
    }, rnd(2500, 4000));
    schedule();
  }
  // Licht aus: alles dunkel, nur Mimis Augen leuchten.
  function lichtAus() {
    if (!cat) return;
    busy = true;
    setState("sit");
    const nacht = document.createElement("div");
    nacht.className = "mimi-nacht";
    const r = cat.getBoundingClientRect();
    const links = cat.classList.contains("mi-flip-x");
    const ax = r.left + (links ? 0.37 : 0.63) * r.width, ay = r.top + 0.33 * r.height;
    nacht.innerHTML = `<span class="mimi-auge" style="left:${ax - 6}px;top:${ay}px"></span>`;
    document.body.appendChild(nacht);
    say("👀", 1800);
    spaeterZurueck(() => nacht.remove(), 2600);
    setTimeout(fertig, 2700);
  }
  function zeilenTausch() {
    const zeilen = [...document.querySelectorAll(".combatant")].filter(sichtbar);
    if (zeilen.length < 2) { paw(); return; }
    const i = Math.floor(rnd(0, zeilen.length - 1));
    const a = zeilen[i], b = zeilen[i + 1];
    const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    leapTo(ra.left - BREIT * 0.8, ra.top - HOCH * 0.4, () => {
      if (!cat) return;
      cat.classList.remove("mi-flip-x");
      cat.classList.add("mi-paw");
      [a, b].forEach((z) => z.classList.add("mi-tausch"));
      a.style.transform = `translate(${rb.left - ra.left}px, ${rb.top - ra.top}px)`;
      b.style.transform = `translate(${ra.left - rb.left}px, ${ra.top - rb.top}px)`;
      say("🙀", 1400);
      spaeterZurueck(() => {
        a.style.transform = ""; b.style.transform = "";
        setTimeout(() => [a, b].forEach((z) => z.classList.remove("mi-tausch")), 400);
      }, 2200);
      setTimeout(fertig, 900);
    });
  }
  // Legt sich auf eine Zeile der Reihenfolge und schläft. Antippen = Menü.
  function liegen() {
    const zeilen = [...document.querySelectorAll(".combatant")].filter(sichtbar);
    if (!zeilen.length) { sleep(); return; }
    const z = pick(zeilen).getBoundingClientRect();
    leapTo(z.left + rnd(0, Math.max(0, z.width - BREIT)), z.top + z.height * 0.5 - HOCH * 0.85, () => {
      if (!cat) return;
      busy = false;
      setState("sleep");
      say("Zzz", 4000, true);
      timer = setTimeout(fertig, rnd(12000, 25000));
    });
  }
  // Zoomies: grundlos quer übers Gerät, hin und zurück.
  function zoomies() {
    const links = pos.x < W() / 2;
    laufen(links ? W() + 20 : -BREIT - 20, () => {
      cat.classList.add("mi-renn");
      setTimeout(() => laufen(links ? -BREIT - 20 : W() + 20, () => {
        setTimeout(() => laufen(rnd(30, W() - BREIT - 30), fertig, true), 300);
      }, true), 250);
    }, true);
  }
  // Bringt ein Geschenk.
  function geschenk() {
    const rechts = !cat.classList.contains("mi-flip-x");
    const g = document.createElement("div");
    // Stufe 4, selten: ein Fater - rauchend, glühend … und sie nimmt ihn wieder mit.
    const fater = stufe() >= 4 && Math.random() < 0.15;
    g.className = "mimi-geschenk" + (fater ? " mimi-fater" : "");
    g.innerHTML = fater ? FATER : MAUS;
    g.style.transform = `translate3d(${pos.x + (rechts ? BREIT - 18 : -30)}px, ${pos.y + HOCH - 30}px, 0)`;
    document.body.appendChild(g);
    setState("sit");
    say("♥", 1600);
    spaeterZurueck(() => g.remove(), fater ? 5000 : 6000);
    if (fater) setTimeout(() => { g.classList.add("weg"); if (cat) laufen(pos.x + (rechts ? -60 : 60), fertig); }, 4200);
    else schedule(rnd(6000, 9000));
  }
  const FATER = `<svg viewBox="0 0 40 46" width="50"><defs><radialGradient id="mi-fg" cx=".5" cy=".55" r=".5"><stop offset="0" stop-color="#ff9a3c" stop-opacity=".9"/><stop offset="1" stop-color="#ff5a1c" stop-opacity="0"/></radialGradient>
    <linearGradient id="mi-fs" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a3340"/><stop offset=".6" stop-color="#121016"/><stop offset="1" stop-color="#050406"/></linearGradient></defs>
    <ellipse cx="20" cy="43" rx="13" ry="2.4" fill="#000" opacity=".35"/><circle class="mi-glut" cx="20" cy="32" r="16" fill="url(#mi-fg)"/>
    <path d="M12,40 L8,30 L13,21 L22,19 L30,24 L32,34 L26,41 Z" fill="url(#mi-fs)"/><path d="M13,21 L22,19 L20,28 L8,30 Z" fill="#4a4252" opacity=".7"/>
    <path d="M20,28 L26,41 M20,28 L30,24" stroke="#ff7a2a" stroke-width=".9" opacity=".8"/>
    <g class="mi-rauch" fill="#6d6672"><circle cx="18" cy="14" r="3"/><circle cx="23" cy="8" r="2.4"/><circle cx="19" cy="3" r="1.8"/></g></svg>`;
  const MAUS = `<svg viewBox="0 0 54 26" width="46"><ellipse cx="26" cy="23" rx="22" ry="3" fill="#000" opacity=".3"/>
    <path d="M8,20 C8,10 18,5 28,6 C36,7 42,12 44,18 C45,21 42,22 38,22 L12,22 C9,22 8,21 8,20 Z" fill="#8d8a92"/><path d="M8,20 C4,20 -2,16 2,12" stroke="#c9a1a1" stroke-width="1.6" fill="none"/>
    <circle cx="36" cy="8" r="4.4" fill="#b7a3a8"/><circle cx="36" cy="8" r="2.4" fill="#e8b7b7"/><circle cx="41" cy="14" r="1.3" fill="#111"/><circle cx="45" cy="18" r="1.4" fill="#e58f9a"/>
    <path d="M20,9 q6,-2 12,0" stroke="#fff" stroke-opacity=".3" stroke-width="1.6" fill="none"/></svg>`;
  // Wandert vom SL-Laptop zu einem Spieler (nur SL verschickt, siehe ereignisse.js).
  function wandern() {
    if (!window.mimiSend) { walk(); return; }
    laufen(W() + 30, () => {
      window.mimiSend("~wandert~");
      verschwinden();
    });
  }
  // Kopf schief legen - neugierig.
  function schauen() {
    setState("sit"); cat.classList.add("mi-neugier");
    setTimeout(() => cat && cat.classList.remove("mi-neugier"), rnd(1200, 2200));
    schedule(rnd(4000, 8000));
  }
  // Schaut dich an, manchmal mit langsamem Blinzeln (Katzen-„ich mag dich").
  function blick() {
    setState("sit"); cat.classList.add("mi-blick");
    if (Math.random() < 0.4) setTimeout(() => { if (!cat) return; cat.classList.add("mi-augen-zu"); setTimeout(() => cat && cat.classList.remove("mi-augen-zu"), 900); }, 900);
    setTimeout(() => cat && cat.classList.remove("mi-blick"), rnd(2500, 4000));
    schedule(rnd(5000, 9000));
  }
  // Nach dem Schlafen: ausgiebig strecken.
  function strecken() {
    setState("walk"); cat.classList.remove("mi-walk"); cat.classList.add("mi-strecken");
    setTimeout(() => { if (cat) { cat.classList.remove("mi-strecken"); setState("sit"); } }, 2300);
    schedule(rnd(4500, 7000));
  }
  // Mimi weiß, wie der Hase läuft (Kalle: Mimi aus der alten Runde - cool,
  // Köpfchen, „weiß immer, wie der Hase läuft"). Ein Hase hoppelt vorbei; Mimi
  // jagt ihn NICHT, sie schaut ihm nach und blinzelt wissend.
  function hase() {
    const vonLinks = Math.random() < 0.5;
    const h = document.createElement("div");
    h.className = "mimi-hase" + (vonLinks ? "" : " links");
    h.innerHTML = `<div class="mi-hopp">${HASE}</div>`;
    const y = BODEN() + HOCH - 40;
    h.style.transform = `translate3d(${vonLinks ? -60 : W() + 10}px, ${y}px, 0)`;
    document.body.appendChild(h);
    void h.offsetWidth;
    h.style.transform = `translate3d(${vonLinks ? W() + 20 : -70}px, ${y}px, 0)`;
    spaeterZurueck(() => h.remove(), 4300);
    setState("sit");
    faceTowards(vonLinks ? pos.x + 100 : pos.x - 100);
    cat.classList.add("mi-neugier");
    setTimeout(() => {
      if (!cat) return;
      cat.classList.remove("mi-neugier");
      cat.classList.add("mi-blick", "mi-augen-zu");
      setTimeout(() => cat && cat.classList.remove("mi-augen-zu"), 900);
      setTimeout(() => cat && cat.classList.remove("mi-blick"), 2500);
    }, 3200);
    schedule(rnd(7000, 10000));
  }
  const HASE = `<svg viewBox="0 0 60 42" width="54"><defs><linearGradient id="mi-hs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9b49a"/><stop offset="1" stop-color="#8a7258"/></linearGradient></defs>
    <ellipse cx="28" cy="40" rx="20" ry="2.4" fill="#000" opacity=".25"/>
    <path d="M10,30 C8,20 16,13 28,14 C38,15 44,20 44,27 C44,34 38,38 28,38 C18,38 11,36 10,30 Z" fill="url(#mi-hs)"/>
    <circle cx="9" cy="27" r="4.4" fill="#f3ece2"/>
    <path d="M40,22 C40,15 44,11 49,11 C54,11 57,15 57,19 C57,24 53,27 48,27 C44,27 40,26 40,22 Z" fill="url(#mi-hs)"/>
    <path d="M44,13 C41,4 41,-2 44,-3 C47,-2 48,5 47,12 Z" fill="#b39d82"/><path d="M48,12 C48,3 50,-2 53,-2 C55,0 54,7 51,13 Z" fill="#c9b49a"/>
    <path d="M49,11 C49,5 50.6,1.6 52.4,.8" stroke="#e9b8b0" stroke-width="1.4" fill="none"/>
    <circle cx="52" cy="17" r="1.5" fill="#1a120a"/><circle cx="52.5" cy="16.5" r=".45" fill="#fff"/><circle cx="57" cy="20" r="1" fill="#d98579"/>
    <path d="M30,36 C34,38 40,38 42,36" stroke="#6f5a44" stroke-width="2" fill="none" stroke-linecap="round"/></svg>`;

  // Niesen - einfach so.
  function niesen() { setState("sit"); froh(); say(pick(["hatschi!", "pff!"]), 1100); schedule(); }
  // Kätzchen: tapst Mimi hinterher, solange sie da ist.
  function kaetzchen() {
    if (!cat || kitz) return;
    kitz = document.createElement("div");
    kitz.className = "mimi mi-kitz mi-walk";
    kitz.innerHTML = `<div class="mi-k">${catSVG("steh")}${catSVG("sitz")}${catSVG("schlaf")}</div>`;
    const links = pos.x < W() / 2;
    kitz.style.transform = `translate3d(${links ? -90 : W() + 10}px, ${BODEN() + HOCH - 50}px, 0)`;
    document.body.appendChild(kitz);
    void kitz.offsetWidth;
    setzen(pos.x, pos.y, 1400, "ease-out");
    setTimeout(() => { if (kitz) { kitz.classList.remove("mi-walk"); kitz.classList.add("mi-sit"); } }, 1700);
    say("♥", 1400);
  }
  // Tatze von außen: Mimi verschwindet am Rand, eine große Pfote wischt herein.
  function tatze() {
    const links = pos.x < W() / 2;
    laufen(links ? -BREIT - 20 : W() + 20, () => {
      const t = document.createElement("div");
      t.className = "mimi-tatze" + (links ? "" : " rechts");
      t.innerHTML = TATZE;
      t.style.top = rnd(H() * 0.25, H() * 0.6) + "px";
      document.body.appendChild(t);
      spaeterZurueck(() => t.remove(), 1900);
      setTimeout(() => laufen(links ? rnd(20, W() * 0.3) : rnd(W() * 0.55, W() - BREIT - 20), fertig), 2100);
    }, true);
  }
  const TATZE = `<svg viewBox="0 0 120 90" width="150"><defs><linearGradient id="mi-tz" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b8652a"/><stop offset="1" stop-color="#f7c27e"/></linearGradient></defs>
    <path d="M-10,30 C30,24 66,26 84,32 C100,38 104,58 88,64 C70,70 30,66 -10,62 Z" fill="url(#mi-tz)"/>
    <path d="M10,34 q4,14 0,26 M30,32 q4,16 0,30 M50,32 q3,15 0,30" stroke="#a4511d" stroke-width="5" fill="none" opacity=".45" stroke-linecap="round"/>
    <g fill="#fde9cc"><ellipse cx="86" cy="48" rx="11" ry="13"/><circle cx="100" cy="34" r="5.4"/><circle cx="105" cy="46" r="5.4"/><circle cx="103" cy="58" r="5"/><circle cx="96" cy="68" r="4.4"/></g>
    <g fill="#e39a92"><ellipse cx="86" cy="48" rx="6" ry="7.4"/><circle cx="100" cy="34" r="2.8"/><circle cx="105" cy="46" r="2.8"/><circle cx="103" cy="58" r="2.6"/></g></svg>`;
  // Sitzt oben auf der Kopfleiste und schaut herunter.
  function kopfleiste() {
    const k = document.querySelector(".handy-kopf, .sl-kopf");
    const r = k && k.getBoundingClientRect();
    if (!r || r.bottom < 20) { walk(); return; }
    leapTo(rnd(W() * 0.35, W() * 0.65), r.bottom - HOCH + 10, () => {
      busy = false; setState("sit");
      timer = setTimeout(fertig, rnd(8000, 14000));
    });
  }
  // Kratzt: drei Striemen auf einer Karte/Zeile, die langsam verblassen.
  function kratzen() {
    const ziele = [...document.querySelectorAll("#app .combatant, #app .card-holder, #app details")].filter(sichtbar);
    if (!ziele.length) { paw(); return; }
    const z = pick(ziele), r = z.getBoundingClientRect();
    const x = rnd(r.left + 20, Math.max(r.left + 21, r.right - 70)), y = r.top + Math.min(r.height - 10, 30);
    leapTo(x - BREIT * 0.75, y - HOCH * 0.6, () => {
      if (!cat) return;
      cat.classList.remove("mi-flip-x"); cat.classList.add("mi-paw");
      const k = document.createElement("div");
      k.className = "mimi-kratzer";
      k.innerHTML = `<svg viewBox="0 0 50 40" width="50"><path d="M8,4 q6,16 2,34 M22,2 q6,17 2,36 M36,4 q6,16 2,34" stroke="#7a3a12" stroke-width="2.4" fill="none" stroke-linecap="round" opacity=".75"/></svg>`;
      k.style.transform = `translate3d(${x}px, ${y - 10}px, 0)`;
      document.body.appendChild(k);
      spaeterZurueck(() => k.remove(), 4200);
      say("*krrtz*", 1100);
      setTimeout(fertig, 1000);
    });
  }
  // Schubst eine Zeile/Karte schief - sie rückt sich wieder gerade.
  function schubsen() {
    const ziele = [...document.querySelectorAll("#app .combatant, #app .card-holder")].filter(sichtbar);
    if (!ziele.length) { walk(); return; }
    const z = pick(ziele), r = z.getBoundingClientRect();
    leapTo(r.right - BREIT * 0.3, r.top - HOCH * 0.7, () => {
      if (!cat) return;
      cat.classList.add("mi-flip-x", "mi-paw");
      z.classList.add("mi-schief");
      say("😼", 1000);
      spaeterZurueck(() => z.classList.remove("mi-schief"), 2600);
      setTimeout(fertig, 900);
    });
  }
  // Ätherfunke schwebt vorbei, Mimi jagt ihn und schnappt zu.
  function funken() {
    const f = document.createElement("div");
    f.className = "mimi-funke";
    const vonLinks = Math.random() < 0.5;
    const y = BODEN() - rnd(20, 60);
    f.style.transform = `translate3d(${vonLinks ? -20 : W() + 10}px, ${y}px, 0)`;
    document.body.appendChild(f);
    void f.offsetWidth;
    const zx = rnd(W() * 0.3, W() * 0.7);
    f.style.transform = `translate3d(${zx}px, ${y - 30}px, 0)`;
    spaeterZurueck(() => f.remove(), 3500);
    laufen(zx - BREIT * 0.5, () => {
      sprung(); say("✨", 900);
      f.classList.add("weg");
      setTimeout(fertig, 700);
    }, true);
  }
  // Klaut eine Benny-Münze, rennt weg, bringt sie zurück.
  function muenzeKlauen() {
    const m = [...document.querySelectorAll(".muenze")].find((e) => e.getBoundingClientRect().width > 0);
    if (!m) { zoomies(); return; }
    const r = m.getBoundingClientRect();
    const fl = document.createElement("div");
    fl.className = "mimi-muenze";
    fl.style.transform = `translate3d(${r.left}px, ${r.top}px, 0)`;
    document.body.appendChild(fl);
    m.classList.add("mi-weg");
    const zurueckLegen = () => { m.classList.remove("mi-weg"); fl.remove(); };
    spaeterZurueck(zurueckLegen, 9000);
    void fl.offsetWidth;
    const maul = () => `translate3d(${pos.x + (cat && cat.classList.contains("mi-flip-x") ? 10 : BREIT - 30)}px, ${pos.y + 30}px, 0)`;
    fl.style.transform = maul();
    say("😼", 900);
    setTimeout(() => {
      const links = pos.x < W() / 2;
      fl.classList.add("folgt");
      laufen(links ? -BREIT - 20 : W() + 20, () => {
        fl.style.opacity = "0";
        setTimeout(() => laufen(rnd(W() * 0.3, W() * 0.6), () => {
          fl.style.opacity = "1";
          fl.style.transform = `translate3d(${r.left}px, ${r.top}px, 0)`;
          setTimeout(zurueckLegen, 700);
          say("…", 800);
          fertig();
        }), 1600);
      }, true);
      const iv = setInterval(() => { if (!cat || !fl.isConnected || !fl.classList.contains("folgt")) { clearInterval(iv); return; } if (fl.style.opacity !== "0") fl.style.transform = maul(); }, 60);
      setTimeout(() => { fl.classList.remove("folgt"); clearInterval(iv); }, 5000);
    }, 700);
  }

  // Wollknäuel rollt über den Boden, Mimi jagt hinterher.
  function wolle(dannFroh) {
    if (!cat) return;
    const vonLinks = Math.random() < 0.5;
    const k = document.createElement("div");
    k.className = "mimi-wolle";
    k.textContent = "🧶";
    const y = BODEN() + HOCH - 30;
    k.style.transform = `translate3d(${vonLinks ? -40 : W() + 10}px, ${y}px, 0)`;
    document.body.appendChild(k);
    void k.offsetWidth;
    k.style.transform = `translate3d(${vonLinks ? W() + 40 : -60}px, ${y}px, 0) rotate(${vonLinks ? 900 : -900}deg)`;
    spaeterZurueck(() => k.remove(), 2400);
    const ziel = vonLinks ? W() * 0.7 : W() * 0.15;
    setTimeout(() => laufen(ziel, () => {
      if (dannFroh === true) { busy = false; froh("♥"); schedule(); } else { say(pick(["🐾", "Miau!"]), 900); fertig(); }
    }, true), 350);
  }
  function pfotenSpur() {
    if (!cat) return;
    const start = pos.x;
    const ziel = start < W() / 2 ? rnd(W() * 0.55, W() - BREIT) : rnd(20, W() * 0.4);
    for (let i = 0; i < 9; i++) setTimeout(() => pfote(start + (ziel - start) * (i / 9) + BREIT / 2, BODEN() + HOCH - 14 + (i % 2 ? 6 : -6), ziel > start ? 90 : -90), i * 120);
    laufen(ziel, fertig);
  }
  function pfotenSpurZumRand(links) {
    const y = BODEN() + HOCH - 14;
    const von = links ? W() * 0.45 : W() * 0.55, nach = links ? 6 : W() - 26;
    for (let i = 0; i < 7; i++) setTimeout(() => pfote(von + (nach - von) * (i / 6), y + (i % 2 ? 6 : -6), links ? -90 : 90), i * 160);
  }
  function pfote(x, y, w) {
    const p = document.createElement("div");
    p.className = "mimi-pfote";
    p.innerHTML = PFOTE;
    p.style.transform = `translate3d(${x}px, ${y}px, 0) rotate(${w}deg)`;
    document.body.appendChild(p);
    setTimeout(() => p.remove(), 3200);
  }
  function pfoteBei(x, y) { pfote(x - 9, y + 10, 0); }
  const PFOTE = `<svg viewBox="0 0 20 20" width="18"><g fill="currentColor"><ellipse cx="10" cy="13" rx="5" ry="4"/><circle cx="4" cy="7" r="2.2"/><circle cx="8" cy="4" r="2.2"/><circle cx="13" cy="4" r="2.2"/><circle cx="17" cy="7.5" r="2.2"/></g></svg>`;

  // Fiebert mit: Joker -> Freudensprung mit Funken, Treffer -> erschrickt.
  window.mimiEreignis = function (art) {
    if (!cat || !erwischt || busy) return;
    if (art === "joker") {
      setState("sit"); sprung(); say("✨", 1400);
    } else if (art === "treffer") {
      say("🙀", 1200); sprung();
      setTimeout(() => cat && laufen(pos.x + (cat.classList.contains("mi-flip-x") ? 40 : -40), fertig, true), 300);
    }
  };
  // Besuch von woanders (SL-Mimi ist hergewandert) – wie ein normaler Besuch.
  window.mimiBesuch = () => { if (!cat && M.weg !== heuteStr()) besuch(true); };

  // ---------------------------------------------------------------- Versorgen
  const WAHL = [
    { key: "futter", icon: "🍖", text: "Futter" },
    { key: "trinken", icon: "💧", text: "Trinken" },
    { key: "spielen", icon: "🧶", text: "Spielen" },
    { key: "streicheln", icon: "✋", text: "Streicheln" },
  ];
  let menueTimer = null;
  function menueZu() {
    clearTimeout(menueTimer);
    if (menue) { menue.remove(); menue = null; }
  }
  function menueUmschalten() {
    if (!cat) return;
    if (menue) { menueZu(); return; }
    const r = cat.getBoundingClientRect();
    menue = document.createElement("div");
    menue.className = "mimi-menue";
    const b = beduerfnisse();
    // Füllstand als feiner Ring um den Knopf - ohne Worte, auf einen Blick.
    menue.innerHTML = WAHL.map((w) => `<button type="button" data-mimi="${w.key}" class="${need === w.key ? "wunsch" : ""}" title="${w.text}"${
      b[w.key] != null ? ` style="--voll:${Math.round(b[w.key])}%"` : ""}>${w.icon}</button>`).join("");
    document.body.appendChild(menue);
    const mb = menue.getBoundingClientRect();
    menue.style.left = Math.max(6, Math.min(W() - mb.width - 6, r.left + r.width / 2 - mb.width / 2)) + "px";
    menue.style.top = Math.max(6, r.top - mb.height - 6) + "px";
    menue.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-mimi]");
      e.stopPropagation();
      if (b) { menueZu(); versorgen(b.dataset.mimi); }
    });
    menueTimer = setTimeout(menueZu, 6000);
  }
  document.addEventListener("click", (e) => { if (menue && !e.target.closest(".mimi-menue, .mimi")) menueZu(); });

  function froh(txt) {
    if (!cat) return;
    setState("sit");
    const k = cat.querySelector(".mi-k");
    k.classList.remove("mi-hop"); void k.offsetWidth; k.classList.add("mi-hop");
    if (txt) say(txt, 1400);
  }
  function versorgen(was) {
    if (!cat || busy) return;
    clearTimeout(timer);
    if (launischBis) {
      setState("sit"); cat.classList.add("mi-paw"); say("Fttt!", 1100);
      if (++stoerer >= 3) { launischBis = 0; vertrauen(-1); setTimeout(weggehen, 800); return; }
      schedule(rnd(5000, 9000)); return;
    }
    bleibtBis = Math.max(bleibtBis, Date.now() + 60000);     // versorgt bleibt sie länger
    const gewuenscht = need === was;
    if (was === "streicheln") {
      const jetzt = Date.now();
      streichler = streichler.filter((t) => jetzt - t < 30000).concat(jetzt);
      // Unberechenbar: zu viel gestreichelt -> Tatze.
      if (streichler.length >= 3 && Math.random() < 0.4) {
        setState("sit"); cat.classList.add("mi-paw"); say("Fttt!", 1100);
        schedule(rnd(4000, 7000));
        return;
      }
      if (streichler.length <= 2) vertrauen(1);
      ruhigBis = Math.max(ruhigBis, jetzt + 60000);
      setState("sleep");
      say("schnurr… ♥", 2000, true);
      setTimeout(() => { froh(); schedule(); }, 2200);
      return;
    }
    // Nicht gewollt? Manchmal schnuppert sie nur und dreht ab.
    if (!gewuenscht && Math.random() < 0.4) {
      setState("sit"); say("…", 1200);
      faceTowards(pos.x - 10 * (cat.classList.contains("mi-flip-x") ? -1 : 1));
      schedule(rnd(4000, 7000));
      return;
    }
    vertrauen(gewuenscht ? 3 : 1);
    beduerfnisse()[was] = Math.min(100, M.b[was] + (gewuenscht ? 100 : 40));
    sichern();
    if (gewuenscht) { need = null; gefordert = false; }
    ruhigBis = Math.max(ruhigBis, Date.now() + (gewuenscht ? 180000 : 90000));
    if (was === "spielen") { wolle(true); return; }
    const rechts = !cat.classList.contains("mi-flip-x");
    const napf = document.createElement("div");
    napf.className = "mimi-napf";
    napf.innerHTML = NAPF(was === "futter");
    napf.style.transform = `translate3d(${pos.x + (rechts ? 90 : -8)}px, ${pos.y + HOCH - 24}px, 0)`;
    document.body.appendChild(napf);
    busy = true;
    setState("eat");
    say(was === "futter" ? "mampf" : "schlabber", 1600);
    spaeterZurueck(() => napf.remove(), 2600);
    setTimeout(() => { busy = false; froh(gewuenscht ? "♥♥" : "♥"); schedule(); }, 2400);
  }
  const NAPF = (futter) => `<svg viewBox="0 0 46 22" width="44"><defs><linearGradient id="mi-np" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c94a3a"/><stop offset="1" stop-color="#6e1a12"/></linearGradient></defs>
    <ellipse cx="23" cy="19" rx="22" ry="3" fill="#000" opacity=".3"/><path d="M2,6 L8,19 L38,19 L44,6 Z" fill="url(#mi-np)"/><ellipse cx="23" cy="6" rx="21" ry="4.5" fill="#e06a55"/>
    <ellipse cx="23" cy="6.5" rx="17" ry="3" fill="${futter ? "#8a5a2a" : "#7fc4e6"}"/><path d="M10,12 q13,3 26,0" stroke="#fff" stroke-opacity=".25" stroke-width="1.4" fill="none"/></svg>`;

  function say(txt, ms, follow, laut) {
    if (!cat) return;
    const s = document.createElement("div");
    s.className = "mimi-say" + (laut ? " laut" : "");
    s.textContent = txt;
    document.body.appendChild(s);
    const place = () => {
      if (!cat) return;
      const r = cat.getBoundingClientRect();
      s.style.left = (r.left + r.width * (cat.classList.contains("mi-flip-x") ? 0.3 : 0.7)) + "px";
      s.style.top = (r.top - 6) + "px";
    };
    place();
    if (follow) { const iv = setInterval(place, 200); setTimeout(() => clearInterval(iv), ms); }
    setTimeout(() => s.remove(), ms);
  }

  window.addEventListener("resize", () => {
    if (!cat || busy) return;
    setzen(Math.min(pos.x, W() - BREIT), BODEN(), 0);
  });

  // Nur zum Ausprobieren (Konsole/Musterseite).
  window.mimiStreich = (name) => {
    if (!cat) { erschaffen(W() / 2 - BREIT / 2); erwischt = true; bleibtBis = Date.now() + 600000; }
    busy = false;
    ({ wolle, knopf, skin: skinWechsel, licht: lichtAus, tausch: zeilenTausch, pfoten: pfotenSpur, paw, knock,
       want, fordern, liegen, zoomies, geschenk, wandern, zwinkern, sleep, putzen,
       pissig: () => { launischBis = Date.now() + 200000; stoerer = 0; cat.classList.add("mi-pissig"); say("Fttt!", 1200); },
       niesen, schauen, blick, strecken, hase, tatze, kopfleiste, kratzen, schubsen, funken, muenze: muenzeKlauen, kaetzchen, menue: menueUmschalten,
       futter: () => versorgen("futter"), trinken: () => versorgen("trinken"),
       spielen: () => versorgen("spielen"), streicheln: () => versorgen("streicheln") }[name] || sit)();
  };
  window.mimiBesuchJetzt = () => besuch(true);
  window.mimiVertrauen = (v) => { if (v != null) { M.v = v; sichern(); } return { vertrauen: M.v, stufe: stufe(), heute: M.heute }; };
})();
