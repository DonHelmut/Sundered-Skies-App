// Alle Regeltexte der App - jeder Satz steht NUR hier.
// Teil der Client-Logik, klassische <script>-Datei mit gemeinsamem globalem
// Bereich (Reihenfolge in index.html zählt: vor bogen.js und regeln.js).
//
// Warum: „Wilder Angriff" stand im Spickzettel (regeln.js) und im Bogen
// (bogen.js) mit zwei verschiedenen Regeln, einer davon aus der alten Ausgabe
// (Regelprüfung 29.12.2026). Beide Anzeigen holen sich den Satz jetzt hier.
//
// quelle: woher der Satz bestätigt ist (nur für uns, steht nie in der App).
//   null = noch nicht nachgeschlagen, am Regelbuch prüfen.
// homebrew: true, sobald ein Satz bewusst vom Regelbuch abweicht.
const REGEL_TEXTE = {
  bewegen: { quelle: null,
    text: `<b>Bewegen</b> bis zu deinem Tempo (meist 6) und <b>eine Aktion</b> ohne Abzug.` },
  rennen: { quelle: null,
    text: `<b>Rennen:</b> Rennwürfel (W6) dazu, dafür −2 auf Aktionen in diesem Zug.` },
  mehrfach: { quelle: "Fan-Referenz gamersplane 28387 (−2 je weiterer Aktion); Obergrenze drei: am Buch prüfen",
    text: `<b>Mehrere Aktionen:</b> bis zu drei. Zwei Aktionen = −2 auf <i>alle</i>, drei = −4.` },
  frei: { quelle: null,
    text: `<b>Freie Aktionen</b> kosten nichts: kurz rufen, etwas fallen lassen, hinwerfen.` },
  abwarten: { quelle: null,
    text: `<b>Abwarten:</b> Karte aufheben und später <b>eingreifen</b> – auch mitten im Zug eines anderen.` },
  erfolg: { quelle: null,
    text: `<b>4</b> oder mehr = Erfolg. Je <b>4 darüber</b> = eine <b>Steigerung</b>.` },
  ass: { quelle: null,
    text: `<b>Ass:</b> Höchstzahl gewürfelt → nochmal würfeln und dazuzählen.` },
  wildwuerfel: { quelle: null,
    text: `<b>Wild-Würfel</b> (W6) immer mitwürfeln, der höhere zählt (nicht beim Schaden).` },
  patzer: { quelle: "Fan-Referenz gamersplane 28387",
    text: `<b>Kritischer Patzer:</b> Eigenschaftswürfel <i>und</i> Wild-Würfel zeigen eine 1 – darf nicht mit Benny wiederholt werden.` },
  treffen: { quelle: null,
    text: `<b>Nahkampf:</b> Kämpfen gegen die <b>Parade</b>. <b>Fernkampf:</b> Schießen gegen <b>4</b> (mittel −2, weit −4).` },
  steigerungTreffer: { quelle: null,
    text: `<b>Steigerung</b> beim Treffen = <b>+1W6 Schaden</b>.` },
  schaden: { quelle: "Fan-Referenz gamersplane 28387",
    text: `Schaden gegen <b>Robustheit</b>: erreicht = Angeschlagen, je 4 darüber = 1 Wunde. War das Ziel schon angeschlagen, wird aus Angeschlagen eine Wunde.` },
  gegenEinen: { quelle: "Combat Survival Guide SWADE v7; hackmd chillbanshee",
    text: `<b>Mehrere gegen einen</b> (nur Nahkampf): +1 aufs Kämpfen je weiterem Angreifer am Ziel (höchstens +4), −1 je Mitstreiter des Ziels, der danebensteht.` },
  wilderAngriff: { quelle: "Combat Survival Guide SWADE v7 (Buch S. 109); hackmd chillbanshee",
    text: `<b>Wilder Angriff</b> (Nahkampf): +2 aufs Kämpfen und den Schaden, dafür bist du <b>Verwundbar</b> (alle Angriffe gegen dich +2) bis zum Ende deines nächsten Zugs.` },
  zurueckziehen: { quelle: null,
    text: `<b>Zurückziehen</b> aus dem Nahkampf: jeder angrenzende Gegner bekommt einen freien Angriff.` },
  zielen: { quelle: null,
    text: `<b>Zielen</b> (der ganze Zug, ohne Bewegung): nächster Angriff +2 – oder bis zu 4 Punkte Abzüge ignorieren.` },
  deckung: { quelle: null,
    text: `<b>Deckung:</b> leicht −2, mittel −4, schwer −6, fast ganz −8.` },
  gezielt: { quelle: null,
    text: `<b>Gezielt:</b> Arm/Bein −2, Kopf −4 (dafür +4 Schaden).` },
  dunkelheit: { quelle: null,
    text: `<b>Dunkelheit:</b> dämmrig −2, dunkel −4, stockfinster −6.` },
  test: { quelle: null,
    text: `Statt anzugreifen den Gegner <b>austricksen</b>: eine passende Fertigkeit gegen ein passendes Attribut des Ziels.` },
  testBeispiele: { quelle: null,
    text: `Zum Beispiel <b>Einschüchtern</b> gegen Willenskraft, <b>Provozieren</b> gegen Verstand, <b>Athletik</b> (Sand in die Augen, Bein stellen) gegen Geschicklichkeit.` },
  testErfolg: { quelle: null,
    text: `<b>Erfolg:</b> Ziel ist <b>Abgelenkt</b> (−2 auf seine Aktionen) <i>oder</i> <b>Verwundbar</b> (alle Aktionen gegen es +2) – bis zum Ende seines nächsten Zugs.` },
  testSteigerung: { quelle: null,
    text: `<b>Steigerung:</b> zusätzlich <b>Angeschlagen</b>.` },
  unterstuetzen: { quelle: null,
    text: `<b>Unterstützen:</b> passender Wurf für einen Verbündeten – Erfolg +1, Steigerung +2 (höchstens +4).` },
  angeschlagen: { quelle: "Combat Survival Guide SWADE v7 (Buch S. 94)",
    text: `<b>Angeschlagen:</b> zu Beginn deines Zugs <b>Willenskraft</b> würfeln. Erfolg = erholt, du handelst normal. Sonst nur freie Aktionen.` },
  angeschlagenBenny: { quelle: "Combat Survival Guide SWADE v7 (Buch S. 94)",
    text: `Mit einem <b>Benny</b> bist du jederzeit sofort erholt.` },
  wunde: { quelle: null,
    text: `Jede <b>Wunde</b>: −1 auf alle Würfe und aufs Tempo (höchstens −3).` },
  ausserGefecht: { quelle: "gmbinder SWADE-Schnellstart (3 Wunden)",
    text: `Wild Cards sind bei der <b>4. Wunde</b> außer Gefecht, normale Gegner früher.` },
  bennyWurf: { quelle: null,
    text: `Einen eigenen Wurf <b>wiederholen</b> (das bessere Ergebnis zählt).` },
  bennyErholen: { quelle: null,
    text: `Sofort von <b>Angeschlagen</b> erholen.` },
  wegstecken: { quelle: "Combat Survival Guide SWADE v7 (Buch S. 96)",
    text: `<b>Wunden wegstecken:</b> gleich nach dem Treffer Konstitution würfeln – Erfolg und jede Steigerung heben eine Wunde auf.` },
  bennyKarte: { quelle: null,
    text: `Zu Beginn der Runde eine <b>neue Initiative-Karte</b> ziehen.` },
  jokerWann: { quelle: null,
    text: `Handeln, wann du willst – auch zwischen anderen.` },
  jokerBonus: { quelle: null,
    text: `<b>Joker:</b> +2 auf alle Würfe <i>und</i> den Schaden, die ganze Runde.` },
};

// Ein oder mehrere Regelsätze als Listenpunkte.
function regelPunkte(...schluessel) {
  return schluessel.map((k) => `<li>${REGEL_TEXTE[k].text}</li>`).join("");
}
