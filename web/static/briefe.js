// ✉ Briefe vom Spielleiter (Kalle, Morgenrunde 17.12.2026, Vorschlag A).
// Post-Reiter und Ankunft einer SL-Nachricht am Handy als Pergamentbriefe.
// Vorher sahen alle Nachrichten gleich aus („🤫 Nur an dich · 23:32" in
// gleichen Kästchen), und nach acht waren die älteren einfach weg. Jetzt sagt
// das Siegel, an wen (rot = geflüstert, Messing = an alle), ältere liegen
// eingeklappt unter „Ältere Briefe" statt zu verschwinden. CSS-Präfix br-.

// Gewachstes Siegel als SVG. Kein CSS-filter auf dem Siegel (ruckelt beim
// Neuzeichnen am Handy) - der Schatten ist eine zweite, versetzte Form.
function briefSiegel(gefl) {
  const [hell, mitte, dunkel, stern, id] = gefl
    ? ["#d1483b", "#9b1f1a", "#5a0c0a", "#6e1410", "brw"]
    : ["#f3d58a", "#c08a2e", "#6a4512", "#7a5418", "brm"];
  const rand = "M20 2c3 0 4 2 6.5 2.6S32 3.5 34 5.6s.8 4.2 1.7 6.6S39 16.8 39 20s-2.4 4.4-3.3 7 .4 4.8-1.7 6.8-4.3.6-6.9 1.6S23 38 20 38s-4.4-2.4-7-3.3-4.8.4-6.8-1.7-.6-4.3-1.6-6.9S1 23 1 20s2.6-4.5 3.4-7.1S4 8.1 6 6.1s4.3-.8 6.8-1.7S17 2 20 2z";
  return `<svg viewBox="0 0 40 42" class="br-siegel-svg" aria-hidden="true"><defs>
    <radialGradient id="${id}" cx="38%" cy="32%" r="70%"><stop offset="0" stop-color="${hell}"/><stop offset=".55" stop-color="${mitte}"/><stop offset="1" stop-color="${dunkel}"/></radialGradient></defs>
    <path d="${rand}" transform="translate(0 2)" fill="rgba(50,12,4,.35)"/>
    <path d="${rand}" fill="url(#${id})"/>
    <circle cx="20" cy="20" r="11.5" fill="none" stroke="${dunkel}" stroke-width="1.2" opacity=".7"/>
    <path d="M20 12.5l2 5.3 5.6.2-4.4 3.5 1.6 5.4L20 23.8l-4.8 3.1 1.6-5.4-4.4-3.5 5.6-.2z" fill="${stern}" opacity=".85"/>
    <ellipse cx="14" cy="11" rx="5" ry="2.4" fill="#fff" opacity=".22" transform="rotate(-30 14 11)"/></svg>`;
}

// Seidenband als Lesezeichen: blass = noch nicht gemerkt (Tipp merkt den
// Brief als Notiz), rot = steht in den Notizen.
function briefBand(an) {
  return `<span class="br-band${an ? " an" : ""}"><svg viewBox="0 0 14 30" aria-hidden="true"><path d="M0 0h14v30l-7-6-7 6z"/></svg></span>`;
}

// Wer das Flüstern noch bekam - sonst redet man am Tisch aneinander vorbei.
function briefMitwisser(m) {
  const s = App.state;
  // Wer inzwischen gegangen ist, fällt weg - sonst stand „mit ?" auf dem
  // Brief, sobald ein Mitwisser das Spiel verlassen hatte (Nachtlauf 1, 18.12.).
  return [].concat(m.target).filter((id) => id !== App.myPlayerId)
    .map((id) => (s.players || []).find((p) => p.id === id)).filter(Boolean)
    .map((p) => esc(spielerAnzeige(p)));
}

// opt.gross: Ankunft (Siegel oben mittig, kein Lesezeichen - erst lesen).
function briefHtml(m, opt = {}) {
  const gefl = m.target !== "all";
  const mit = gefl ? briefMitwisser(m) : [];
  const gemerkt = m.id && nachrichtGemerkt(m.id);
  const merk = !(m.text && m.id) || opt.gross ? ""
    : gemerkt ? `<span class="br-merk an" title="Steht in deinen Notizen">${briefBand(true)}</span>`
    : `<button type="button" class="br-merk" data-act="notiz-merken" data-id="${esc(m.id)}" aria-label="In Notizen merken" title="In Notizen merken">${briefBand(false)}</button>`;
  return `<article class="br-brief${gefl ? " gefl" : ""}${opt.gross ? " gross" : ""}">
      <span class="br-siegel">${briefSiegel(gefl)}</span>
      <header class="br-kopf"><span class="br-wem">${gefl ? "Geflüstert" : "An alle"}</span>${mit.length ? `<span class="br-mit">mit ${mit.join(", ")}</span>` : ""}${m.ts ? `<span class="br-zeit">${zeitKurz(m.ts)}</span>` : ""}</header>
      ${m.text ? `<div class="br-text">${mehrzeilig(m.text)}</div>` : ""}
      ${m.imageUrl ? `<figure class="br-bild"><img src="${esc(m.imageUrl)}" alt="" data-act="open-image" data-url="${esc(m.imageUrl)}"><i></i><i></i><i></i><i></i></figure>` : ""}
      ${merk}
    </article>`;
}

// Post-Reiter: die neuesten 4 offen, der Rest als Stapel zum Aufklappen.
const BRIEFE_OFFEN = 4;
function briefePostHtml(gmMsgs) {
  const liste = gmMsgs.slice().reverse();
  if (!liste.length) {
    return `<div class="panel br-post"><h2 class="br-titel">Post vom Spielleiter</h2>
      <div class="muted small">Noch keine Briefe.</div></div>`;
  }
  const neu = liste.slice(0, BRIEFE_OFFEN), alt = liste.slice(BRIEFE_OFFEN);
  const offen = !!App.briefeAlleOffen;
  return `<div class="panel br-post"><h2 class="br-titel">Post vom Spielleiter</h2>
      ${neu.map((m) => briefHtml(m)).join("")}
      ${alt.length ? `<button type="button" class="br-aelter${offen ? " offen" : ""}" data-act="briefe-aelter" aria-expanded="${offen}">
          <span class="br-stapel"><i></i><i></i><i></i></span>Ältere Briefe<b>${alt.length}</b><span class="br-pfeil">▾</span></button>
        ${offen ? `<div class="br-alt">${alt.map((m) => briefHtml(m)).join("")}</div>` : ""}` : ""}
    </div>`;
}

// Ankunft: alle ungelesenen (höchstens 3, Nachtlauf 2) als Briefe in EINER
// Karte, ein Tipp „Verstanden". Im eigenen Zug als Leiste oben, damit
// Probe-Knöpfe und Uhr frei bleiben (Kalle, 26.11.2026) - dann klein.
function briefAnkunftHtml(ungelesen, leiste) {
  const newest = ungelesen[ungelesen.length - 1];
  const briefe = ungelesen.map((m) => briefHtml(m, { gross: !leiste })).join("");
  return `<div class="msg-overlay br-ankunft${leiste ? " leiste" : ""}">
      <div class="msg-card br-ank${ungelesen.length > 1 ? " mehrere" : ""}">
        ${briefe}
        <button class="big br-gelesen" title="Verstanden" aria-label="Verstanden" data-act="dismiss-msg" data-ts="${newest.ts}">Verstanden</button>
      </div>
    </div>`;
}
