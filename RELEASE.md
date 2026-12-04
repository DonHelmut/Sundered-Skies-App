# 2.0.37 – Zug-Leiste mit Karten, schöneres Aufdecken
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

**Neu**
- 🃏 Zug-Leiste: die Reihenfolge als Kartenreihe oben (Spielleiter unter dem Kopf, am Handy im ⚔ Kampf statt der „… ist dran“-Zeile). Wer dran ist, liegt groß und glüht, wer schon dran war, verblasst. Beim Weiterschalten rutscht sie weich weiter.
- Erscheint erst, wenn die Karten ausgeteilt sind (am Handy erst nach dem eigenen Aufdecken), bei neuer Runde blendet sie aus und wieder ein. Nichts rückt dabei.
- ✨ Aufdecken der eigenen Karte aufgewertet, alle 6 Stile: Lichtring, Lichthof und aufsteigende Glut, wenn die Karte liegt. Umdrehen mit Schwung, Abziehen hebt erst an, Lichtwisch mit Funkenspur, Risse vor dem Zersplittern, Glutnebel zerfließt nach oben, Kompassrose bei der Blende.
- ⚔ Nahkampf: beide Seiten stehen sich gegenüber, der Überzahl-Bonus (+1 je weiterem Gegner, höchstens +4) steht gleich an den Figuren. K.O. zählt nicht mit.
- 📱 Am Handy steht die Initiative-Reihenfolge jetzt unter den Kampfzonen (die Zug-Leiste oben reicht meist).

**Behoben**
- Spielleiter-Fenster im Hintergrund verband sich jede Minute neu.
- Dasselbe Bild zweimal hochgeladen lag doppelt im Ordner.
