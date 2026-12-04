# 2.0.38 – Talente speichern robuster
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

**Behoben**
- Initiative-Talente vom Handy: ein kaputter Eintrag in der Liste ließ das ganze Speichern still scheitern. Jetzt werden die gültigen Talente trotzdem übernommen.

**Intern**
- Nachttest: alle Server-, Browser- und Durchspiel-Tests (SL + 3 Handys, Nahkampf-Überzahl, Zug-Leiste, WLAN weg, Neuladen, Server-Neustart mit Fortsetzen) grün.
