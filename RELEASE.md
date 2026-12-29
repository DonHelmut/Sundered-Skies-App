# 2.0.93 – Mitschrift mit großem Canary

- Genauer Text nach der Aufnahme: Als zweiter Erkenner arbeitet jetzt Canary groß (1B v2) statt Canary klein. Im Test am echten Abend vom 27.11. rechnete er fast doppelt so schnell und lieferte vollständigere Sätze.
- Fallback immer: Fehlt das Modell, startet es nicht oder bricht ein Stück ab, nimmt die App automatisch den kleinen Canary wie bisher. Keine Aufnahme geht verloren. Im Aufnahme-Panel schaltet „Großes Modell“ auf den kleinen zurück.
- Das Modell (ca. 1 GB, gratis, lokal) lädt die App einmalig von Hugging Face nach `data/modelle`. Schlägt der Download fehl, bleibt alles beim Alten.
- Läuft in einem eigenen Prozess, damit sich die Spracherkennungs-Bibliotheken nicht in die Quere kommen.
