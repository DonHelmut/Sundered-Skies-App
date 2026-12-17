# 2.0.73 – Wer im eigenen Zug fällt, ist nicht mehr dran
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- ☠ **K.O. im eigenen Zug:** Fällt die Figur, die gerade dran ist, ist ihr Zug
  vorbei – kein „Du bist dran!“, keine Uhr und kein Angreifen mehr unter
  „Ausgeschaltet“.
- 🃏 **Karte beim K.O.:** Wer ausgeschaltet ist, hat seine Karte offen liegen.
  Ein Joker zahlt so auch dann allen seinen Benny.
- 📶 **WLAN-Aussetzer:** Was man getippt hat, kurz bevor das WLAN weg war
  (Geld, Notiz, Zug beenden …), geht nicht mehr verloren – es kommt nach,
  sobald das Handy wieder verbunden ist, und zählt nur einmal.
- 🛡 **Wegstecken:** Die Frage verschwindet, wenn Wunden oder Bennies für den
  Abend ausgeschaltet sind.
