# 2.0.32 – Steckbrief, Bild und Notizen gehen nicht mehr verloren
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

**Behoben**
- 🖼 Ein Bild, das man gleich nach dem Start im Steckbrief wählt (bevor der Spielleiter „Fortsetzen" drückt), bleibt jetzt.
- ✍ Steckbrief halb geschrieben, und der Spielleiter setzt den Kampf fort: Die Seite bleibt offen, der Text bleibt.
- ‹ Zurück (Knopf oder Wisch-Geste) beim Bearbeiten von Steckbrief, Notiz oder Bogen speichert jetzt, statt alles wegzuwerfen bzw. die App zu verlassen. „Abbrechen" verwirft weiterhin.
- 💰 Gibt der Spielleiter mehrere Posten kurz nacheinander, stehen alle im Brief – vorher sah man nur den letzten.

**Feinschliff**
- Schatz-Moment ohne doppelte Überschrift; Spielleiter-Liste „Geld" ohne „0 Fater" und einheitlich Zahl vor Symbol.
- Mitspieler ohne Steckbrief: „Noch kein Steckbrief." statt leerer Seite.
- Notizen: Trennlinie unter den Themen läuft nicht mehr durch den Goldrahmen.

**Aktualisieren:** In der App auf „Jetzt aktualisieren“ tippen. Deine Daten bleiben erhalten.
