# 2.0.65 – Abwarten und Pausieren vertragen sich
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- ⏸ Abwarten: Wird eine abwartende Figur pausiert und wieder zurückgeholt,
  wartet sie nicht mehr ohne Karte weiter. Vorher zeigte ihr Handy
  „Jetzt eingreifen!" und sie bekam mitten in der Runde einen Zug ohne Karte.
