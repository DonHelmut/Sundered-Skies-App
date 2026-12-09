# 2.0.59 – Zweites SL-Fenster stört die Aufnahme nicht mehr
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- 🎙 Läuft die Aufnahme im Programm-Fenster und ist die App zusätzlich im
  Browser offen, zeigt das zweite Fenster jetzt „Aufnahme läuft in einem
  anderen Fenster" – statt „unterbrochen" mit „Weiter aufnehmen", was zwei
  Rekorder in dieselbe Aufnahme schreiben ließ. Nach F5 im selben Fenster
  geht es wie gewohnt sofort mit „Weiter aufnehmen".
