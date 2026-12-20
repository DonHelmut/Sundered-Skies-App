# 2.0.78 – Zonen-Karte am Spielleiter-Laptop
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- 🗺 **Zonen-Karte (Spielleiter):** Die Kampfzonen sind keine 9 Zeilen mehr,
  sondern eine kleine Karte: Die Entfernung läuft nach rechts (Nahkampf,
  Nahbereich, Fernbereich, Weitbereich, Außer Reichweite), Gegner oben, Helden
  unten. Im Nahkampf stehen sich beide Seiten an einer roten Linie mit
  ⚔-Siegel gegenüber. Die Karte ist rund 40 % niedriger; jede Zelle bleibt
  Ablageziel zum Ziehen.
- ⚪ **Große Kämpfe:** Ab 4 Figuren in einer Zelle werden daraus runde Marken
  mit Zahl (Name beim Draufzeigen), die Spalte wird breiter. So passen auch
  10 Gegner und 4 Helden in einen Bereich.
- Handys sind unverändert.
