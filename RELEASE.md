# 2.0.76 – Angriffs-Fenster als Duell-Karte
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- ⚔ **Angriffs-Fenster als Duell-Karte:** Angreifer ⚔ Ziel als Medaillons,
  Parade und Robustheit als Messing-Schilde, der angesagte Schaden als Nadel
  auf einer Leiter. Sechs Kacheln in einer Reihe – jede zeigt, was danach
  ist: Wunden-Punkte (neue glimmen) oder roter „AUS“-Stempel. Der Vorschlag
  leuchtet golden.
- 🛠 **Behoben:** Briefe im eigenen Zug sind lesbar und verdecken „Angreifen“
  nicht mehr; kein „mit ?“, wenn der Mitwisser gegangen ist. Würfel-Bogen
  schiebt am kleinen Handy nicht mehr seitwärts.
- 🛠 Getippter Schaden springt nicht mehr auf den nächsten Angriff.
- 🛠 „Neu ziehen“ gibt pausierten Figuren keine Karte mehr.
- 🛠 Wegstecken: beim nächsten Treffer kommt die Frage wieder mit „Nein“
  (Ablehnen kostet keinen Benny).
- 🛠 Aufdecken mit Talenten: das Schild auf verworfenen Karten nennt die
  Talente vom Ziehen, nicht die später umgestellten.
- 🛠 Fater höchstens 999 – ein Vertipper legte sonst den Server lahm.
