// 🃏 Joker-Lohn (Kalle 13.12.2026, Setting-Regel „Joker's Wild"): liegt ein
// Joker offen, bekommt jeder Spieler +1 Benny (SL +1 je Wild-Card-Gegner, rechnet
// der Server). Am Handy springt dann eine Goldmünze aus der Mitte in die Münzen
// oben, mit Plakette „JOKER · +1 Benny für alle". Schalter in 🎛 („jokerlohn").
// Klassisches <script> nach modi.js; läuft nur aus render() heraus.
// Nur transform/opacity animiert (kein filter, kein box-shadow - CLAUDE.md).

// Erst NACH dem „JOKER!"-Moment der Karte (Drehen + Blitz ~3 s), sonst liefen
// beide übereinander und die Münze ginge im Blitz unter.
const JL_VERZUG = 3000;
const JL_DAUER = 1900;

function jokerLohnPruefen() {
  const s = App.state;
  if (!s || App.role === "gm") return;
  const jl = s.jokerLohn;
  const nr = jl ? jl.nr : 0;
  const vorher = App._jlNr;
  App._jlNr = nr;
  // Beim ersten Laden nur merken - wer neu lädt, bekommt den alten Lohn nicht nochmal gezeigt.
  if (vorher === undefined || nr === vorher || !nr) return;
  const mine = typeof myCombatant === "function" ? myCombatant() : null;
  if (!mine || !(jl.spieler || []).includes(mine.id) || !funktionAn("bennies")) return;
  // Der normale Benny-Flug (app.js) schweigt solange - eine Münze reicht.
  App._jlHalt = Date.now() + JL_VERZUG + JL_DAUER + 1200;
  if (wenigBewegung()) return;
  clearTimeout(App._jlTimer);
  App._jlTimer = setTimeout(jokerLohnMoment, JL_VERZUG);
}

function jokerLohnMoment() {
  const ziele = [...document.querySelectorAll(".handy-kopf .muenzen .muenze")]
    .filter((m) => m.getBoundingClientRect().width > 0);
  const ziel = ziele[ziele.length - 1] || document.querySelector(".handy-kopf .muenzen");
  if (!ziel || document.querySelector(".jl-hg")) return;
  const r = ziel.getBoundingClientRect();
  const cx = innerWidth / 2, cy = innerHeight * 0.42;
  const hg = document.createElement("div");
  hg.className = "jl-hg";
  hg.setAttribute("aria-hidden", "true");
  let funken = "";
  for (let i = 0; i < 10; i++) funken += `<i class="jl-funke" style="--w:${i * 36}deg"></i>`;
  hg.innerHTML = `<div class="jl-schleier"></div>${funken}
    <div class="jl-muenze" style="--jl-dx:${r.left + r.width / 2 - cx}px;--jl-dy:${r.top + r.height / 2 - cy}px">✦</div>
    <div class="jl-plakette"><b>JOKER</b><span>+1 Benny für alle</span></div>
    <span class="jl-plus" style="left:${r.right + 2}px;top:${Math.max(4, r.top - 4)}px">+1</span>`;
  document.body.appendChild(hg);
  // Ankunft: Münzen oben glimmen kurz (fester Schein auf ::before, nur opacity).
  const kopf = ziel.closest(".muenzen") || ziel;
  kopf.classList.add("jl-ziel");
  setTimeout(() => { hg.remove(); kopf.classList.remove("jl-ziel"); }, JL_DAUER + 2600);
}
