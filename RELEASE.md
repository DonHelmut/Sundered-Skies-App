# 2.0.64 – Auftrag-Stand und Fater-Steine bleiben richtig
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- 📋 Aufträge: Bearbeitet jemand einen Auftrag, während ein anderer
  „Angenommen" tippt, bleibt „Angenommen" jetzt stehen. Vorher löschte das
  Speichern den Stand wieder.
- 💎 Fater: Tippen zwei denselben Stein in der Gruppenkasse fast gleichzeitig
  an, bekommt ihn nur einer. Vorher bekam der zweite still einen anderen
  Stein.
