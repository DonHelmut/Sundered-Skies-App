// Verbindung zum Server (WebSocket, Heartbeat, Neuverbinden) und das
// Überbrücken kurzer Aussetzer (Warteschlange).
// Teil der Client-Logik (früher alles in app.js, aufgeteilt 01.10.2026).
// Klassische <script>-Dateien mit gemeinsamem globalem Bereich: Reihenfolge in
// index.html zählt (app.js zuerst, start.js zuletzt) – Code, der beim LADEN
// läuft, darf nur auf Dinge aus früheren Dateien zugreifen.

// --- Verbindung -------------------------------------------------------------

// App-Heartbeat: erkennt eine tote Leitung (WLAN-Aussetzer) in Sekunden, statt
// zu warten bis TCP von selbst zusammenbricht. Alle 4 s ein Ping; bleibt ein
// Ping >3 s unbeantwortet und kam >9 s gar nichts vom Server, Verbindung hart
// schließen -> Reconnect. Bei flackerndem WLAN zählt jede Sekunde: je früher
// wir den Abriss bemerken, desto früher läuft der Wiederaufbau.
// Tot ist die Leitung erst, wenn ein PING unbeantwortet blieb – nicht schon,
// wenn lange nichts kam. Sonst: Chrome bremst Timer in Hintergrund-Tabs auf
// einen Tick pro Minute; der SL-Tab sah dann bei jedem Tick „60 s Stille" und
// kappte eine gesunde Leitung – Neuverbinden im Minutentakt, den ganzen Abend
// (Log vom 29.11.: GETRENNT/VERBUNDEN gm jede Minute).
let heartbeatTimer = null;
let pingOffenSeit = 0;   // Zeitpunkt des ältesten unbeantworteten Pings (0 = keiner offen)
function stopHeartbeat() { if (heartbeatTimer) { clearInterval(heartbeatTimer); heartbeatTimer = null; } }
function herzschlag() {
  const ws = App.ws;
  if (!ws || ws.readyState !== WebSocket.OPEN) return;
  const jetzt = Date.now();
  if (pingOffenSeit && (App.lastRecv || 0) >= pingOffenSeit) pingOffenSeit = 0;   // beantwortet
  if (pingOffenSeit && jetzt - pingOffenSeit > 3000 && jetzt - (App.lastRecv || 0) > 9000) {
    try { ws.close(); } catch { /* egal, wird ohnehin ersetzt */ }
    // NICHT auf onclose warten: bei toter Leitung kommt das erst nach dem
    // Schliess-Handshake, der ins Leere laeuft - so lange stuende alles still.
    leitungVerloren(ws);
    return;
  }
  if (!pingOffenSeit) pingOffenSeit = jetzt;
  try { ws.send(JSON.stringify({ type: "ping" })); } catch { /* nächster Tick */ }
}
function startHeartbeat() {
  stopHeartbeat();
  pingOffenSeit = 0;
  heartbeatTimer = setInterval(herzschlag, 4000);
}
// Handy aufgeweckt: sofort anklopfen und nach gut 3 s nachsehen, statt bis zum
// nächsten Tick zu warten - eine im Schlaf gestorbene Leitung fällt so schnell auf.
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  herzschlag();
  setTimeout(herzschlag, 3200);
});

// Hat das Handy still auf Mobilfunk umgeschaltet? Passiert, wenn das WLAN kein
// Internet hat (Router lebt, Anbieter-Leitung tot): das Handy schickt dann alles
// ueber mobile Daten und findet den Laptop im WLAN nicht mehr – obwohl „WLAN
// verbunden" dasteht. Chrome auf Android verraet das ueber navigator.connection;
// iPhone/Safari kennt die Schnittstelle nicht, dort bleibt es beim allgemeinen
// Hinweis nach 25 s.
// Über die eigene Domain (immer https; im WLAN gibt es nur http) ist Mobilfunk
// ein ganz normaler Weg - dort wären die WLAN-Ratschläge falsch.
function vonAussen() { return location.protocol === "https:"; }
function aufMobilfunk() {
  if (vonAussen()) return false;
  try { return !!navigator.connection && navigator.connection.type === "cellular"; } catch { return false; }
}
try {
  // Mobile Daten aus -> Netz wechselt zurueck aufs WLAN -> sofort neu verbinden
  // statt auf den naechsten 1,5-s-Versuch zu warten; Hinweis aktualisieren.
  if (navigator.connection && navigator.connection.addEventListener) {
    navigator.connection.addEventListener("change", () => {
      if (aufMobilfunk()) App.warMobilfunk = true;
      if ($("offline-hinweis") || offlineTimer) zeigeOfflineHinweis();
      ensureConnected();
    });
  }
} catch { /* ohne Schnittstelle eben nicht */ }

// Merker „zuletzt gesehen" stehen in Server-Zeit. Lief die Laptop-Uhr mal
// vor (falsch gestellt, danach von Windows korrigiert), lagen sie in der
// Zukunft: jede neue SL-Nachricht war „älter" und kam nie, Treffer und Mimi
// ebenso (Extra-Prüfung 09.12.2026). Merker aus der Zukunft -> auf jetzt.
function uhrSprungAbfangen(serverNow) {
  if (!serverNow) return;
  const grenze = serverNow + 60000;
  if (App.lastSeenMsgTs > grenze) {
    App.lastSeenMsgTs = serverNow;
    localStorage.setItem("lastSeenMsgTs", serverNow);
  }
  if (App._lastMimiTs > grenze) App._lastMimiTs = serverNow;
  if (App._lastKampfTs > grenze) App._lastKampfTs = serverNow;
}

function connect() {
  // Keine Doppel-Sockets: läuft schon einer (verbindend/offen), nichts tun.
  if (App.ws && (App.ws.readyState === WebSocket.CONNECTING || App.ws.readyState === WebSocket.OPEN)) return;
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws`);
  App.ws = ws;

  // Jeder Handler prueft, ob ER noch die aktuelle Leitung ist. Sonst kam das
  // spaete onclose einer laengst ersetzten Leitung (Handy aufgeweckt: Heartbeat
  // kappt die alte, Fokus baut sofort eine neue) und stellte die NEUE auf
  // „Getrennt": Hinweis blieb stehen, Heartbeat aus, beim SL „offline".
  ws.onopen = () => {
    if (App.ws !== ws) return;
    App.lastRecv = Date.now();
    App.reconnectTries = 0;
    setStatus("online");
    versteckeOfflineHinweis();
    startHeartbeat();
    // War die Leitung vorher weg? Dauer an den Server melden (fürs Diagnose-Log).
    if (App.wentOfflineAt) {
      const gapMs = Date.now() - App.wentOfflineAt;
      App.wentOfflineAt = 0;
      // Stand das Handy zwischendurch auf Mobilfunk, steht die Ursache im Log.
      const event = App.warMobilfunk ? "wieder verbunden (war auf Mobilfunk)" : "wieder verbunden";
      App.warMobilfunk = false;
      try { ws.send(JSON.stringify({ type: "clientlog", event, gapMs })); } catch { /* egal */ }
    }
  };
  ws.onclose = () => leitungVerloren(ws);
  ws.onerror = () => { if (App.ws === ws) setStatus("reconnect"); };
  ws.onmessage = (ev) => {
    if (App.ws !== ws) return;
    App.lastRecv = Date.now();   // jede Nachricht (auch Pong) hält die Leitung „frisch"
    let msg;
    try { msg = JSON.parse(ev.data); } catch { return; }
    if (msg.type === "pong") return;   // reiner Heartbeat, nichts zu tun
    if (msg.type === "hello") {
      if (veraltetNeuLaden(msg.version, ASSET_VERSION)) return;
      App.role = msg.role;
      document.body.classList.toggle("player", App.role === "player");
      // Die SL-Optik (Kopfleiste, flache Panels, Liste als Tabelle) gilt nur am
      // Laptop - die Handys behalten ihre gewohnte Ansicht.
      document.body.classList.toggle("sl-ansicht", App.role === "gm");
      maybeAutoRejoin();
      if (App.role === "gm") { neuigkeitenZeigen(); spruchFuerSl(); }   // Handys erst nach dem Beitritt
      // ERST nach dem Wieder-Beitritt nachreichen: vorher weiß der Server
      // nicht, wer da sendet, und würde Spieler-Aktionen verwerfen.
      warteschlangeSenden();
    } else if (msg.type === "state") {
      if (msg.state.serverNow) App.clockOffset = msg.state.serverNow - Date.now();
      uhrSprungAbfangen(msg.state.serverNow);
      App.state = msg.state;
      if (App.role === "gm" && !App._ansichtAbgeglichen) {
        App._ansichtAbgeglichen = true;
        if (slAnsichtUebernehmen(msg.state.slAnsicht)) App._letztesHtml = null;
      }
      checkRequestAlert();   // SL: neue Anfrage -> Signal
      checkEffektMeldungen(); // SL: Dauer-Effekt abgelaufen -> Hinweis
      checkTurnNotify();     // Spieler: dran -> Vibration/Ton
      rundenBanner();        // alle: „RUNDE 3" schwebt kurz durchs Bild
      koWechselPruefen();    // Spieler: wieder wach -> Karte richtet sich auf
      pruefeAktivenWechsel();  // SL: aktive Zeile ins Bild holen
      // SL: wartender Update-Hinweis kommt im nächsten ruhigen Moment (nach
      // Kampfende, nach „Fortsetzen/Verwerfen"). update.js lädt später - darum typeof.
      if (typeof updateVonSelbstZeigen === "function") updateVonSelbstZeigen();
      // Während einer laufenden Karten-Aufdeckung NICHT sofort neu rendern – sonst
      // baut render() die Karte neu und sie schnappt aufgedeckt (das „Hakeln").
      // Neuesten Zustand nur merken und direkt nach der Animation einmal anwenden.
      if (App.revealLockUntil && Date.now() < App.revealLockUntil) { App.pendingRender = true; return; }
      // Spieler tippt gerade im Charakterbogen -> nach dem Feld nachholen.
      if (tipptImBogen() || blattScrollt()) { App.bogenWartet = true; if (blattScrollt()) setTimeout(bogenNachholen, 800); return; }
      render();
    } else if (msg.type === "joinError") {
      // Charakter wird gerade woanders gespielt oder ist unbekannt -> zurück
      // auf die Beitrittsseite, mit Erklärung.
      App.joined = false;
      App.joinFehler = msg.message || null;
      App.joinFehlerChar = msg.grund === "belegt" ? msg.charakterId || null : null;
      if (msg.grund === "unbekannt") {
        // Gemerkte ID stammt von einem anderen/alten Server: vergessen, damit
        // das Handy nicht bei jedem Verbinden wieder anklopft.
        App.myPlayerId = null; App.mySchluessel = null; App.myCharacterId = null;
        try {
          localStorage.removeItem("playerId"); localStorage.removeItem("schluessel");
          localStorage.removeItem("characterId");
        } catch { /* egal */ }
      }
      if (App.state && (App.state.roster || []).length) App.joinEntwurf.modus = "liste";
      if (msg.grund === "charakter-unbekannt") {
        // Veraltete ID aus einer früheren Runde vergessen - sonst meldet sich
        // das Handy beim nächsten Laden automatisch wieder damit an.
        App.myCharacterId = null;
        try { localStorage.removeItem("characterId"); } catch { /* egal */ }
      }
      render();
    } else if (msg.type === "joined") {
      App.myPlayerId = msg.playerId;
      App.mySchluessel = msg.schluessel || null;
      App.joined = true;
      try {
        localStorage.setItem("playerId", msg.playerId);
        if (msg.schluessel) localStorage.setItem("schluessel", msg.schluessel);
      } catch { /* privates Fenster */ }
      render();
      neuigkeitenZeigen();
      spruchZumBeitritt();
    }
  };
}

// Leitung weg (onclose oder Heartbeat): nur fuer die AKTUELLE Leitung handeln
// und sie sofort vergessen - ein spaeteres onclose derselben Leitung ist dann
// wirkungslos, und connect() darf gleich eine neue aufbauen.
function leitungVerloren(ws) {
  if (App.ws !== ws) return;
  App.ws = null;
  stopHeartbeat();
  unbeantwortetEinreihen();
  if (aufMobilfunk()) App.warMobilfunk = true;
  if (!App.wentOfflineAt) App.wentOfflineAt = Date.now();
  App.reconnectTries = (App.reconnectTries || 0) + 1;
  setStatus("offline");
  zeigeOfflineHinweis();
  // Kommt die Leitung 20 s nicht zurück, könnte der Laptop eine ANDERE
  // Adresse haben (WLAN-Aussetzer, Router-Neustart). Dann die übrigen
  // bekannten Adressen durchprobieren und dorthin umleiten.
  // Von außen gibt es nur die eine Adresse; dort kann der Link gewechselt haben.
  if (vonAussen()) zutrittPruefen();
  else if (Date.now() - App.wentOfflineAt > 20000) adressFallback();
  setTimeout(connect, 1500);
}

// Der SL hat einen neuen Einladungslink gemacht: dieses Handy käme nie wieder
// rein und verbände sich endlos neu. Neu laden zeigt dann „Kein Zutritt".
function zutrittPruefen() {
  fetch("/api/info", { cache: "no-store" }).then((r) => { if (r.status === 403) location.reload(); }).catch(() => {});
}

// Verbindung weg: großer, ruhiger Hinweis statt nur der kleinen Pille oben.
// Wichtig ist die Bitte, NICHT neu zu laden - ein Neuladen holt die Seite vom
// Server, und genau der ist ja gerade nicht erreichbar. Dann bliebe das Handy
// auf einer leeren Fehlerseite sitzen, während die App sich von selbst wieder
// gefangen hätte.
let offlineTimer = null;
function zeigeOfflineHinweis() {
  const seit = App.wentOfflineAt ? Math.round((Date.now() - App.wentOfflineAt) / 1000) : 0;
  const mobil = aufMobilfunk();
  if (mobil) App.warMobilfunk = true;
  let el = $("offline-hinweis");
  if (!el) {
    // Erst nach 4 s einblenden - kurze Aussetzer soll niemand mitbekommen.
    // Ausnahme Mobilfunk: das geht NICHT von selbst weg, also sofort zeigen.
    if (seit < 4 && !mobil) {
      if (!offlineTimer) offlineTimer = setTimeout(() => { offlineTimer = null; zeigeOfflineHinweis(); }, 4000);
      return;
    }
    el = document.createElement("div");
    el.id = "offline-hinweis";
    el.className = "offline-hinweis";
    document.body.appendChild(el);
  }
  // Ruhig statt Textwand (Kalle 29.10.2026: „soll hochwertig wirken"): kurze
  // Aussetzer sehen nur Ring + einen Satz. Erst wenn es länger dauert (oder
  // das Handy erkennbar auf Mobilfunk ist), kommen die zwei Prüfpunkte - von
  // selbst, sonst müsste man „Hilfe" erst finden.
  const lange = seit > 25 || mobil;
  const bereich = adressBereich(location.hostname);
  const gemerkt = App.warteschlange.length;
  // Kurz weg (Kalle, 14.11.2026, Studio-Runde 2 Vorschlag 4): nur eine ruhige
  // Leiste unten, das Spiel bleibt sichtbar – vorher Vollbild-Dialog PLUS
  // „Getrennt"-Pille oben. Dauert es länger, wird daraus das Blatt mit den
  // Prüfpunkten (schwebt ebenfalls, schiebt nichts).
  const html = !lange ? `
    <div class="offline-box kurz" role="status">
      <div class="offline-sym"><div class="offline-ring"></div></div>
      <div class="offline-kurztext"><b>Verbindung kurz weg</b>
        <span>Nicht neu laden – kommt von selbst zurück.${gemerkt ? ` ✓ ${gemerkt} Eingabe${gemerkt === 1 ? "" : "n"} gemerkt.` : ""}</span></div>
      <button class="ghost" data-act="jetzt-verbinden">↻ Jetzt</button>
    </div>` : `
    <div class="offline-box">
      <div class="offline-ring"></div>
      <div class="offline-titel">${mobil ? "Handy ist auf Mobilfunk" : "Verbindung kurz weg"}</div>
      <div class="offline-status">${vonAussen() ? "Internet da? Läuft die App am Laptop?" : lange ? "Dauert länger – bitte prüfen:" : "Verbinde neu …"}</div>
      ${lange && !vonAussen() ? `<div class="offline-checks">
        <div class="offline-check${mobil ? " ursache" : ""}"><div class="offline-nr">1</div><div><b>Mobile Daten aus</b>
          <span>Ohne Internet im WLAN springt das Handy still auf Mobilfunk.</span></div></div>
        ${bereich ? `<div class="offline-check"><div class="offline-nr">2</div><div><b>Handy-IP beginnt mit ${esc(bereich)}</b>
          <span>Sonst falsches WLAN (z. B. Gast). Zu finden in den WLAN-Einstellungen beim Netz.</span></div></div>` : ""}
      </div>` : `<div class="offline-ruhig">Tab offen lassen, nicht neu laden.</div>`}
      ${gemerkt ? `<div class="offline-gemerkt">✓ ${gemerkt} Eingabe${gemerkt === 1 ? "" : "n"} gemerkt</div>` : ""}
      <button class="primary" data-act="jetzt-verbinden">Jetzt versuchen</button>
      ${lange ? `<div class="offline-fuss">Tab offen lassen · Eingaben werden nachgereicht</div>` : ""}
    </div>`;
  // Nur bei echter Änderung neu setzen - sonst springt der Ring bei jedem
  // Verbindungsversuch (alle 1,5 s) zurück auf Anfang.
  if (el._html !== html) { el.innerHTML = symboleEinsetzen(html); el._html = html; }
}

function versteckeOfflineHinweis() {
  if (offlineTimer) { clearTimeout(offlineTimer); offlineTimer = null; }
  const el = $("offline-hinweis");
  if (el) el.remove();
}

// Der Laptop kann nach einem WLAN-Aussetzer eine andere IP haben. Wir kennen
// aus /api/info alle seine Adressen - die der Reihe nach anklopfen und bei der
// ersten, die antwortet, weitermachen. Läuft höchstens einmal pro Minute.
async function adressFallback() {
  if (App._fallbackLaeuft) return;
  const zuletzt = Number(localStorage.getItem("fallbackZeit") || 0);
  if (Date.now() - zuletzt < 60000) return;
  App._fallbackLaeuft = true;
  localStorage.setItem("fallbackZeit", String(Date.now()));
  try {
    let adressen = [];
    try { adressen = JSON.parse(localStorage.getItem("serverAdressen") || "[]"); } catch { /* egal */ }
    for (const url of adressen) {
      if (url.includes(location.host)) continue;          // die aktuelle bringt nichts
      try {
        const r = await fetch(url + "api/info", { cache: "no-store", signal: AbortSignal.timeout(3000) });
        if (!r.ok) continue;
        const info = await r.json();
        if (!info || !info.prettyUrl) continue;           // fremder Dienst, nicht unsere App
        location.replace(url);                            // dort geht es weiter
        return;
      } catch { /* nächste Adresse */ }
    }
  } finally {
    App._fallbackLaeuft = false;
  }
}

// Handys pausieren beim Sperren die Reconnect-Schleife. Beim Wieder-Aufwecken
// (Tab sichtbar / Fokus / Netz zurück) SOFORT neu verbinden statt zu warten.
function ensureConnected() {
  if (!App.ws || App.ws.readyState === WebSocket.CLOSING || App.ws.readyState === WebSocket.CLOSED) connect();
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) ensureConnected(); });
window.addEventListener("focus", ensureConnected);
window.addEventListener("online", ensureConnected);

// Alle Adressen des Servers merken - Grundlage für adressFallback().
function merkeServerAdressen(info) {
  try {
    const urls = (info && info.urls) || [];
    if (urls.length) localStorage.setItem("serverAdressen", JSON.stringify(urls));
  } catch { /* Speicher voll/gesperrt - dann eben ohne */ }
}

function setStatus(kind) {
  const map = {
    online: ["good", "Verbunden"],
    offline: ["bad", "Getrennt – neuer Versuch…"],
    reconnect: ["warn", "Verbinde neu…"],
  };
  const [cls, txt] = map[kind] || ["", "…"];
  const s = $("status");
  if (s) { s.className = "pill " + cls; s.textContent = txt; }
  // Für den Punkt in der festen Handy-Kopfleiste (spieler.js handyKopfHtml).
  document.body.dataset.verbindung = kind;
}

// --- Aussetzer überbrücken ---------------------------------------------------
// Bisher verschwand jede Aktion, die während eines WLAN-Aussetzers getippt
// wurde, ersatzlos: der Spieler tippt „Zug bestätigen", nichts passiert, und
// niemand merkt warum. Jetzt warten solche Aktionen und werden beim
// Wiederverbinden nachgereicht.
const WARTE_MAX_ALTER = 25000;   // älter als das wäre keine gültige Absicht mehr
const WARTE_MAX_ANZAHL = 20;

function merkeFuerSpaeter(obj) {
  // Herzschlag und Protokollmeldungen nachzureichen wäre sinnlos.
  if (obj.type === "ping" || obj.type === "clientlog") return;
  const text = JSON.stringify(obj);
  // Wer aus Ungeduld fünfmal tippt, soll nicht fünf Aktionen auslösen
  // (verglichen ohne die Kennung „aid" - die ist bei jedem Tipp neu).
  const gleich = JSON.stringify({ ...obj, aid: undefined });
  if (App.warteschlange.some((e) => e.gleich === gleich)) return;
  App.warteschlange.push({ text, gleich, zeit: Date.now() });
  if (App.warteschlange.length > WARTE_MAX_ANZAHL) App.warteschlange.shift();
  zeigeOfflineHinweis();      // Zähler im Hinweis mitführen
}

function warteschlangeSenden() {
  if (!App.warteschlange.length) return;
  const jetzt = Date.now();
  const frisch = App.warteschlange.filter((e) => jetzt - e.zeit < WARTE_MAX_ALTER);
  const verworfen = App.warteschlange.length - frisch.length;
  App.warteschlange = [];
  let ok = 0;
  frisch.forEach((e) => {
    try { App.ws.send(e.text); merkeGesendet(e.text, e.zeit); ok++; } catch { /* Leitung doch wieder weg */ }
  });
  if (ok) toast(`${ok} Aktion${ok === 1 ? "" : "en"} nachgereicht.`);
  if (verworfen) toast(`${verworfen} zu alte Aktion${verworfen === 1 ? "" : "en"} verworfen.`);
}

// Ins Leere getippt: Bei einem WLAN-Aussetzer steht der Socket noch bis zu
// ~12 s auf „offen", bis der Herzschlag merkt, dass er tot ist. Was in dieser
// Zeit gesendet wurde, lag nur im Puffer und verschwand mit dem Schließen -
// still, ohne Hinweis (Nachtlauf 2, 16.12.2026: offline „10 Funken in die
// Kasse" + neue Notiz, danach war beides weg). Darum merkt sich das Gerät
// jede Aktion kurz; kam danach nichts mehr vom Server, kommt sie beim
// Verlust in die Warteschlange. Die Kennung „aid" lässt den Server eine
// Aktion verwerfen, die doch schon angekommen war.
function merkeGesendet(text, zeit) {
  const jetzt = Date.now();
  App.gesendet = (App.gesendet || []).filter((e) => jetzt - e.zeit < WARTE_MAX_ALTER).slice(-WARTE_MAX_ANZAHL);
  App.gesendet.push({ text, zeit: zeit || jetzt, gesendet: jetzt });
}
function unbeantwortetEinreihen() {
  const seit = App.lastRecv || 0, jetzt = Date.now();
  const offen = (App.gesendet || []).filter((e) => e.gesendet > seit && jetzt - e.zeit < WARTE_MAX_ALTER
    && !App.warteschlange.some((w) => w.text === e.text));
  App.gesendet = [];
  if (!offen.length) return;
  App.warteschlange = offen.map(({ text, zeit }) => ({ text, zeit, gleich: text })).concat(App.warteschlange)
    .slice(-WARTE_MAX_ANZAHL);
}

function gmAction(action) { wsSend({ type: "gm_action", action }); }

function wsSend(obj) {
  if (obj.type === "gm_action" && !obj.aid) {
    obj.aid = Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  }
  if (App.ws && App.ws.readyState === 1) {
    try {
      const text = JSON.stringify(obj);
      App.ws.send(text);
      if (obj.type === "gm_action") merkeGesendet(text);
      return true;
    } catch { /* Socket kippte genau jetzt -> unten einreihen */ }
  }
  merkeFuerSpaeter(obj);
  return false;
}
