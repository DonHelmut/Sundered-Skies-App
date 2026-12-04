# 2.0.38 – Zustände laufen von selbst ab, größere Schrift am Handy
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

**Neu**
- ⏳ Verwundbar und Abgelenkt enden jetzt wie im Regelbuch von selbst: am Ende des nächsten Zugs der Figur. Der Chip zeigt dafür eine kleine Uhr und „bis Zugende“.
- ✦ Betäubt: Wer dran ist, wird am Handy zuerst gefragt „Konstitution geschafft?“. Geschafft = nicht mehr betäubt, aber verwundbar bis Ende des nächsten Zugs. Nicht geschafft = Zug vorbei. Der Spielleiter hat dieselben Knöpfe unten in der Leiste.
- 🔠 Schrift am Handy: ⚙ → Schrift → Normal, Groß oder Sehr groß. Alles wird größer, blasse leere Zonen kräftiger – besser lesbar am dunklen Tisch.

**Behoben**
- Initiative-Talente vom Handy: ein kaputter Eintrag ließ das Speichern still scheitern, jetzt werden die gültigen übernommen.
