# 2.0.39 – Einstellungen am Handy: Zurück-Knopf, Schrift-Auswahl sichtbar
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

**Behoben**
- ⚙ Einstellungen am Handy: großer „‹ Zurück“-Knopf links oben, der beim Scrollen stehen bleibt (vorher nur ein kleines ✕, das wegscrollte).
- Schrift: die gewählte Stufe ist sofort kräftig dunkel markiert (vorher blieb „Normal“ markiert).
- Neue Version eines Fremd-Pakets (opentelemetry-api 1.46) ließ den Server jede Anfrage mit Fehler beantworten – auf die alte Version festgelegt.
- Connex: die 4 Kapseln werden mit SSL-Treiber über ASIO erkannt.
- Kampf-Einstellungen werden nicht mehr vom ⋯-Menü verdeckt.
