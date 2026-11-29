// Seitenhiebe (Kalle 29.11.2026): ab und zu ein frecher Spruch, „ITler am
// Montag" im Caveman-Stil - gewonnen aus der echten Aufnahme vom 27.11.
// (Maultaschen-Kritik vor dem Spiel, alle reden gleichzeitig, Rüstung auf die
// Parade gerechnet …). Selten und zufällig, sonst nervt es (Kalle: „soll ja
// nicht alle durchbeleidigen"). Im Logbuch NIE - „das Logbuch ist hoch und
// heilig".
//
// Alles steht hier in Listen, damit neue Sprüche ohne Programmieren dazukommen
// (Kalle: die App wird irgendwann fertig sein, die Sprüche sollen trotzdem
// wachsen). Nur Text - kein Spruch darf etwas tun.

const SPRUECHE = {
  // Zusatzzeile im „🌅 Abend starten"-Fenster - kurz bevor der Chronist mithört.
  abendFenster: [
    "🍝 Maultaschen-Kritik bitte jetzt. Ab „Los“ hört der Chronist mit.",
    "📸 Profilbilder jetzt. Gleich wird gekämpft, nicht fotografiert.",
    "🗣 Einer redet, die anderen warten. Revolutionäres Konzept.",
    "🎙 Das Mikro steht in der Mitte. Nicht im Hosensack. Kopf hoch.",
  ],
  // Statt „Viel Spaß heute Abend!" nach dem Start. Gern Regel-Hiebe.
  abendToast: [
    "🌅 Viel Spaß! Rüstung zählt zur Robustheit. Nicht zur Parade. Wir hatten das.",
    "🌅 Viel Spaß! Wunden abziehen. Vor dem Jubeln. Jedes. Mal.",
    "🌅 Parade 10 im Lederhemd? Schön wär's. Viel Spaß!",
    "🌅 Der Chronist hört mit. Kässpätzle-Bewertungen bitte per Fax.",
    "🌅 Viel Spaß! „Ich hab nicht gehört“ ist keine Aktion.",
    "🌅 Viel Spaß! Regeln stehen in der App. Vorlesen geht auch leise.",
  ],
  // Beim Einwählen am Handy, nach dem Figurennamen (erstes Wort, klein).
  figur: {
    korgo: [
      "Korgo ist da. Die Axt auch. Das Stahlgerüst zittert schon.",
      "Miau. Letztes Mal 7 % Redezeit. Der Chronist hielt dich für Deko.",
      "Kongo? Korgo! Deutlich sprechen, Katze.",
      "Korgo ist da. Redezeit-Ziel heute: zweistellig.",
    ],
    naxor: [
      "Naxor betritt den Raum. Die Würfel zittern. Das Regelbuch vorsorglich auch.",
      "Furchteinflößend wie immer. Regeln vorlesen geht trotzdem leise.",
      "Ein Elb. Lebt 1000 Jahre. Braucht genauso lang zum Einwählen.",
      "Naxor ist da. Spitze Ohren hören alles. Nur nicht „Du bist dran“.",
      "Elb erkannt. Arroganz-Wert: Robustheit plus 2.",
    ],
    razgar: [
      "Razgar von Jendrichingen. Bis der Name gesagt ist, ist der Kampf vorbei.",
      "Razgar ist da. Grüße an Freund Alberman.",
      "Ein Drakin. Schuppen, Flügel, Würde. Einwählen dauert trotzdem.",
      "Razgar ist da. Bitte nicht in Richtung Handy niesen.",
      "Drakin eingewählt. Feuer nur auf Gegner. Nicht auf die Maultaschen.",
    ],
    flix: [
      "Flix ist da. Flink, fix – nur beim Einwählen nicht.",
      "Flix. Vier Buchstaben. Selbst das Mikro schafft das.",
      "Flix ist da. Initiative hoch, Aufmerksamkeit tief.",
      "Flix eingewählt. Gleich fragt er, wer dran ist.",
      "Flix ist da. Tarnung: perfekt. Bis der erste Gegner kommt. Dann: Disco.",
      "Chamäleon eingewählt. Unsichtbar, solange er keine Angst hat. Also nie.",
      "Flix leuchtet. Entweder Angst oder Akku voll.",
    ],
    svarnok: [
      "Svarnok ist da. Namen deutlich sagen, sonst schreibt das Mikro „Schwarm-Ork“.",
      "Svarnok? Svanrokel? Schwarm-Ork? Egal. Hauptsache da.",
      "Svarnok ist da. Mikro hat kapituliert, schreibt nur noch „der Große“.",
      "Mohnke ist da. Svarnok auch, irgendwo darunter.",
    ],
  },
  // Spielleiter: nur sanft und nur über die App - erzählen kann er.
  sl: [
    "Erzählen: 10 von 10. App: wird schon.",
    "Kleiner Tipp vom Support: „Abend starten“ macht drei Sachen auf einmal.",
    "Austeilen ist der große rote Knopf. Nur so.",
    "Kampf beenden geht per Knopf. Nicht nur per „So, Pizza“.",
  ],
  // Falscher Browser am Android (Beitrittsseite): Grund + Ausweg, Caveman.
  browser: {
    duckduckgo: ["🦆 Ente. Quak. Ente kann nicht App.",
      "Ente vergisst alles, wenn du kurz wegwischst. Nimm <b>Chrome</b>, <b>Samsung Internet</b> oder <b>Firefox</b>. Die können."],
    whatsapp: ["WhatsApp ist Chat. Nicht Browser.",
      "Kein Symbol, vergisst alles. Raus da: <b>Chrome</b>, <b>Samsung Internet</b> oder <b>Firefox</b>."],
    insta: ["Insta kann Bild. Insta nicht App.",
      "In <b>Chrome</b>, <b>Samsung Internet</b> oder <b>Firefox</b> öffnen. Danach weiterscrollen."],
    google: ["Google-App. Falsche Höhle.",
      "QR scannen war gut. Jetzt <b>Chrome</b>, <b>Samsung Internet</b> oder <b>Firefox</b>. Dann geht."],
    snapchat: ["Snapchat? Echt jetzt?",
      "Snapchat merkt sich nix. <b>Chrome</b>, <b>Samsung Internet</b> oder <b>Firefox</b>. Sofort."],
    sonst: ["Kein echter Browser. Merkt nix.",
      "<b>Chrome</b>, <b>Samsung Internet</b> oder <b>Firefox</b> nehmen. Ugh."],
  },
};

// Wie oft: etwa jedes dritte Mal. Tests setzen window.spruchZufall.
const SPRUCH_CHANCE = 0.34;
function spruchWuerfel() {
  return (window.spruchZufall || Math.random)() < SPRUCH_CHANCE;
}
function spruchAus(liste) {
  if (!liste || !liste.length) return "";
  return liste[Math.floor((window.spruchZufall || Math.random)() * liste.length) % liste.length];
}
// Höchstens einmal am Tag je Gerät und Anlass - sonst kommt bei jedem
// Neuladen/Wiederverbinden derselbe Spruch.
function spruchHeuteSchon(anlass) {
  const heute = new Date().toDateString();
  try {
    if (localStorage.getItem("spruch-" + anlass) === heute) return true;
    localStorage.setItem("spruch-" + anlass, heute);
  } catch { /* privates Fenster: dann eben öfter */ }
  return false;
}

function figurSpruch(name) {
  const k = String(name || "").trim().split(/\s+/)[0].toLowerCase();
  return spruchAus(SPRUECHE.figur[k]);
}

// Handy nach dem Beitritt: eigene Figur im Stand suchen (kommt kurz danach).
function spruchZumBeitritt() {
  setTimeout(() => {
    const ich = ((App.state || {}).combatants || []).find((c) => c.playerId && c.playerId === App.myPlayerId);
    const s = ich && figurSpruch(ich.name);
    if (!s || !spruchWuerfel() || spruchHeuteSchon("figur")) return;
    toast(s);
  }, 1500);
}

// SL-Laptop beim Öffnen: selten ein sanfter Hieb.
function spruchFuerSl() {
  setTimeout(() => {
    if (App.role !== "gm" || !spruchWuerfel() || spruchHeuteSchon("sl")) return;
    toast(spruchAus(SPRUECHE.sl));
  }, 4000);
}
