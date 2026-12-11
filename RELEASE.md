# 2.0.66 – Sicherungen zeigen, was drin ist
<!--
  Steht hier eine NEUE Version (gleich APP_VERSION in server/paths.py), baut
  GitHub nach dem Merge auf main automatisch das Release
  (.github/workflows/release.yml). Erste Zeile = Titel, Rest = Release-Notizen
  für die Spieler. Bei jedem Release-PR neu schreiben.
-->

- 🛟 Automatische Sicherungen: Jede Zeile zeigt jetzt, was beim Zurückholen
  gegenüber jetzt fehlen würde (z. B. „− 3 Notizen", „− Razgar") oder
  dazukäme, sonst „= wie jetzt". Dazu „vor 2 Std." und 🌙 „Abend beendet".
- ↶ Zurück nach dem Zurückholen einer Sicherung holt nicht mehr die alten
  Charaktere und Vorlagen zurück – es nimmt nur den letzten Kampfschritt zurück.
- ⚔ Am kleinen Laptop (1366 Pixel breit) liegen die Kampf-Knöpfe nicht mehr
  übereinander, wenn nur Spieler ausgeteilt sind und ein Kampf vorbereitet ist.
