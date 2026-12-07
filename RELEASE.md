# 2.0.51 – Nachttest: Spielstand übersteht falsche Kennungen
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- Eine Aktion mit Liste statt Text als Kennung konnte den Spielstand so beschädigen, dass er an kein Gerät mehr ging und auch das Fortsetzen scheiterte. Solche Aktionen werden jetzt verworfen.
- Beitritt mit Zahl oder Liste als Name wirft keinen Fehler mehr.
- Zufalls-Eingaben auf Kampf, Bibliothek, Handy-Weg, Sicherung-Einspielen und Kampf-Import geprüft: sonst sauber.
