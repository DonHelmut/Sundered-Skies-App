# 2.0.67 – Nachttests: Verletzungen, Angriffe, Gruppenkarte, Bennies, Heilen-Runde, Wunden
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- 🦴 Bleibende Verletzungen gingen verloren, wenn der Spielleiter den
  Charakter in der Bibliothek bearbeitet hat (z. B. umbenannt oder Wild Card
  geändert). Beim nächsten Beitritt fehlten sie. Jetzt bleiben sie stehen.
- ⚔ Angriff auf ein Ziel, das inzwischen entfernt wurde, hing als „Angriff
  auf ?“ fest. Jetzt verschwindet die Anfrage. Treffer auf einen schon
  Liegenden meldet nicht mehr „Daneben“.
- 🃏 Gruppenkarte: fiel der Kartenträger weg, lag die Karte doppelt vor.
  Wer pausiert ist, bekommt beim Austeilen keinen Zug ohne Karte mehr.
- 🪙 Erholen per Benny gibt den Benny an den Spielleiter (Hausregel), und eine
  Anfrage trifft nur noch die eigene Figur.
- 🩹 In der Heilen-Runde teilt die Leertaste keine unsichtbare Kampfrunde mehr aus.
- 🩸 Wild Card mit 3 Wunden wird zum Statisten → jetzt richtig K.O.
