// „Als App aufs Handy": Anleitung iPhone/Android + einmaliger Hinweis-Streifen
// (Kalle, 09.11.2026, Variante 2). Warum: Über das Symbol auf dem
// Startbildschirm findet man die App am nächsten Spielabend sofort wieder,
// statt die Adresse zu suchen - und am iPhone läuft sie dann ohne Safari-Leiste.
// Ein echtes „Installieren" bietet Chrome nur über HTTPS an; im Heim-WLAN gibt
// es nur http, darum eine Anleitung statt eines Knopfs, der es selbst macht.
// Teil der Client-Logik (klassisches <script>, nach dialoge.js geladen).

const ALS_APP_ZU = "alsAppHinweisZu";

function alsAppGeraet() {
  const ua = navigator.userAgent || "";
  // iPad meldet sich seit iPadOS 13 als Mac - nur die Touch-Punkte verraten es.
  if (/iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return "ios";
  if (/Android/.test(ua)) return "android";
  return "";
}

// Schon übers Symbol geöffnet? Dann weder Streifen noch Knopf.
function alsAppLaeuftSchon() {
  try {
    return navigator.standalone === true || window.matchMedia("(display-mode: standalone)").matches;
  } catch { return false; }
}

const ALS_APP_SCHRITTE = {
  ios: { titel: "📲 iPhone: Sundered Skies als App", schritte: [
    "Unten in Safari auf <b>Teilen</b> <span class=\"als-app-taste\">⬆</span> tippen",
    "Runterscrollen → <b>„Zum Home-Bildschirm“</b>",
    "Name vorgeschlagen: „Sundered Skies“ – nach Wunsch ändern → <b>Hinzufügen</b>"],
    fuss: "Ab jetzt übers Symbol öffnen: Vollbild, ohne Safari-Leiste. Am besten mit Safari. " +
          "Beim ersten Öffnen einmal deinen Charakter wählen – das Symbol hat einen eigenen Speicher." },
  android: { titel: "📲 Android: Sundered Skies als App", schritte: [
    "Oben rechts in Chrome auf <b>⋮</b> tippen",
    "<b>„Zum Startbildschirm hinzufügen“</b>",
    "Name nach Wunsch ändern → <b>Hinzufügen</b>"],
    fuss: "" },
};

function alsAppAnleitung(geraet) {
  const g = geraet || alsAppGeraet() || "android";
  const a = ALS_APP_SCHRITTE[g];
  const reiter = ["ios", "android"].map((k) =>
    `<button type="button" class="pill als-app-reiter${k === g ? " aktiv" : ""}" data-geraet="${k}">${k === "ios" ? "iPhone" : "Android"}</button>`).join("");
  const inhalt = `<div class="als-app-reiterzeile">${reiter}</div>
    <ol class="als-app-schritte">${a.schritte.map((s) => `<li>${s}</li>`).join("")}</ol>
    ${a.fuss ? `<p class="muted small als-app-fuss">${esc(a.fuss)}</p>` : ""}
    ${g === "android" && vollbildMoeglich() ? `<button type="button" class="als-app-voll" data-act="vollbild-an">${symbolSvg("maximize")} Vollbild – ohne Adressleiste</button>` : ""}`;
  dialog({ text: a.titel, inhalt, knoepfe: [{ text: "OK", art: "primary", standard: true, abbruch: true, wert: true }] });
  // Umschalten iPhone/Android: Dialog mit dem anderen Gerät neu aufmachen.
  const alle = document.querySelectorAll(".app-dialog-hg");
  const box = alle[alle.length - 1];
  if (box) box.addEventListener("click", (e) => {
    const r = e.target.closest(".als-app-reiter");
    if (r && r.dataset.geraet !== g) { e.stopPropagation(); alsAppAnleitung(r.dataset.geraet); }
  }, true);
  alsAppStreifenWeg(true);
}

function alsAppStreifenWeg(merken) {
  const s = document.getElementById("als-app-streifen");
  if (s) s.remove();
  if (merken) { try { localStorage.setItem(ALS_APP_ZU, "1"); } catch { /* ignore */ } }
}

// Einmal nach dem Beitritt unten einblenden. Nicht beim SL, nicht am PC,
// nicht wenn schon als App geöffnet, nie wieder nach ✕ oder „So geht's".
function alsAppStreifenPruefen() {
  if (document.getElementById("als-app-streifen")) return;
  if (App.role !== "player" || !App.joined || !alsAppGeraet() || alsAppLaeuftSchon()) return;
  try { if (localStorage.getItem(ALS_APP_ZU) === "1") return; } catch { return; }
  const s = el(`<div id="als-app-streifen" role="note">
    <img src="/static/icon-64.png" alt="">
    <div class="als-app-text"><b>Als App aufs Handy?</b><span>Symbol auf dem Startbildschirm${alsAppGeraet() === "ios" ? ", ohne Browser-Leiste" : ""}.</span></div>
    <button type="button" class="als-app-los" data-act="als-app">So geht's</button>
    <button type="button" class="als-app-zu" aria-label="Nicht mehr zeigen">✕</button></div>`);
  s.querySelector(".als-app-zu").addEventListener("click", () => alsAppStreifenWeg(true));
  document.body.appendChild(s);
}
// Erst ein paar Sekunden nach dem Beitritt (Prüfung alle 6 s) - sonst stapelt
// er sich mit der „Neu in 2.0"-Karte und dem ersten Austeilen.
setInterval(alsAppStreifenPruefen, 6000);


// ⛶ Vollbild (Kalle 29.11.2026, Variante C): Am Android bleibt die
// Adressleiste ohne HTTPS in JEDEM Browser, auch übers Symbol auf dem
// Startbildschirm - Chrome macht nur aus HTTPS-Seiten eine echte App. Die
// Vollbild-Schnittstelle des Browsers braucht kein HTTPS. Sie verlangt aber
// einen Tipp: Wer zurück aus einer anderen App kommt, ist wieder normal -
// darum geht es beim nächsten Tipp von selbst wieder ins Vollbild, solange der
// Schalter an ist. iPhone kann das für Seiten nicht (dort hilft das Symbol).
const VOLLBILD_SCHLUESSEL = "vollbild";
function vollbildMoeglich() {
  const d = document.documentElement;
  return !!(d.requestFullscreen || d.webkitRequestFullscreen) && alsAppGeraet() === "android" && !alsAppLaeuftSchon();
}
function vollbildGewollt() {
  try { return localStorage.getItem(VOLLBILD_SCHLUESSEL) === "1"; } catch { return false; }
}
function vollbildIst() { return !!(document.fullscreenElement || document.webkitFullscreenElement); }
function vollbildRein() {
  if (vollbildIst()) return;
  const d = document.documentElement;
  try {
    const p = (d.requestFullscreen || d.webkitRequestFullscreen).call(d, { navigationUI: "hide" });
    if (p && p.catch) p.catch(() => { /* Browser lehnt ab (WebView) - Schalter bleibt, nichts passiert */ });
  } catch { /* egal */ }
}
function vollbildSetzen(an) {
  try { localStorage.setItem(VOLLBILD_SCHLUESSEL, an ? "1" : "0"); } catch { /* privates Fenster */ }
  if (an) vollbildRein();
  else if (vollbildIst()) { try { (document.exitFullscreen || document.webkitExitFullscreen).call(document); } catch { /* egal */ } }
  // Schalter im ⚙-Blatt nachziehen (render() wartet, solange ein Dialog offen ist).
  document.querySelectorAll("[data-act='toggle-vollbild']").forEach((c) => { c.checked = an; });
  render();
}
document.addEventListener("click", (e) => {
  const t = e.target.closest && e.target.closest("[data-act='vollbild-an']");
  if (t) {
    vollbildSetzen(true);
    const ok = t.closest(".app-dialog-hg") && t.closest(".app-dialog-hg").querySelector(".app-dialog button.primary");
    if (ok) ok.click();
    return;
  }
  // Nach dem Zurückkommen: beim ersten Tipp wieder rein (nicht beim Tipp auf
  // den Schalter selbst - der will vielleicht gerade raus).
  if (e.target.closest && e.target.closest(".es-schalter-zeile")) return;
  if (vollbildGewollt() && vollbildMoeglich() && !vollbildIst()) vollbildRein();
}, true);
document.addEventListener("change", (e) => {
  const t = e.target.closest && e.target.closest("[data-act='toggle-vollbild']");
  if (t) vollbildSetzen(t.checked);
});

// Falscher Browser (Kalle 29.11.2026, Variante B): Wer den QR-Code mit der
// Kamera- oder Google-App scannt oder DuckDuckGo nutzt, landet in einem
// Browser, der kein Symbol anlegt und oft beim App-Wechsel alles vergisst.
// Nur dann ein Kasten auf der Beitrittsseite - sonst nichts.
function falscherBrowser() {
  if (alsAppGeraet() !== "android" || alsAppLaeuftSchon()) return "";
  const ua = navigator.userAgent || "";
  // Schlüssel in SPRUECHE.browser - jeder kriegt seinen eigenen Hieb (Kalle 29.11.).
  if (/DuckDuckGo/i.test(ua)) return "duckduckgo";
  if (/WhatsApp/i.test(ua)) return "whatsapp";
  if (/Instagram|FBAN|FBAV|FB_IAB/i.test(ua)) return "insta";
  if (/GSA\//.test(ua)) return "google";
  if (/Snapchat/i.test(ua)) return "snapchat";
  if (/Line\//.test(ua) || /; wv\)/.test(ua)) return "sonst";
  return "";
}
function browserWarnungHtml() {
  const art = falscherBrowser();
  if (!art) return "";
  // Text aus eigener Liste (feste Sprüche, kein Fremdtext) - darum ohne esc.
  const [titel, rat] = SPRUECHE.browser[art] || SPRUECHE.browser.sonst;
  return `<div class="browser-warnung" role="note"><b>${titel}</b>
    <span>${rat}</span>
    <div class="bw-knoepfe"><button type="button" class="bw-chrome" data-act="in-chrome">In Chrome öffnen</button>
      <button type="button" class="bw-kopie" data-act="adresse-kopieren">Adresse kopieren</button></div></div>`;
}
function adresseKopieren() {
  const url = location.origin + "/";
  // navigator.clipboard gibt es nur über HTTPS - im Heim-WLAN der alte Weg.
  const f = document.createElement("textarea");
  f.value = url; f.setAttribute("readonly", ""); f.style.position = "fixed"; f.style.opacity = "0";
  document.body.appendChild(f); f.select();
  let ok = false;
  try { ok = document.execCommand("copy"); } catch { /* egal */ }
  f.remove();
  if (ok) toast("Adresse kopiert – in Chrome einfügen");
  else hinweis(url);
}
document.addEventListener("click", (e) => {
  const t = e.target.closest && e.target.closest("[data-act='in-chrome'], [data-act='adresse-kopieren']");
  if (!t) return;
  if (t.dataset.act === "adresse-kopieren") { adresseKopieren(); return; }
  // Android-Weg, eine Seite in einer bestimmten App zu öffnen. Lehnt der
  // Browser ab, bleibt „Adresse kopieren".
  location.href = `intent://${location.host}/#Intent;scheme=${location.protocol.replace(":", "")};package=com.android.chrome;end`;
});
