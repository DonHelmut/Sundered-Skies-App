# 2.0.50 – Nachttest: robuster gegen kaputte Nachrichten
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- Nachrichten mit NaN/Infinity werden am Eingang verworfen (Browser schicken so etwas nie; im Spielstand hätte es ungültiges JSON an alle Geräte gegeben).
- Unser Schiff: falsche Eingaben (Liste als Feld, „Infinity") werfen keinen Fehler mehr, Geld ebenso.
- Neuer Rundgang-Test: ganzer Abend mit SL + 3 Handys inkl. Offline, Neuladen, Server-Neustart.
