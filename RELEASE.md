# 2.0.55 – Sicherungen kommen sich nicht mehr in die Quere
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- 💾 Lief die stündliche Sicherung genau dann, wenn „🌙 Abend beenden",
  „Zurückholen" oder das Update eine Sicherung anlegte, ging eine verloren –
  und Zurückholen konnte scheitern. Jetzt immer nacheinander.
- 🌙 „Abend beenden" sichert eine feste Kopie des Stands, auch wenn Handys
  gerade noch Notizen speichern.
- 🎙 Aufnahme-Daten werden sicherer geschrieben, wenn die genaue Mitschrift
  im Hintergrund zugleich speichert.
