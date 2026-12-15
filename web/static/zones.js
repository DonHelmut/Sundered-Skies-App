// Kampfzonen – gemeinsamer, zustandsloser Renderer (SL, Spieler, TV).
// Konvergenz-Ansicht (senkrecht): Gegner oben, Spieler unten, ⚔️ Nahkampf als
// geteilte Mitte. `zone` 0..4 = Schritte bis Nahkampf; die Seite ergibt sich aus
// `kind`. Bewegung/Popup liegen in app.js. Global als `Zones`.
(function () {
  const FALLBACK = [
    { key: "melee", label: "Nahkampf", emoji: "⚔️" },
    { key: "near", label: "Nahbereich", emoji: "👣" },
    { key: "far", label: "Fernbereich", emoji: "🏹" },
    { key: "distant", label: "Weitbereich", emoji: "🎯" },
    { key: "out", label: "Außer Reichweite", emoji: "🚫" },
  ];
  // Bänder oben -> unten: Gegner 4..1, Nahkampf 0 (geteilt), Spieler 1..4.
  const BANDS = [
    { z: 4, side: "npc" }, { z: 3, side: "npc" }, { z: 2, side: "npc" }, { z: 1, side: "npc" },
    { z: 0, side: "melee" },
    { z: 1, side: "player" }, { z: 2, side: "player" }, { z: 3, side: "player" }, { z: 4, side: "player" },
  ];

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }
  function initials(name) {
    const p = String(name || "?").trim().split(/\s+/);
    const erst = (p[0] || "?").charAt(0).toUpperCase();
    const letzt = p.length > 1 ? p[p.length - 1] : "";
    // Durchnummerierte Gegner behalten ihre GANZE Nummer ("Ork 11" -> "O11").
    // Vorher zaehlte nur die erste Ziffer: Ork 1, 10, 11, 12 und 13 trugen
    // alle "O1" - ab zehn gleichen Gegnern waren sie nicht zu unterscheiden.
    if (/^\d+$/.test(letzt)) return erst + letzt;
    return (erst + letzt.charAt(0)).toUpperCase();
  }
  function zoneOf(c) {
    const z = c && c.zone;
    return (typeof z === "number" && z >= 0 && z <= 4) ? z : 1;
  }
  // Feind = gegnerischer NPC. Verbündete NPCs (ally) zählen zur Spielerseite.
  function isEnemy(c) { return c.kind === "npc" && !c.ally; }

  function tokenChip(c, activeId, opts) {
    opts = opts || {};
    // Gruppen bekommen eine feste Farbe, damit man auf einen Blick sieht,
    // wer zusammengehoert (Reihenfolge in der Gruppenliste = Farbnummer).
    const gruppenNr = opts.groupIndex && c.groupId ? opts.groupIndex[c.groupId] : null;
    const cls = ["zone-token",
      isEnemy(c) ? "enemy" : "player",
      c.ally ? "ally" : "",
      c.isWildCard ? "wc" : "",
      c.id === activeId ? "active" : "",
      (c.status && c.status.out) ? "out" : "",
      gruppenNr ? "grp grp" + gruppenNr : "",
      (opts.auswahl && opts.auswahl.has(c.id)) ? "ausgewaehlt" : "",
      c.ran ? "ran" : ""].filter(Boolean).join(" ");
    const inner = c.image
      ? `<img src="${esc(c.image)}" alt="">`
      : `<span class="tinit${initials(c.name).length > 2 ? " eng" : ""}">${esc(initials(c.name))}</span>`;
    // Nur der SL zieht Figuren herum. Beim Spieler bleibt alles wie gehabt,
    // sonst koennte er per Ziehen die Bewegungsregeln umgehen.
    const zieh = opts.draggable ? ` draggable="true" data-drag-id="${esc(c.id)}"${c.groupId ? ` data-grp="${esc(c.groupId)}"` : ""}` : "";
    // Haken-Kreis (nur SL, Kalle 29.11.2026): Klick darauf waehlt aus, statt
    // die Karte zu oeffnen. Strg-Klick war am Laptop zu umstaendlich.
    const haken = opts.draggable ? `<span class="t-haken" aria-hidden="true">✓</span>` : "";
    const titel = c.groupId && opts.groupNames && opts.groupNames[c.groupId]
      ? `${c.name} · Gruppe ${opts.groupNames[c.groupId]}`
      : c.name;
    // Verdeckter Gegner: Name (und Bild) auch hier unkenntlich - sonst waere er
    // in der Reihenfolge verwischt, im Zonen-Board aber klar lesbar. Der SL
    // bekommt "blurAnon: false" und sieht alles scharf.
    const tarnen = !!(c.anon && opts.blurAnon);
    const nameHtml = tarnen
      ? `<span class="tname verdeckt">${esc(c.name)}</span>`
      : `<span class="tname">${esc(c.name)}</span>`;
    return `<button type="button" class="${cls}"${zieh} data-act="token-info" data-id="${esc(c.id)}" ` +
      `title="${tarnen ? "Unbekannt" : esc(titel)}">` +
      `${haken}<span class="tdisc${tarnen ? " verdeckt" : ""}">${inner}</span>${nameHtml}</button>`;
  }

  function nahkampfHtml(members, activeId, opts) {
    const feinde = members.filter(isEnemy), freunde = members.filter((c) => !isEnemy(c));
    if (!feinde.length || !freunde.length) return "";
    const steht = (c) => !(c.status && c.status.out);
    const diff = feinde.filter(steht).length - freunde.filter(steht).length;
    const bonus = Math.min(4, Math.abs(diff));
    const seite = (liste, vorn) => liste.map((c) => {
      let t = tokenChip(c, activeId, opts);
      if (vorn && bonus && steht(c)) {
        t = t.replace(/<\/button>$/, `<span class="nk-ueber" title="Überzahl: +${bonus} auf Kämpfen">+${bonus}</span></button>`);
      }
      return t;
    }).join("");
    return `<span class="nk-seite nk-feind">${seite(feinde, diff > 0)}</span>` +
      `<span class="nk-x" aria-hidden="true">⚔</span>` +
      `<span class="nk-seite nk-freund">${seite(freunde, diff < 0)}</span>`;
  }

  // Kampfzonen dicht (Kalle 15.12.2026, Vorschlag A): am Handy waren meist
  // 6–7 von 9 Zeilen leer und schoben die Initiative weit nach unten. Leere
  // Zonen ohne Zugziel nebeneinander werden zu einer schmalen Messing-Kerbe
  // mit den Zonen-Namen; Nahkampf bleibt eigene (rote) Mittellinie, damit man
  // sieht, wo „vorn" ist. Ziele beim Bewegen bleiben groß – sonst trifft man sie nicht.
  function dichtHtml(baender) {
    let out = "", lauf = [];
    const kerbe = (teil, mitte) => `<div class="zd-kerbe${mitte ? " zd-mitte" : ""}">` +
      teil.map((r) => `<span class="zd-st">${r.z.emoji}<i>${esc(r.z.label)}</i></span>`).join('<span class="zd-pkt"></span>') +
      `</div>`;
    const leeren = () => { if (lauf.length) out += kerbe(lauf, false); lauf = []; };
    baender.forEach((r) => {
      if (r.mitte) { leeren(); out += r.leer ? kerbe([r], true) : r.html; return; }
      if (r.leer) lauf.push(r); else { leeren(); out += r.html; }
    });
    leeren();
    return out;
  }

  // combatants: Array; opts: { zones, activeId, interactive, mover:{id,zone,canMove}, dicht }
  function renderTarget(combatants, opts) {
    opts = opts || {};
    const zones = (opts.zones && opts.zones.length === 5) ? opts.zones : FALLBACK;
    const activeId = opts.activeId || null;
    const mover = opts.mover || null;
    const pending = opts.pending || null;   // {id, tz} – Bahn wartet auf Bestätigung
    // Pausierte (benched) Figuren nehmen nicht am Kampf teil -> nicht auf der Karte.
    const list = (combatants || []).filter((c) => !c.benched);

    const baender = BANDS.map((b) => {
      let members;
      if (b.side === "melee") members = list.filter((c) => zoneOf(c) === 0);
      else if (b.side === "npc") members = list.filter((c) => isEnemy(c) && zoneOf(c) === b.z);
      else members = list.filter((c) => !isEnemy(c) && zoneOf(c) === b.z);

      const z = zones[b.z];
      let chips = members.map((c) => tokenChip(c, activeId, opts)).join("");
      // Nahkampf (Kalle 03.12.2026, Vorschlag D): beide Seiten stehen sich mit
      // ⚔ gegenüber, und die Überzahl (SWADE: +1 je weiterem Gegner, höchstens
      // +4) steht gleich am Token der stärkeren Seite. Die Zonen kennen keine
      // Paare, also zählt die ganze Seite im Nahkampf – sonst müsste der SL
      // jedes Paar von Hand verbinden. K.O. zählt nicht mit.
      if (b.side === "melee") chips = nahkampfHtml(members, activeId, opts) || chips;

      // Erreichbar per Tipp? Spieler bewegt sich auf seiner Seite / in die Mitte,
      // 1 Schritt gratis, 2 Schritte = Rennen. Nur wenn Budget frei.
      let reachCls = "", goAttr = "", hint = "";
      if (mover && mover.canMove && (b.side === "melee" || b.side === "player")) {
        const steps = Math.abs(b.z - mover.zone);
        if (steps === 1 || steps === 2) {
          const confirming = pending && pending.id === mover.id && pending.tz === b.z;
          reachCls = " reachable" + (steps === 2 ? " run" : "") + (confirming ? " confirming" : "");
          goAttr = ` data-act="zone-goto" data-id="${esc(mover.id)}" data-tz="${b.z}"`;
          hint = confirming
            ? `<span class="zb-hint">✓ ${steps === 2 ? "Rennen – " : ""}nochmal tippen</span>`
            : `<span class="zb-hint">${steps === 2 ? "🏃 Rennen" : "→ hierher"}</span>`;
        }
      }
      const empty = members.length ? "" : " empty";
      const cls = "zone-band band-" + b.side + empty + reachCls;
      // data-zone macht das Band zum Ablageziel fuers Ziehen (nur SL).
      const ziel = opts.draggable ? ` data-zone="${b.z}"` : "";
      return {
        leer: !members.length && !reachCls, mitte: b.side === "melee", z,
        html: `<div class="${cls}"${ziel}${goAttr}>` +
          `<div class="zb-label"><span class="zb-emoji">${z.emoji}</span>` +
          `<span class="zb-name">${esc(z.label)}</span>${hint}</div>` +
          `<div class="zb-tokens">${chips}</div></div>`,
      };
    });
    const rows = opts.dicht ? dichtHtml(baender) : baender.map((r) => r.html).join("");

    // „waehlt": es ist schon etwas ausgewaehlt - dann zeigen alle Figuren ihren
    // Kreis, und jeder Klick waehlt weiter aus (wie im Fotoalbum am Handy).
    const waehlt = opts.auswahl && opts.auswahl.size ? " waehlt" : "";
    const waehlbar = opts.draggable ? " waehlbar" : "";
    const dicht = opts.dicht ? " zd-an" : "";
    return `<div class="zones-target zones-conv${waehlt}${waehlbar}${dicht}"${opts.interactive ? "" : ' data-readonly="1"'}>${rows}</div>`;
  }

  window.Zones = { LABELS: FALLBACK, renderTarget, zoneOf };
})();
