# 2.0.52 – Nachttest: App übersteht kaputte Dateien
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- Strom weg oder Platte voll mitten im Speichern: Eine Datei mit Bytes, die kein Text sind, ließ die App beim Start abstürzen. Jetzt nimmt sie die Sicherung (.bak) bzw. Standardwerte.
- Kaputte Einstellungen der Mitschrift ließen das Aufnahme-Fenster leer und „Aufnahme starten“ scheitern. Behoben.
- Kaputte Nebendateien bei den Aufnahmen, eine kaputte Mitschrift-Datei, der Update-Ladebalken und die stündliche Sicherung sind jetzt ebenso robust.
