# Entwicklung – Stand, Entscheidungen, offene Punkte

Arbeitsnotizen für die Weiterentwicklung auf mehreren PCs. Für Spieler und
Spielleiter ist die [README](README.md) da.

---

## 2.0.102 (02.01.2027): Einladungslink für die eigene Domain

Vorbereitung, damit die App über eine eigene Domain (Cloudflare-Tunnel)
erreichbar sein kann. **Reiner Zusatz** (Kalle: „nur Verbesserungen"): ohne
Domain/Tunnel ändert sich nichts, es entsteht nicht einmal die Datei. Die
Adresse steht bewusst NICHT im Repo (öffentlich).

- `server/zugang.py`, ASGI-Schicht `ZugangsWaechter` (HTTP + WebSocket). „Von
  außen" ist eine Anfrage mit Cloudflare-Köpfen ODER Domain-Namen ODER von
  127.0.0.1 mit fremdem Namen (so liefert der Tunnel ab). Eins reicht.
- Rein kommt sie nur mit `?e=<Link>` (setzt Cookie für 1 Jahr, leitet auf die
  Adresse ohne Link) oder Cookie `ss_zugang` (Abdruck des Links). Sonst „Kein
  Zutritt". Frei sind nur `style.css`, Schrift, Symbole.
- `_is_loopback`: von außen ist nie Spielleiter, obwohl alles als 127.0.0.1 kommt.
- „Neuer Link": erst speichern, dann gelten (sonst wäre der alte bei voller
  Platte nach dem Neustart wieder offen); trennt auch offene Leitungen.
- Keine Sperre nach Fehlversuchen: der Link ist nicht zu erraten, aber am Tisch
  teilen sich alle eine Absender-Adresse.
- iPhone: das Home-Symbol hat eigenen Speicher, darum trägt das Manifest dort den
  Link als `start_url` (Android nicht nötig). **Am echten iPhone ungeprüft.** Nach
  „Neuer Link" muss das iPhone-Symbol neu angelegt werden.
- Fällt das Internet aus, springt ein Handy von der Domain NICHT selbst auf die
  WLAN-Adresse (https darf kein http abfragen): QR-Code am Laptop scannen.
- SL: ⋯ im Beitritt-Panel → „Domain einstellen", dann Zeile „Von überall".
- Link + Adresse: `data/zugang.json`, nicht in Sicherungen.
- Tests: `test_zugang.py`, `test_zugang_sl.py`, `test_zugang_domain.py` (echter
  Browser über https).
- Nächster Schritt: Tunnel in die App einbauen (Bild zuerst).

---

## 2.0.101 (01.01.2027): Treffer-Knöpfe im Gegnerzug mit Wunden-Punkten

In der SL-Reihenfolge zeigen +1/+2/+3 im Gegnerzug jetzt darunter ●/●●/●●●
(Wunden), damit man die Folge vor dem Tippen sieht. Nur Knöpfe (sl.js
`gegnerzugZeileHtml`, CSS `.tz-punkte`), Zeilenhöhe gleich. Von Kalle nach Bild
gewählt. Test: test_treffer_punkte.py.

---

## Wunden-Tropfen (02.01.2027, ohne Versionssprung)

SL-Reihenfolge: Wunden-Plätze der Wild Cards als Tropfen statt leerer Kreise
(`.z-punkt` in style.css, nur CSS). Von Kalle nach Bild gewählt (Nachtlauf 1).

## Ohne Versionssprung (02.01.2027): Anfrage-Hinweis neben der Pille

Kalle wählte den Nachtlauf-2-Vorschlag: `.req-offen` („⧗ Wunde +“) war
`position: absolute` auf der Pillen-Ecke und überdeckte sie. Jetzt `static`
neben der Pille in der Flex-Reihe `.req-knopf-huelle`. Test in
`test_anfragen_pille.py`.

## 2.0.100 (01.01.2027): Anfragen-Pille am Handy wieder lesbar

Bug aus #193: `button.ghost { background: transparent }` (Spezifität 0,1,1)
überstimmte `.req-pille` (0,1,0) – dunkler Messing-Grund weg, cremefarbene
Schrift auf Pergament (2,2:1). Regel jetzt `button.ghost.req-pille`. Test
prüft den Verlauf. Gefunden im nächtlichen Handy-Rundgang.

Zusätzlich (Kalle 01.01. „Bauen“): ✓-Siegel der Briefe-Leiste jetzt auch unter
360 px (Siegel 32 px, Trefferfläche per ::after 48 px, Brieftext >180 px).

## 2.0.99 (31.12.2026): „Verstanden" als ✓-Siegel in der Briefe-Leiste

Im eigenen Zug hing der breite „Verstanden"-Knopf unter den Briefen über der
Karte. Jetzt rundes Messing-Siegel (46 px) rechts neben den Briefen in dunkler
Ablage; Wort bleibt im Knopf (unsichtbar, title/aria-label). Nur CSS
(`.msg-overlay.br-ankunft.leiste`) + title in briefe.js. Von Kalle nach Bild
gewählt. Enthält auch den Modus-Chip-PR (ohne eigenen Sprung).

---

## 2.0.97 (30.12.2026): Runden-Marke in der SL-Zugleiste

Der Trenner zur angedeuteten nächsten Runde (`.zl-trenner b`, zugleiste.js)
war eine 11-px-Ziffer. Jetzt Messing-Siegel mit römischer Zahl (`roemisch()`
aus protokoll.js, Rückfall auf Ziffer). Von Kalle nach Bild gewählt.
Test: tests/browser/test_runden_marke.py.

## Nutzungs-Zähler (Entrümpeln nach echtem Gebrauch)

Stiller Zähler, nur lokal: `server/nutzung.py` schreibt `data/nutzung.json`
(höchstens alle 30 s). Gezählt werden Spielaktionen (`aktion:<typ>`, in
`handle_message`, SL und Handys) und Klick-Ziele der Oberfläche
(`klick:sl|handy:<id/Klassen/aria-label>`, `web/static/nutzung.js`, alle 60 s
gebündelt). Nie Texte, Namen oder Inhalte – sonst landeten Spielernamen in der
Zählung. Nach ein paar Abenden: `python werkzeuge/nutzung.py` listet, was nie
angefasst wurde. Was dann ausgeblendet/entfernt wird, entscheidet Kalle.
Ohne Versionssprung (kommt mit dem nächsten Release).

---

## Arbeitsweise mit mehreren PCs

Es gibt **eine** Quelle der Wahrheit: GitHub (`main`). Jeder PC arbeitet so:

1. **Vor dem Arbeiten holen:** `git pull`
2. Arbeiten, testen (siehe unten)
3. **Zum Schluss sichern:** `git add -A`, `git commit -m "…"`, `git push`

Nie auf zwei PCs gleichzeitig ungesicherte Änderungen liegen lassen – sonst
gibt es beim nächsten Pull Konflikte.

### Einrichtung auf einem neuen PC

```bat
git clone https://github.com/DonHelmut/Sundered-Skies-App.git
cd Sundered-Skies-App
start.bat
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

`start.bat` legt beim ersten Mal die `.venv` an, installiert alles und startet
den Server. Die zweite Zeile installiert die Test-Werkzeuge, die dritte führt
alle Tests aus.

Nicht im Git (bleibt pro PC): `.venv/`, `data/` (Charaktere, Bestiarium,
Sitzung, hochgeladene Bilder), `.claude/`. Charaktere und Bibliotheken lassen
sich über **Export/Import** in der App umziehen.

### Testen

- `.venv\Scripts\python -m pytest` – Server-Logik.
- **GitHub Actions** (`.github/workflows/tests.yml`) lässt die Tests bei jedem
  Push auf Windows laufen; rotes ✗ auf GitHub = vor dem nächsten Pull ansehen.
- Server starten: `.venv\Scripts\python -m server.run` (LAN, QR-Code).
- **Musterseite** für alles Optische: `http://localhost:8000/static/_lab.html` –
  alle Joker-Stile (aktiv + geparkt), Kartenstufen, Talent-Wechsel-Demo.
- **Spieleransicht** braucht ein zweites Gerät oder die LAN-Adresse
  (`http://<laptop-ip>:8000`) – über `localhost` ist man immer Spielleiter.
- Achtung: Die **erste Aktion** nach einem Serverstart verwirft die gespeicherte
  Sitzung („Fortsetzen?"). Vor Tests mit echten Daten erst fortsetzen.

---

## Ohne Versionssprung (29.12.2026): Regeltexte nur an einer Stelle

Kalles Ja zur Idee nach der Regelprüfung. `web/static/regeltexte.js` (`REGEL_TEXTE`) hält jeden Regelsatz einmal, Spickzettel (regeln.js) und Bogen (bogen.js) holen ihn per `regelPunkte(...)`. Je Satz `quelle` (null = noch am Buch prüfen) und bei Bedarf `homebrew: true`; beides steht nicht in der App. Regel ändern = nur dort. Test: tests/test_regeltexte.py, tests/browser/test_regeltexte_browser.py.

## 2.0.95 (29.12.2026): Regelprüfung – Statisten, Wegstecken, Regeltexte

Kalle: „Merke immer nach den Regeln, ansonsten homebrew.“ Bericht: /mnt/project-files/regeln/regelpruefung-2026-12-29.md.

- **Statisten** sind ab Werk bei der 1. Wunde raus (`STATISTEN_STANDARD`, vorher 3). Die alte 3 stand in jeder settings.json und Sicherung: ohne Merker `statistenStandard` wird sie einmal zur 1 (`_statisten_ko_aus`), eine danach in ⚙ gewählte 3 bleibt.
- **Wegstecken** darf jede Wild Card: Gegner zahlen aus dem SL-Pool, Verbündete selbst (`_benny_vorrat`). Die Frage schwebt links über der SL-Leiste (`wegsteckenSlHtml`, `.al-ws`), nichts verschiebt sich; Handys bekommen das Angebot eines Gegners nicht mit.
- **Texte** (regeln.js + bogen.js): Wilder Angriff macht Verwundbar (vorher zwei verschiedene Texte, einer mit der alten „−2 Parade“); Mehrere gegen einen nur Nahkampf, Mitstreiter des Ziels heben auf.
- Tests: test_wegstecken.py, test_game.py, tests/browser/test_wegstecken_sl.py.

## 2.0.92 (28.12.2026): Runden-Pille in der SL-Leiste unten weg

Nachtlauf-2-Vorschlag, Kalle „Bauen“. `rundenZaehler(s)` in der Aktionsleiste (sl.js, `.al-wer`) entfernt: Runde steht schon im Medaillon der Zugleiste und im Panel-Titel. Test: tests/browser/test_runde_pille_weg.py. Zählt die Version hoch; Enthält im Release auch #199 (Notizen ohne Reiterzeile in „Alle“).

## Ohne Versionssprung (28.12.2026): Notizen ohne Reiterzeile in „Alle“
Kalle wählte den Nachtvorschlag: In der Ansicht „Alle“ fehlt die Reiterzeile (Alle/Gruppe/Leute …), die Themen-Zeilen und Kacheln darunter sind schon der Weg. Mit gewähltem Thema bleibt die Zeile (Weg zurück). Tests: Kacheln statt Reiter in Alle. Version zählt der parallele PR „Runden-Pille“ hoch.

## 2.0.90 (27.12.2026): Gegnernamen in der Reihenfolge ganz

Nachtlauf-1-Vorschlag, Kalle „Bauen“. Einzeilige Gegnerzeile (`.combatant.fern`) kürzte den Namen („Pi…“), obwohl rechts Platz war. Jetzt `flex: 0 0 auto; max-width: 11em` am Namen, die Zone (`.zone-chip`) gibt zuerst nach. Längere Namen kürzen weiter (sonst wird die Spalte breiter, siehe test_rundgang_2112). Test: tests/browser/test_namen_ganz.py.

## Ohne Versionssprung (25.12.2026): SL-Zugleiste schlank beim Austeilen

Beim ersten Austeilen eines Kampfes (Runde 1, Reihe noch unsichtbar) ist die SL-Zugleiste nur 41 px hoch mit kleiner Runden-Marke statt 132 px leer; mit der Reihe läuft die Höhe weich zurück (`.zl-schlank` in style.css; ab Runde 2 bleibt sie voll, damit nichts springt). Test: `tests/browser/test_zugleiste_sl_schlank.py`. Kommt mit dem Release des Versions-PRs.

Mitgefixt (wackliger test_zonen_karte_zufall, ~50 %): lange Namen in der Zonenkarte (`.tname` max-width none, nowrap) ragten bei 1100 px 93 px über die Karte → jetzt umbrechen; einzeilige Gegnerzeile (#188) kürzt lange Namen; Zonen-Spalten `minmax(0, …)`.

## 2.0.81 (21.12.2026): Zonen-Namen ganz, Notizen ohne doppelte Leiste

Tages-Vorschläge, Kalle wählte „Beide“. (1) zones.js `karteHtml`: Spalte
„Außer Reichweite“ 1,5fr statt 0,72fr – Namen standen als „P…“. (2) spieler.js:
`.notiz-reiter-leiste` nur, wenn Notizen da sind, eine neue Notiz entsteht oder
ein Filter aktiv ist; leer zeigen die Themen-Kacheln allein den Weg.
Test: tests/browser/test_tages_2112.py. Bilder: screenshots/vorschlaege-2026-12-21/.

## 2.0.80 (21.12.2026): Eigene Zone im „Du bist dran!“-Balken

Nachtlauf mit Design-Vorschlag, Kalle wählte „Bauen“. `meineZoneChip()` in
spieler.js hängt eine Pille (Emoji + Zonenname) an „▶ Du bist dran!“ (Zugleiste
vor dem Aufdecken und `.dran-leiste.ich`); nur mit Zonen-Funktion. Nach dem
Aufdecken zeigt die Leiste die Kartenreihe, dort kein Chip (Platz).
Test: tests/browser/test_zone_im_balken.py. Bilder: screenshots/zone-im-balken-2026-12-21/.

## 2.0.79 (21.12.2026): Zonen-Karte – lange Namen (Nachtlauf 1)

Zufalls-Rundgang `tests/browser/test_rundgang_2112.py` (14 Figuren, lange/
seltsame Namen, set_zone/set_zone_many/move_zone/bench/remove gewürfelt, 3
Fensterbreiten) auf der neuen Zonen-Karte. Befund: bei ~1100 px Fenster
ragte `.zkt` um 18 px über den Rand, weil `.tname` (max 120 px) die Zelle
aufspannte. Fix nur CSS: `.zkt-zelle{min-width:0}`, Marke `max-width:100%`,
Name kürzt mit Auslassung. Sonst sauber (jede nicht pausierte Figur genau
einmal, keine JS-Fehler). Hinweis: Anzeige hinkt nach Änderungen bis zu
einigen Sekunden hinterher, wenn die Cloud-CPU voll ist – kein Bug.

---

## 2.0.78 (20.12.2026): Zonen-Karte am SL-Laptop

Kalle wählte den Vorschlag „Kampfzonen als Karte" (zweiter, verbesserter
Entwurf + Fall 10 Gegner/4 Helden). `Zones.renderTarget(…, {karte: true})`
(zones.js `karteHtml`, nur SL – `tisch.js` setzt `karte: isGM`, Handy bleibt
`dicht`). Grid: Spalten Nahkampf | Nah | Fern | Weit | Außer, Reihen Gegner /
Helden, `.zkt-siegel` (⚔) auf der Grenze. Nahkampf-Überzahl `+n` kommt jetzt
aus `nahkampfSeiten` (gemeinsam mit dem Handy-`nahkampfHtml`). Jede Zelle hat
`data-zone` (Ablageziel für `sl.js` – `.zkt-zelle.ablage-aktiv`/`data-plus`
ersetzen `.zone-band…`). Ab `KOMPAKT_AB` = 4 Figuren: Klasse `kompakt`, nur
Scheibe (Name im `title`), Zahl `.zkt-zahl`, Spalte 1,9× breiter. CSS-Präfix
`zkt-` (`zk-` gehört der Zug-Karte). Tests: `test_zonen_karte.py` neu;
`test_gruppen_auswahl.py` (Zellen statt Bahnen, Lasso bis zur obersten Marke),
`test_vorschlaege_1512.py` (SL: 10 Zellen). Mockups:
screenshots/vorschlaege-2026-12-20/sl-zonen-karte/.

---

## 2.0.77 (20.12.2026): Talent-Fächer beim Aufdecken

Morgenrunde 20.12., Kalle wählte B (Nachtlauf-2-Vorschlag; danach „stoppe alle
Vorschläge" – Nachtläufe nur noch Bugs). `Cards.playTalentFan` (cards.js)
ersetzt `playDiscard`/`playDrawSequence`/`drawSequenceDuration`: alle Karten
aus `draw` fächern gleichzeitig auf (Ebene `.tf-hg` am body, fixed), Siegel ✕
bzw. ≤5 aus `discardReasons` (liefert jetzt `{talent, schnell}`), Plakette mit
den Talenten, die wirklich verworfen haben. Immer `FAECHER.ENDE` = 2,9 s. In
`revealBigCard` (tisch.js) dreht sich die echte Karte unsichtbar darunter um
und wird bei `FAECHER.PLATZ` sichtbar. Behaltener Joker → kein Fächer, normale
Pracht-Drehung + JOKER-Moment (Kalle: „soll ja schon special sein"). CSS `tf-`
statt `discard-*`; _lab.html-Demo spielt den Fächer.
Test: `tests/browser/test_vorschlaege_2012.py` (mit `BILDER=` Screenshots),
`test_rundgang_2012b` prüft jetzt die Plakette statt `.discard-tag`.

## Nachtlauf 3 (20.12.2026): Fater ohne Obergrenze legten den Server lahm

Zufalls-Abläufe Geld/Gruppenkasse/Fater-Steine mit 3 Handys (bezahlen,
einlegen, herausnehmen, wechseln, fremde/doppelte/weggegebene Steine
antippen, SL gibt/nimmt, Server-Neustart dazwischen): Buchungen sauber,
Steine = Stand, kein Stein doppelt, Spieler erzeugen kein Geld.
- **Bug:** Fater durften wie Geld bis 1 Milliarde gehen – aber jeder Fater
  ist ein Stein in einer Liste (Vitrine), die mit jedem Stand ans Handy
  geht. Ein vertipptes „1000000" vom SL oder eine handbearbeitete Datei
  legte eine Million Steine an (200.000 = 0,6 s + 16 MB je Stand, eine
  Milliarde = Server hängt beim Start). **Fix:** `geld.py` `MAX_FATER = 999`
  (Stand gedeckelt, Buchungen darüber abgelehnt). Mit 999 Steinen geprüft:
  Geld-/Gruppe-Reiter am 320er Handy < 1 s, keine JS-Fehler.
- Neu: `tests/test_geld_zufall.py`, `test_geld::test_fater_haben_eine_obergrenze`.

## Nachtlauf 2 (20.12.2026): Schild der Aufdeck-Animation nach Talenten beim Ziehen

Rundgang Talente beim Austeilen mit 3 Handys (Schnell, Kühler Kopf + Schnell,
Zögerlich; Gegner mit Kühlem Kopf aus der Bibliothek), 14 Runden, Talente
zwischen Austeilen und Aufdecken umgestellt, 🔄 Neu ziehen, Abwarten: jede
Karte ließ sich aufdecken, keine JS-Fehler. (Tipp auf „Karte aufdecken"
direkt nach einem Neuzeichnen der Leiste verpufft – das ist die gewollte
700-ms-Sperre der Daumen-Leiste, kein Fehler.)
- **Bug:** Das Schild auf einer verworfenen Karte las die AKTUELLEN Talente.
  Zögerlich gezogen, dann abgewählt → auf dem verworfenen Ass stand
  „Schnell – 5 oder weniger". Jetzt merkt der Server `drawTalente` (Talente
  beim Ziehen, nur bei mehreren Karten) neben `draw`; `revealBigCard` nimmt
  sie, alte Stände ohne Feld fallen auf `talents` zurück.
- Tests: `tests/test_game.py::test_zieh_talente_bleiben_bei_der_karte`,
  `tests/browser/test_rundgang_2012b.py` (rot ohne Fix).

## Nachtlauf 3 (19.12.2026): Neu ziehen bei pausierter Figur

Rundgang „mitten in der Runde umbauen" mit 3 Handys: Spielerin im eigenen Zug
pausieren und zurückholen, neue Karte im eigenen Zug, Verstärkung, aktiven
Gegner entfernen, Ausgeschaltete abräumen, dann Handy offline + Pausieren +
Server-Neustart + Fortsetzen: überall derselbe Aktive, Zug-Knöpfe nur beim
Richtigen, Stand nach Neustart gleich.
- **Bug:** „🔄 Neu ziehen" stand auch im Menü einer pausierten Figur und gab
  ihr eine Karte – die fehlte dann bis zur nächsten Runde im Stapel (Pausierte
  bekommen sonst nie Karten). **Fix:** `game._do_redraw` lehnt bei pausierten
  ab, Knopf in `sl.js` (Rechtsklick-Menü) und `tisch.js` (⋯) ausgeblendet.
- Neu: `tests/browser/test_rundgang_1912c.py`, Regel „pausiert = keine Karte"
  in `tests/test_zufallsablaeufe.py`.

## Nachtlauf 2 (19.12.2026): Duell-Karte – getippter Schaden gilt nur für seinen Angriff

Rundgang Angriffs-Fenster als Duell-Karte (2.0.76) mit 3 Handys: zwei
Angriffe gleichzeitig (+1), Tippen im Schaden-Feld während ein Handy etwas
schickt (Fokus bleibt), „Später", Spieler gegen Spieler + Wegstecken, Ziel
entfernt / Angreifer geht mit offenem Angriff, kleiner Laptop 1024×640.
- **Bug:** Schaden für Angriff A getippt, A auf „Später" → das nächste
  Fenster (anderes Ziel) zeigte denselben Schaden samt vorgewähltem
  Ergebnis. Fix `sl.js`: `App.angriffSchadenFuer` merkt die Anfrage, bei
  anderer Anfrage beginnt das Feld leer.
- Test: `tests/browser/test_rundgang_1912b.py` (rot ohne Fix).
- Baut auf #170 (2.0.76) auf → nach #170 mergen; ohne eigenen Versionssprung.

## 2.0.76 (18.12.2026): Angriffs-Fenster als Duell-Karte

Kalle wählte aus der Morgenrunde C (Nachtlauf-3-Vorschlag). `angriffPopupHtml`
(sl.js) neu als dunkle Messing-Karte, CSS-Präfix `ad-` (style.css, alte
`.ap-*`-Regeln raus). Klassen `angriff-popup`/`angriff-popup-hg`/`ap-knopf`
und `data-act` angriff-ergebnis/-zugende/-spaeter sowie `#angriff-schaden`
bleiben (Fokus-Logik in bogen.js, Tests). Jede Kachel zeigt die Folge mit der
gleichen Grenze wie der Server (Wild Card 4. Wunde, Statisten `statistenKo`,
`autoIncap`). „Zug danach beenden" ist ein Schalter; `tipptImBogen` zählt
Haken/Schalter nicht mehr als Tippen (sonst hielt der Schalter Updates zurück).
Test: tests/browser/test_vorschlaege_1812.py (mit BILDER=… Screenshots).

## Nachtlauf 1 (18.12.2026): Neuheiten 2.0.75 am kleinen Handy

Rundgang mit zwei 320er-Handys durch Briefe, Porträtkarten, Notizen-Register
und Würfel-Bogen, mit sperrigen Werten (lange Briefe, Flüstern an jemanden,
der danach geht, Waffen mit langem Schaden, lange Fertigkeiten). Keine
JS-Fehler. Ohne Versionssprung, nach #166 (2.0.75) mergen.

- **Briefe im eigenen Zug** (`style.css`, `.br-ankunft.leiste`): „Verstanden"
  stand neben dem Brief, der Text bekam keine 100 px (ein Wort je Zeile); bei
  mehreren Briefen gewann die 88vh der großen Ankunft, die Leiste deckte
  „Angreifen" zu. Jetzt unter 480 px Knopf unter den Briefen (klebt unten),
  Leiste höchstens 45vh, Rest scrollt in ihr.
- **„mit ?"** (`briefe.js` `briefMitwisser`): gegangene Mitwisser fallen weg.
- **Würfel-Bogen zu breit** (`style.css` `wb-`): Schaden „St+W4+W6+W8+2"/„6W10"
  brach nicht um (Seite seitwärts), lange Fertigkeiten („Allgemeinwissen")
  schoben den Würfel über den Rand → `flex-wrap`, `minmax(0, 1fr)`,
  Silbentrennung. „Str" (englische Bögen) wird zum Stärke-Würfel.
- Test: `tests/browser/test_rundgang_1812.py`.
- Offen zum Prüfen: `halberWuerfel` rechnet bei W12+x den vollen Bonus auf
  Parade/Robustheit; SWADE sagt evtl. „halber Bonus, abgerundet" – Regelbuch
  nachsehen, nicht geändert.

## Nachtlauf 1 (20.12.2026): Wegstecken – „wie gut?" ohne „Nein" beim nächsten Treffer

Rundgang erster Abend ab leerem Datenordner, alles über die echten Knöpfe:
drei Handys treten mit neuem Charakter bei (Porträt-Beitritt), SL legt den
Kampf im Baukasten an (Gegner dort neu), ▶ Starten, drei Runden mit
Gegnerzug-Leiste, Wegstecken, Erholungs-Proben, Angriffen vom Handy und
Angriffs-Fenster, Kampf beenden. Server-Tests grün, keine JS-Fehler.
- **Bug:** Wer „✦ Wegstecken" tippte und dann nicht antwortete (die Frage
  verschwand: eigener Zug, Heilung, Kampfende), bekam beim NÄCHSTEN Treffer
  gleich „Konstitution – wie gut?" ohne „Nein" – Ablehnen ging nur über
  „Nicht geschafft" und kostete einen Benny. Das Handy merkte sich nur die
  Figur. **Fix:** Angebot trägt eine Nummer (`game.py` `_wegstecken_anbieten`
  → `nr`), das Handy merkt sich das Angebot (`spieler.js` `wsSchluessel`);
  „✓ Gemeldet ⏳" gilt ebenso nur fürs selbe Angebot.
- Neu: `tests/browser/test_rundgang_2012.py`.

---

## 2.0.74 (16.12.2026): Notizen als Register, Würfel-Bogen

Morgenrunde 16.12., Kalle wählte B + C (A „Zustände auf einen Blick" nicht).
- **📖 Notizen als Register** (`notizKachelnHtml` in `spieler.js`, CSS
  `nd-`): „Alle" zeigt Themen mit offenen Einträgen als Register-Zeilen
  (Symbol, Name, Namen kursiv, Messing-Zahl, ›), leere Themen nur als
  Messing-Leiste mit „+"-Marken (Raster, bricht bei vielen um). Vorher 8
  gleich große Kacheln, „Zuletzt geändert" rutschte weit nach unten. Klasse
  `notiz-kachel` bleibt auf beiden als Griff (alte Tests klicken sie).
- **🎲 Würfel-Bogen** (`bogenLesenHtml` Werte/Kampf, `wbWuerfel`,
  `wbWaffeHtml` in `bogen.js`, CSS `wb-`): Attribute/Fertigkeiten als
  Messing-Würfel in Würfelform (W4 Dreieck … W12 Fünfeck, Bonus als rotes
  Siegel), Parade/Robustheit/Tempo als Medaillons, je Waffe Karte
  Treffen (Fertigkeit + schwarzer Wild-Würfel, gegen Parade/4) | Schaden
  (Stärke eingesetzt, „2W8" = zwei Würfel). Verlaufs-id je Würfel eindeutig
  (sonst malt Chrome leer, wenn der erste versteckt ist). Freitext-Werte
  bleiben als Text. `wuerfelTipp` lebt weiter in den Regeln.
- Test: `tests/browser/test_vorschlaege_1612.py` (mit `BILDER=` Screenshots,
  Kontrast in dunklen Skins).

## Nachtlauf 1 (19.12.2026): Sicherung zurückholen + Aufnahme-Routen – sauber

Kein Bug, nur neue Tests (ohne Versionssprung).
- Zufalls-Abläufe SL + Handys, dazwischen ältere oder verstümmelte
  Sicherungen eingespielt (Charakter fehlt, der gerade am Handy gespielt
  wird; Notizen/Kasse/Schiff/Einstellungen fehlen), Handys schreiben
  Bogen/Notizen/Truhe/Kasse: 12 Seeds sauber → `tests/test_sicherung_zufall.py`.
- Rundgang 2 Handys (Würfel-Bogen + Notizen-Register offen): 🛟 Zurückholen
  über die Oberfläche, 🌙 Abend beenden, Server-Neustart + Fortsetzen,
  drittes Handy steigt über Porträtkarte ein → `tests/browser/test_rundgang_1912.py`.
- Müll-Fuzz auf alle Aufnahme-/Sprache-/Sicherungs-HTTP-Routen (2000
  Anfragen, auch Start/Pause/Stück/Löschen durcheinander): kein 500er.
- Kaputte `session.json`-Briefe (Text als Zahl, ts fehlt): kein JS-Fehler,
  nur „NaN"-Datum – bleibt (kommt aus der App selbst nie vor).
- Offen weiter: `halberWuerfel` (bogen.js) zählt bei W12+x den vollen
  Bonus auf Parade/Robustheit; SWADE evtl. halber Bonus abgerundet –
  Regeltext nicht bestätigt, nicht geändert.

---

## Nachtlauf 3 (18.12.2026): Schaden eintippen – Vorschlag über +3 hatte keinen Knopf

Rundgang Kampfhilfen „🎯 Schaden eintippen" + Gruppenkarte mit 2 Handys
(Angriff vom Handy, Schaden im Angriffs-Fenster, Treffer-Auswahl mit 🧮) und
Neustart-Fuzz (zufällige Abläufe → speichern → neue Instanz → Fortsetzen →
Stand vergleichen → weiterspielen): Neustart sauber.
- **Bug:** Schaden mehr als 3 Steigerungen über der Robustheit (22 gegen 6)
  → Vorschlag „+4 Steigerungen", aber die Knöpfe gingen nur bis +3, keiner
  war markiert. Der SL nahm +3, eine Wild Card ohne Wunden blieb mit 3
  Wunden stehen statt auszufallen. **Fix:** `sl.js` angriffPopupHtml – der
  letzte Knopf wird dann +4 (Server zählt ohnehin höchstens 4). Treffer mit
  🧮 meldete „+ 6 Wunden (jetzt 6)", eingetragen wurden 4 → auf 4 begrenzt.
- **Bug 2 (CI, Windows):** Gleich nach „Fortsetzen" sind alle Handys noch
  getrennt. Die erste SL-Aktion deckte die Karte dessen auf, der dran war
  (`_offline_aufdecken`), und zahlte so einen verdeckten Joker-Lohn aus,
  bevor sein Handy zurück war. **Fix:** `game.py` – 30 s Gnadenfrist nach
  dem Fortsetzen (`FORTSETZEN_GNADE`); fehlt das Handy danach noch, deckt
  der Server wie bisher auf.
- Neu: `tests/browser/test_rundgang_1812c.py`, `tests/test_neustart_zufall.py`.

---

## Nachtlauf 2 (18.12.2026): SL am kleinen Laptop – Tasten hinter Fenstern, „Kampf beenden" abgeschnitten

Rundgang SL bei 1024/1280/1366 px, Kampf nur per Tastatur, alle Fenster aus
Kopfzeile, „Mehr"-Menü und Seitenleiste geöffnet und jeweils Tasten gedrückt.
- **Bug 1:** Leertaste/Enter/W/T/H liefen weiter, während ein Fenster den
  Kampf verdeckte (🎛 „Was nutzen wir heute?", 📖 Anleitung, Tastenkürzel,
  Charakterbogen, Chronik, Geld-Blatt, Angriffs-Fenster vom Handy) → der SL
  gab dahinter unsichtbar den nächsten Zug frei bzw. beendete den Zug mit
  offenem Angriff. **Fix:** `ereignisse.js` – Tasten ruhen, solange eins
  davon offen ist (`KAMPF_VERDECKT`); Esc und ? gehen weiter.
- **Bug 2:** Kampf-Knopfzeile bricht absichtlich nie um. Im schmalen Panel
  (1024–1100 px, oder mit „… weg"/„Alle heilen" dazu) ragte „🏁 Kampf
  beenden" über den Rand – abgeschnitten, nicht klickbar. **Fix:**
  `kampfKnoepfeEinpassen` (sl.js, nach jedem Zeichnen + bei Größenänderung)
  setzt `.eng`, wenn sie nicht passt → Zurück/Countdown/Beenden nur mit
  Zeichen (Tooltip bleibt). Bei normaler Breite unverändert.
- Test: `tests/browser/test_rundgang_1812b.py`.
- Ohne Versionssprung (kommt mit dem nächsten Release-PR).

## 2.0.75 (17.12.2026): Briefe vom Spielleiter, Charakterwahl als Porträtkarten

Morgenrunde 17.12., Kalle wählte A + C (B „Handout-Mappe" nicht).
Nachtlauf 3 (#165) kam hier mit hinein statt einzeln (nach jedem Merge
auf main wieder ENTWICKLUNG.md-Konflikt, Windows-CI ~55 min).
- **✉ Briefe** (`web/static/briefe.js`, neu, lädt vor `spieler.js`; CSS
  `br-`): `briefePostHtml` ersetzt die alte ✉-Liste (nur 8, Rest weg) –
  4 offen, Rest unter „Ältere Briefe" (`briefe-aelter`, `App.briefeAlleOffen`).
  `briefAnkunftHtml` ersetzt das Banner: ungelesene (max. 3, Nachtlauf 2) als
  große Briefe in EINER `.msg-overlay .msg-card`, im eigenen Zug als Leiste.
  Pergament mit festen Farben auf jedem Skin; Siegel als SVG mit eigener
  Schattenform statt CSS-filter.
- **🎴 Porträtkarten** (`renderJoin` in `spieler.js`, CSS `lo-`): nur noch
  zwei Modi – Auswahl-Gitter und „Neuer Charakter". `join-belegt` wackelt nur,
  `join-name`/`join-name-ok` klappen den Spielernamen auf/zu (Enter auch).
  Klassen `join-char`/`belegt`/`join-titel`/`join-spieler` bleiben für Tests.
- Tests: `tests/browser/test_vorschlaege_1712.py`; alte Tests auf Briefe/
  Gitter umgestellt (test_design, test_rundgang_1712b, test_spielabend,
  test_entwurf_wechsel, test_bedienbarkeit_leiste).

## 2.0.74 (16.12.2026): Notizen als Register, Würfel-Bogen

Morgenrunde 16.12., Kalle wählte B + C (A „Zustände auf einen Blick" nicht).
- **📖 Notizen als Register** (`notizKachelnHtml` in `spieler.js`, CSS
  `nd-`): „Alle" zeigt Themen mit offenen Einträgen als Register-Zeilen
  (Symbol, Name, Namen kursiv, Messing-Zahl, ›), leere Themen nur als
  Messing-Leiste mit „+"-Marken (Raster, bricht bei vielen um). Vorher 8
  gleich große Kacheln, „Zuletzt geändert" rutschte weit nach unten. Klasse
  `notiz-kachel` bleibt auf beiden als Griff (alte Tests klicken sie).
- **🎲 Würfel-Bogen** (`bogenLesenHtml` Werte/Kampf, `wbWuerfel`,
  `wbWaffeHtml` in `bogen.js`, CSS `wb-`): Attribute/Fertigkeiten als
  Messing-Würfel in Würfelform (W4 Dreieck … W12 Fünfeck, Bonus als rotes
  Siegel), Parade/Robustheit/Tempo als Medaillons, je Waffe Karte
  Treffen (Fertigkeit + schwarzer Wild-Würfel, gegen Parade/4) | Schaden
  (Stärke eingesetzt, „2W8" = zwei Würfel). Verlaufs-id je Würfel eindeutig
  (sonst malt Chrome leer, wenn der erste versteckt ist). Freitext-Werte
  bleiben als Text. `wuerfelTipp` lebt weiter in den Regeln.
- Test: `tests/browser/test_vorschlaege_1612.py` (mit `BILDER=` Screenshots,
  Kontrast in dunklen Skins).

## Nachtlauf 3 (17.12.2026): Kommen und Gehen mitten im Kampf

Rundgang mit drei Handys: neues Handy mitten in der Runde, SL wirft eine
Figur im eigenen Zug raus (Kick, mit offenem Abwarten), Verlassen im eigenen
Zug mit offenem Angriff, SL benennt Charakter um, zweites Handy will eine
gespielte Figur und übernimmt sie, sobald das alte weg ist. Dazu
Zufalls-Abläufe (200 Seeds) mit Beitreten/Verlassen/Weg/Kick/Charakter
löschen/umbenennen zwischen SL-Aktionen: Server sauber.
- **Bug:** „„Korgo“ ist gerade auf einem anderen Handy“ blieb über der Liste
  stehen, obwohl Korgo darunter schon wieder frei war (altes Handy weg).
  Der Server schickt jetzt `grund: "belegt"` + `charakterId` mit, das Handy
  nimmt die Meldung weg, sobald der Charakter frei ist (`App.joinFehlerChar`).
- Neu: `tests/browser/test_rundgang_1712c.py`, `tests/test_beitritt_zufall.py`.

## Nachtlauf 2 (17.12.2026): ✉ Nachrichten – kein Flüstern geht mehr unter

Rundgang mit drei (dann vier) Handys: Flüstern an einen/mehrere, „an alle",
Bennies mitschicken, Lesezeichen in Notizen, Server-Neustart + Fortsetzen,
viele Nachrichten, Verlauf leeren, neues Handy kommt dazu.
- **Bug 1:** Zwei SL-Nachrichten kurz hintereinander (Flüstern, dann „an
  alle") → am Handy kam nur die neueste als Banner, „Verstanden" galt für
  beide – das Flüstern sah man nie. **Fix:** `spieler.js` zeigt alle
  ungelesenen (höchstens die letzten 3) untereinander in EINER Karte, mit
  Trennlinie, ein Tipp „Verstanden" (nacheinander wären es mehr Tipps
  gewesen, und ein neues Handy hätte den ganzen Verlauf bekommen).
- **Bug 2:** Alle Nachrichten lagen in EINEM 50er-Topf. Kampf-Meldungen
  (jeder Treffer/jede Heilung/jedes Angriffsergebnis) und Mimi drückten nach
  einem längeren Kampf alle SL-Nachrichten aus ✉ und aus dem Bild-Archiv;
  50 Flüsterer an einen Spieler löschten den Verlauf der anderen. **Fix:**
  `game._nachrichten_kuerzen`: Meldungen die letzten 30, SL-Nachrichten
  bleiben, solange sie für irgendeinen Empfänger unter seinen letzten 50
  sind (Obergrenze 400).
- Nebenbei: wackliger Test `test_angeschlagen_uhr_wartet_auf_probe`
  (Joker-Lohn gab zufällig einen Benny) → Stapel ohne Joker.
- Tests: `tests/test_nachrichten_verlauf.py`,
  `tests/browser/test_rundgang_1712b.py`.
- Ohne Versionssprung (kommt mit dem nächsten Release-PR).

## 2.0.73 (16.12.2026): Nachtlauf 1 – K.O. im eigenen Zug, K.O.-Karte offen

Rundgang mit 3 Handys rund um „Ausgeschaltet“ (2.0.72), Joker, Heilen mitten
in der Runde, Server-Neustart (`tests/browser/test_rundgang_1612.py`).
- **K.O. im eigenen Zug** (`Game._ko_im_zug`, in `apply` nach dem Handler):
  fiel die Figur, die dran war (Treffer, SL stellt Wunden), blieb sie dran –
  Handy zeigte unter „Ausgeschaltet“ „Du bist dran!“, Uhr, ⚔ Angreifen und
  Abwarten. Jetzt endet der Zug beim Wechsel auf K.O. (nicht bei
  Gruppenkarten; wer schon K.O. ist und vom SL drangesetzt wird, bleibt dran).
- **K.O.-Karte offen** (`Game._ko_aufdecken`): K.O.-Spieler bekommen eine
  Karte, kommen aber nie dran und haben seit 2.0.72 keinen Aufdecken-Knopf →
  Karte blieb verdeckt, Joker-Lohn fiel weg. Server legt sie offen.
- Wackliger Test `test_angeschlagen_uhr_wartet_auf_probe`: Joker beim
  Austeilen gab +1 Benny (Joker-Lohn) → zählt jetzt vom Stand davor.
  `test_rundgang_1512` zieht Joker auch, wenn beide in fremder Hand liegen.

## Nachtlauf 1 (17.12.2026): 🎛 Teile an/aus mitten im Kampf

Rundgang mit drei Handys: alle 16 Schalter aus „Was nutzen wir heute?" einzeln
aus- und wieder eingeschaltet, während Zug, Angriffs-Anfrage, Countdown,
Effekt, Angeschlagen und ein offenes Wegstecken-Angebot liefen; alle
Handy-Reiter je Schalter. Keine JS-Fehler.
- **Bug:** 🩸 Wunden aus → „1 Wunde – wegstecken?" stand weiter groß am
  Handy (Wunden selbst ausgeblendet), und nach Bennies aus/an kam ein altes
  Angebot zurück.
- **Fix:** `_do_set_funktionen` räumt offene Angebote ab, sobald Wunden oder
  Bennies aus sind; `_wegstecken_anbieten` bietet dann nichts an; Handy
  prüft `funktionAn("wunden")` mit. Test in `tests/test_wegstecken.py`.
- Ohne Versionssprung (kommt mit dem nächsten Release-PR).
## Nachtlauf 3 (16.12.2026): Lange Zeilen im Charakterbogen bleiben ganz

Rundgang Charakterbogen am Handy mit drei Handys: Werte über die echten
Felder, Foto vom Papierbogen mitten im Bearbeiten, Talente/Glück, zwei
gleichzeitig (einer speichert, einer bricht ab), SL ändert den Charakter,
„Alte Bilder aufräumen", Gerätewechsel (verlassen, neues Handy nimmt den
Charakter), Server-Neustart + Fortsetzen (`tests/browser/test_rundgang_1612c.py`).
- **Bug:** `_bogen_sauber` schnitt Talente/Handicaps nach 40, Ausrüstung nach
  60, Waffen-Notiz nach 40 Zeichen still ab. Die Felder hatten keine
  Zeichenbremse - nach dem Speichern stand „Kampfreflexe (+2 auf Erholung
  von Angesc".
- **Fix:** Zeilen bis 160, Waffen-Name 60, Notiz 120 (Server); Eingabefelder
  tragen dieselben Grenzen als `maxlength` (`BOGEN_MAX` in `bogen.js`).
  Passt auch auf 320 px ohne Seitwärts-Wischen.
- Ohne Versionssprung (kommt mit 2.0.73, PR #159).

## Nachtlauf 2 (16.12.2026): Eingaben im WLAN-Aussetzer gehen nicht mehr verloren

Rundgang Geld/👥 Notizen/eigene Notizen mit drei Handys, ein Handy im
Aussetzer, einmal mit Server-Neustart (`tests/browser/test_rundgang_1612b.py`).
- **Bug:** Bis der Herzschlag eine tote Leitung bemerkt (~9–12 s), steht der
  Socket auf „offen". Was in der Zeit getippt wurde, lag nur im Puffer und
  war mit dem Schließen still weg (Kasse, Notiz). Die Warteschlange griff erst
  NACH dem Bemerken.
- **Fix:** `verbindung.js` merkt sich jede gesendete `gm_action` kurz
  (`merkeGesendet`); kam danach nichts mehr vom Server, reiht
  `unbeantwortetEinreihen` sie beim Verlust vorn in die Warteschlange ein.
  Jede `gm_action` trägt eine Kennung `aid`; `server/app.py`
  `_schon_erledigt` verwirft eine schon gelaufene (sonst doppelt gebucht,
  falls sie doch noch durchkam). Nur im Speicher: nach einem Server-Neustart
  zählt, was gespeichert ist. Alte Handys ohne `aid` wie bisher.
- Ohne Versionssprung (kommt mit 2.0.73, PR #159).

## 2.0.72 (15.12.2026): Zonen dicht, Misch-Moment, Ausgeschaltet am Handy

Morgenrunde, Kalle: „Alle Vorschläge bauen“ (Nachtläufe 1–3).
- **A Kampfzonen dicht** (`zones.js` `dichtHtml`, Option `dicht` nur Handy aus
  `tisch.js`): leere Zonen ohne Zugziel nebeneinander → eine Messing-Kerbe
  (`.zd-kerbe`), leerer Nahkampf → rote Mittellinie (`.zd-mitte`). Besetzte
  Zone: Name klein oben, Figuren volle Breite. Ziele beim Bewegen bleiben
  große Bänder. SL/TV unverändert (SL braucht alle Bänder als Ablageziel).
- **B Misch-Moment** (`app.js` `rundenBanner`): stand im letzten Zustand
  `reshuffleNext` (jetzt auch im Spieler-Snapshot), zeigt das Rundenband den
  Stapel (`.mi-band`, 2,6 s, nur transform/opacity) mit „NEU GEMISCHT“.
- **C Ausgeschaltet am Handy** (`cardSlot(..., {ko: true})` nur für `#bigcard`):
  schräge dunkle Karte, Riss, Messing-Plakette, Wunden-Punkte; kein
  „Karte aufdecken“ mehr. Server meldet Aufwachen mit `art: "geweckt"`
  (apply_heal, heil_wurf, heal_players) → `wachMoment` grünes Band
  „WIEDER AUF DEN BEINEN“; `koWechselPruefen` lässt die Karte sich aufrichten.
- Test: `tests/browser/test_vorschlaege_1512.py` (mit `BILDER=<ordner>` Screenshots).

## 2.0.71 (15.12.2026): Nachtlauf 3 – K.O. läuft nicht mehr

Rundgang Kampfzonen mit 3 Handys (Bahn tippen + bestätigen, einmal je Runde,
fremde Figur, Nahkampf-Überzahl mit K.O., Server-Neustart, neue Runde, Gruppe
mit Spielerin) → sauber, bis auf:

- **Bug:** Eine K.O. gegangene Spielerfigur bekam am Handy weiter die Bahnen
  „→ hierher"/„🏃 Rennen", und `move_zone` mit `byPlayer` nahm es an – die
  bewusstlose Figur lief in den Nahkampf. Genauso pausiert (Server) und
  betäubt (SWADE: keine Bewegung bis zur geschafften Probe). Jetzt
  `_kann_laufen` in `server/game.py` + `canMove` in `renderZonesPanel`
  (`tisch.js`). Der SL setzt weiter frei.
- **Bug:** `gruppenAblageHtml` filterte `c.out` (gibt es nicht, steht in
  `status`) – das Gruppen-Feld zählte K.O. Mitglieder mit, das Gruppen-Menü
  listete sie.
- Beobachtet, bewusst gelassen: nach Neuladen des SL deckt `runReveals` alle
  Karten nacheinander auf (bis ~3–4 s); Stände in der Zeit kommen gesammelt
  danach (Anti-Hakeln).
- Tests: `tests/test_zonen_laufen.py`, `tests/browser/test_rundgang_1512c.py`.

## 2.0.70 (15.12.2026): Nachtlauf 2 – Entwürfe bleiben beim Charakter

Rundgang Spieler verlassen/neu beitreten mit offenen Entwürfen.

- **Bug:** Bogen-Entwurf, Talent-Entwurf, angefangene Notiz und noch nicht
  bestätigte eigene Notizen (`App.notizenLokal`) lagen nur im Handy-Speicher
  und überlebten „Spiel verlassen". Wer danach als anderer Charakter beitrat,
  sah den Bogen im Bearbeiten-Modus – „✓ Speichern" schrieb Tessas Parade,
  Talente und Glück auf Korgo. Jetzt `eigeneEntwuerfeVerwerfen()`
  (`aktionen.js`) in `doLeave` und in `renderPlayer`, sobald die eigene Figur
  einen anderen Charakter hat als vorher (nicht beim ersten Stand nach dem
  Laden – dort holt `gruppe.js` die Entwürfe bewusst zurück).
- Test: `tests/browser/test_entwurf_wechsel.py` (Wechsel + Gegenprobe Neuladen).

## 2.0.69 (15.12.2026): Nachtlauf 1 – verdeckter Joker zahlt nach dem Zug

Rundgang mit 3 Handys über die Neuheiten aus 2.0.68 (Joker-Lohn beim
Aufdecken, Abwarten in die nächste Runde, Handy weg + Server deckt auf,
Server-Neustart mit verdecktem Joker, Effekt-Plaketten über Runden, Zug-Leiste
mit 6 „Wolkenpirat der Sturmflotte" am kleinen Handy) → sauber, bis auf:

- **Bug:** Deckte ein Spieler (Handy verbunden) seinen Joker nicht selbst auf
  und der SL beendete den Zug (Leertaste/„Zug beenden"/Uhr), blieb die Karte
  die ganze Runde für alle verdeckt – und der Joker-Lohn fiel mit der nächsten
  Runde weg (`jokerLohnOffen` wurde vom neuen Austeilen überschrieben). Jetzt
  legt `_zug_fertig` die Karte nach dem eigenen Zug offen; der Spieler deckt im
  Zug weiter selbst auf (Kalle), danach zahlt `_joker_lohn_pruefen` wie sonst.
- Tests: `tests/test_joker_lohn.py::test_verdeckter_joker_zahlt_nach_dem_zug`,
  `tests/browser/test_rundgang_1512.py`.

## 2.0.68 (13.12.2026): Joker-Lohn

Kalles Wahl aus der Morgenrunde 13.12. (Nachtlauf-Vorschlag „🃏 Joker-Lohn“,
Setting-Regel „Joker's Wild“).

- Server (`game.py`): Beim Ziehen eines Jokers (Austeilen, „neu ziehen“) merkt
  sich die Figur `jokerLohnOffen`. `_joker_lohn_pruefen` (nach jeder Aktion,
  nach `reveal` und beim Offline-Aufdecken) zahlt, sobald die Karte offen
  liegt: +1 Benny je Spieler-Wild-Card (nicht pausiert), SL-Pool +1 je
  Wild-Card-Gegner. Erst beim Aufdecken, sonst verriete die Münze den Joker
  eines Spielers. Der Merker sorgt dafür, dass ein Joker genau einmal zahlt
  (auch beim Abwarten über die Runde). `jokerLohn` {nr, von, spieler, sl} im
  Stand. Schalter `jokerlohn` in FUNKTIONEN (🎛), braucht `bennies`.
- Handy (`jokerlohn.js`, CSS `jl-`): nr steigt → nach 3 s (erst JOKER-Moment
  der Karte) Münze aus der Mitte in die Münzen oben, Plakette „JOKER · +1
  Benny für alle“. Der normale Benny-Flug (`bennyFlug`) schweigt so lange
  (`App._jlHalt`). Beim ersten Laden nur merken, kein alter Lohn.
- Tests: `tests/test_joker_lohn.py`, `tests/browser/test_joker_lohn_browser.py`.

## Nachtlauf 3 (14.12.2026): Effekte mit Rundenzahl enden mit dem Kampf

Ohne Versionssprung (kommt mit 2.0.68 aus PR #149).



- **Neu (Kalle 14.12.2026, Vorschlag „Effekte als Messing-Plaketten"):**
  Dauer-Effekte als Messing-Medaille mit Symbol + Runden-Ring (bis 5
  Segmente), „noch 4" / „letzte Runde" (glimmt) / „bleibt" (∞). Am Handy oben
  über der Karte, beim SL in der Reihenfolge. SL-⋯-Menü: Runden-Leiste
  1/2/3/5/∞ (5 vorgewählt, `App.effektRunden`) + Knöpfe Schutz/Brennt/
  Unsichtbar/Verwirrt/Gebunden/Tempo + ✎ Eigener (`eingabe`) = 2 Tipps statt
  Name tippen + Zahl + „+ Effekt". Alles in 3 Spalten innerhalb der
  Menübreite (Kalle: „nicht übermalen, muss rein passen"). CSS-Präfix `ef-`,
  `tisch.js` effektPlakette/effektSteuerung. Test
  `tests/browser/test_effekt_plaketten.py`.
- **Bug (CI-Fund):** Nach Server-Neustart mitten im Kampf, solange
  „Fortsetzen?" wartet, sah der vorläufige Stand (ohne Karten) am Handy wie
  Ruhe aus → die Chronik „Was bisher geschah" ging an jedem Handy auf und lag
  nach dem Fortsetzen über den Knöpfen. Jetzt nicht, solange
  `hasSavedSession`. Test `tests/browser/test_chronik_neustart.py`.

- **Bug:** Effekt mit Rundenzahl („Schutz, 3 Runden") stand nach 🏁 Kampf
  beenden / Zurücksetzen / Kampf abräumen weiter am Spieler und lief im
  nächsten Kampf (auch am nächsten Abend) noch volle 3 Runden. Fix in
  `Game._do_reset`: Effekte mit Runden weg, ohne Ablauf (0) bleiben.
  Tests `tests/test_effekte_1412.py`.
- **Bug:** Ein gesunder Spieler sah seine Effekte am Handy nie: `kopfZustand`
  setzte „✓ Gesund" auch bei Effekten, und das Handy blendet die Zeile bei
  `kz-ok` ganz aus. Jetzt „✓ Gesund" nur ohne Effekte.
- `tests/browser/test_rundgang_1412c.py`: 3 Handys + TV; Talente vom Handy,
  Effekte + Countdown über 3 Runden („jetzt!"), Flüstern an zwei mit Benny,
  Beamer-Nachricht auf dem TV und wieder weg, 2-s-Zug-Uhr läuft ab während
  das Handy offline ist, Auto-Freigabe durch eine Runde. Kein JS-/Serverfehler.



## Namen in der Zug-Leiste (14.12.2026, Kalles Wahl aus Nachtlauf 1)

Ohne Versionssprung (Versions-PR zuletzt mergen).

- Bei mehreren gleichen Gegnern stand viermal „Wolkenpira…" in der Leiste –
  man sah nicht, welcher dran ist. Jetzt: Nummer als Messing-Marke an der
  Karte (`.zl-nr`, rot bei Gegnern, aktive größer), Name ohne Nummer.
  Gruppenkarte („×4") und eigene Karte am Handy ohne Marke.
- Zu lange Namen (`zlNamePasst` in `zugleiste.js`): erst nur der Rufname
  („Razgar von Jendrichingen" → „Razgar"), dann bis 70 % gestaucht
  (`.zl-nt`, scaleX + negativer Rand), erst danach „…". Breite per Canvas
  gemessen (`ZL_PLATZ`), kein Layout-Lesen beim Zeichnen.
- Test `tests/browser/test_zugleiste.py::test_nummer_als_marke_und_name_passt`.
  Mockup/Skript: Projektordner `screenshots/vorschlaege-2026-12-14/lauf1-namen-leiste/`.

## Nachtlauf 2 (14.12.2026): Heilen-Runde – „Verblutet" und Heiler wie auf der Karte

Ohne Versionssprung (kommt mit 2.0.68 aus PR #149).

- **Bug:** „🩸 Verblutet" blieb auf der Karte der Heilen-Runde stehen, wenn
  die Figur auf anderem Weg wach wurde (🩹 Heilung, Alle heilen, ⋯-Feld,
  Rast) – auch ganz ohne Wunden. Ebenso, wenn die K.O.-Probe erst nach dem
  Aufwecken eingetragen wurde („Nicht geschafft" bei einer wachen Figur).
  Fix: `Game._blutet_pruefen` nach jeder Aktion, `heil_ko` setzt es nur bei
  K.O.
- `heil_wurf` nimmt nur noch Heiler an, die die Karte anbietet (nicht der
  Patient selbst, nicht K.O./pausiert, nur Spieler).
- Tests: `tests/test_heilrunde_zufall.py` (60 × 250 Zufalls-Schritte der
  Heilen-Runde mit Treffern, Pausieren, Rast, ↶; Wunden, Verletzungen,
  Heiler, Verblutet müssen zusammenpassen) und
  `tests/browser/test_rundgang_1412b.py` (Heilen-Runde mit 3 Handys: K.O. +
  Verletzung, Handy offline beim Heilen, Spieler verlässt mitten drin,
  Rast + ↶, Server-Neustart in der Runde). Sonst keine Funde.

## Nachtlauf 1 (14.12.2026): Kampf beenden räumt Kampf-Zustände ab

Ohne Versionssprung, kommt mit 2.0.68 (PR #149).

- **Bug:** Verwundbar/Abgelenkt enden „am Ende des nächsten Zugs" – nach
  🏁 Kampf beenden (auch 🌙 Abend beenden) kommt keiner mehr. Sie standen
  samt Betäubt, Am Boden und Angeschlagen bis in den nächsten Kampf bzw. den
  nächsten Abend; dort hielt die Uhr beim ersten Zug für eine Probe aus dem
  alten Kampf an. Fix `Game._kampfzustaende_weg` in `end_combat`; Wunden,
  K.O. und Verletzungen bleiben. Test `tests/test_zustaende_1412.py`.
- CI: `timeout-minutes` 45 → 75 (`tests.yml`) – die Suite läuft inzwischen
  ~44 min, 45 brach grüne Läufe kurz vor Schluss ab (#149, #150).
- `tests/browser/test_rundgang_1412.py`: 2 Handys; Verwundbar läuft mit dem
  eigenen Zug ab (Am Boden nicht), Betäubt + Angeschlagen zugleich (Uhr
  wartet auf beides), Betäubt „nicht geschafft" beendet den Zug,
  Server-Neustart mit laufendem „bis Zugende", Kampf beenden + neuer Kampf.

## 2.0.67 (12.12.2026): Nachtlauf 1 – Verletzungen bleiben beim Bearbeiten des Charakters

- **Bug:** SL bearbeitet einen Charakter in der Bibliothek (Name, Wild Card,
  Talente) → `roster_upsert` übernahm nur eine feste Liste alter Felder
  (Bennies, Bogen, Notizen, Geld …); `verletzungen` fehlte darin. Die
  dauerhafte Verletzung blieb zwar an der Figur im Kampf, war aber am
  Charakter weg und fehlte nach Verlassen/Neu-Beitritt oder am nächsten
  Abend. Fix: alle Felder, die der Dialog nicht kennt, vom alten Stand
  übernehmen (kein Loch mehr für künftige Felder). Tests:
  `tests/test_heilrunde.py`, `tests/browser/test_rundgang_1212.py`.
- Rundgang ohne weitere Funde: Charakter löschen, den ein Handy gerade spielt
  (Figur bleibt, Handy läuft weiter); Gegner-Vorlage mit Bild löschen, deren
  Figuren im Kampf stehen; gespeicherten Kampf danach einsetzen; alle Knöpfe
  der vier Bibliothek-Reiter. Zufalls-Abläufe der Bibliotheks-Aktionen
  (60 × 150 Schritte inkl. ↶) ohne Fehler.

## Nachtlauf 3 (13.12.2026): Wunden passen zur Obergrenze, Bibliothek mitten im Abend

Ohne Versionssprung (kommt mit 2.0.67 aus PR #143).

- **Bug:** Wild Card mit 3 Wunden auf Statist umgestellt (⋯ Bearbeiten oder
  Charakterliste) → blieb mit 3 Wunden stehen, nicht K.O. – Statisten sind bei
  der 3. Wunde längst raus. Ebenso, wenn der SL „Statisten raus bei" strenger
  stellt. Fix `Game._wunden_einpassen` (gleiche Regel wie `set_status`: drüber
  = raus bei Auto-K.O., sonst nur begrenzt). Tests `tests/test_bibliothek_1312.py`.
- `tests/browser/test_rundgang_1312c.py`: 3 Handys; SL benennt Charakter um
  (Handy zeigt neuen Namen), löscht den Charakter eines verbundenen Handys
  (Neuladen bleibt drin), setzt Begegnung „ersetzen" bei offenem Angriff ein,
  Verstärkung + Begegnung mitten in der Runde. Kein JS-/Serverfehler.

## Nachtlauf 2 (13.12.2026): Leertaste in der Heilen-Runde

Ohne Versionssprung (kommt mit 2.0.67 aus PR #143).

- **Bug:** In der 🩹 Heilen-Runde steht ihr Panel an Stelle des Kampfs. Die
  SL-Tastenkürzel liefen trotzdem: Leertaste/Enter ohne aktiven Zug teilte
  still eine neue Kampfrunde aus (Handys bekamen Karten, einer war dran), der
  SL sah weiter nur die Heilen-Karten. Jetzt ruhen die Kampf-Tasten in der
  Heilen-Runde (ereignisse.js), und `new_round` beendet sie auf jedem Weg
  (game.py). Tests `test_neue_kampfrunde_beendet_heilrunde`,
  `test_heilrunde_leertaste_teilt_nicht_aus`.
- `tests/browser/test_rundgang_1312b.py`: Himmelskarte mit drei Handys –
  Orte umbenannt, in anderes Thema verschoben und gelöscht, während sie auf
  der Route liegen (keine Geister-Orte), Handy offline beim Weiterreisen,
  Schiff bis zum Wrack, Server-Neustart (Karte/Schiff verwerfen den
  gespeicherten Kampf nicht). Ohne Befund.

## Nachtlauf 1 (13.12.2026): Bennies beim Erholen, fremde Kennung in Anfragen

Ohne Versionssprung (kommt mit dem nächsten Release, 2.0.67 aus PR #143).

- **Bug:** Hausregel „ausgegebene Bennies gehen an den SL" griff nur bei der
  Münze und beim Wegstecken. Erholen per Benny (der häufigste Benny des
  Abends) zog direkt ab, der SL-Pool bekam nichts. `_do_recover` nimmt jetzt
  `_do_benny_adjust`.
- **Bug:** Status-Anfrage vom Handy mit eigener `id` im `detail` überschrieb
  beim Annehmen die Kennung der Figur → traf eine fremde Figur (z. B. Gegner
  K.O.). `_do_resolve_request` setzt die Kennung jetzt zuletzt.
- Tests `tests/test_bennies_1312.py`; Rundgang
  `tests/browser/test_rundgang_1312.py`: Benny über die Münze, Bennies per
  Nachricht an alle / geflüstert an zwei, leer ausgeben, Zug-Uhr läuft ab
  während das Handy offline ist, Countdown bis 0 + Kampfende, Bennies über
  Server-Neustart.

## Nachtlauf 3 (12.12.2026): Horde mit Gruppenkarte, Austeilen bei allen pausiert

Ohne Versionssprung (kommt mit 2.0.67 aus PR #143).

- **Bug:** Gruppenkarte an (gleiche Statisten teilen EINE Karte), „Ork 1"
  trägt sie. Ork 1 pausiert, entfernt oder neu gezogen → seine Karte kam auf
  den Ablagestapel, Ork 2–4 hielten sie weiter. Beim nächsten Mischen konnte
  sie ein Zweiter ziehen (z. B. zwei Joker im Spiel). Fix: `_karte_ablegen`
  gibt die Karte an die erste Kopie weiter; `redraw` nutzt es mit.
- **Bug:** alle pausiert, „Austeilen" → `activeId` fiel stumpf auf die
  erste Figur (pausiert, ohne Karte); nach „Alle zurück" + Freigeben war sie
  ohne Karte am Zug. Jetzt steht nur jemand MIT Karte im Gate, sonst keiner.
- `tests/test_gruppen_zufall.py`: Zufalls-Abläufe Gruppen/Gruppenkarte/
  Zonen (30 Seeds, `FZ_SEEDS=150` für mehr) – `test_zufallsablaeufe` schickte
  `group_delete`/`group_move` mit falschem Schlüssel, Gruppen wurden dort nie
  aufgelöst/bewegt. Neue Regel: keine Karte zugleich im Stapel und vor einer
  Figur. `tests/browser/test_rundgang_1212c.py`: Horde mit 2 Handys.

## Nachtlauf 2 (12.12.2026): Angriffe auf verschwundene Ziele

Ohne Versionssprung (kommt mit 2.0.67 aus PR #143).

- **Bug:** Spieler meldet ⚔ Angriff, der SL entfernt das Ziel (✕,
  „Ausgeschaltete weg") bevor er entscheidet → Anfrage blieb liegen, Handy
  zeigte „Angriff auf ? gemeldet – der Spielleiter entscheidet" und kein
  ⚔ Angreifen mehr, bis der SL sie von Hand wegtippte. Fix:
  `Game._anfragen_pruefen` nach jeder Aktion verwirft Anfragen, deren Figur
  oder Angriffsziel nicht mehr im Kampf ist.
- **Bug:** Zwei Spieler greifen denselben Gegner an, der erste schaltet ihn
  aus, der SL drückt beim zweiten „Treffer" → Meldung „⚔ Daneben". Jetzt
  „⚔ Treffer – X liegt schon am Boden".
- Tests: `tests/test_angriff_ziel_weg.py`, Rundgang
  `tests/browser/test_rundgang_1212b.py` (2 Handys über die echten Knöpfe,
  Ziel entfernt/Ausgeschaltete weg/Kampf abräumen, Gruppe auflösen während
  sie dran ist). Kein JS-/Serverfehler.

## 2.0.66 (11.12.2026): Nachtlauf 1 – Sicherungen zeigen, was drin ist; ↶ nach dem Zurückholen

- **Bug:** Sicherung zurückgeholt (🛟 oder ⤵ Import), danach ↶ für den letzten
  Kampfschritt → Charakterliste, Gegner-/Verbündeten-Vorlagen, Begegnungen
  (und Timer/Benny-Start) von VOR dem Einspielen kamen zurück und wurden
  gespeichert. Notizen, Kasse, Schiff, Karte, Protokolle blieben aber aus der
  Sicherung → halber, gemischter Stand. Fix: `Game.import_data` trägt die
  eingespielten Listen in alle Rückgängig-Stände ein (wie `_in_verlauf`); ↶
  nimmt nur noch den Kampfschritt zurück. Test in `tests/test_sicherung.py`.
- `tests/browser/test_rundgang_1112.py`: Sicherung mitten im Abend mit 2
  Handys im Kampf zurückholen, exportieren + importieren über das Menü, ↶;
  Kampf aus KI-Text einfügen und starten (verdeckter Gegner am Handy ohne
  Namen), Protokoll freigeben und am Handy lesen. Kein JS-/Serverfehler.
- **Sicherungen zeigen, was drin ist** (Vorschlag Lauf 1, Kalle „Ja ist gut"):
  `/api/sicherungen` liefert je Zip `inhalt` (Charakter-Namen, Notizen,
  Kämpfe, Protokolle, Fater – `sicherung.inhalt`, gecacht je Datei) und
  `abend`, dazu `jetzt` (gleiche Zählung vom jetzigen Stand). Der Dialog zeigt
  je Zeile Zeit + „vor 2 Std.", 🌙 „Abend beendet" (Merk-Datei
  `sicherungen/.abend-ende`, gesetzt von `/api/sicherungen/jetzt`) und Chips:
  rot „− 👤 Razgar / − 📝 3 Notizen" (ginge verloren), grün „+ …" oder
  „= wie jetzt". Erklärtext im Dialog weg. CSS-Präfix `sk-`, erbt die
  Schriftfarbe (heller und dunkler Dialog). Tests:
  `tests/test_sicherung.py`, `tests/browser/test_sicherungen_inhalt.py`
  (inkl. Kontrast in allen 7 Skins).

## Nachtlauf 3 (11.12.2026): Kampf-Knöpfe am 1366er-Laptop + Wunden-Rundgang

Ohne Versionssprung (kommt mit 2.0.66 aus PR #139).

- **Bug:** Nur Spieler ausgeteilt (noch keine Gegner) und ein vorbereiteter
  Kampf gespeichert → am 1366er-Laptop lag der Schnellstart („Enterkommando
  ▶ Starten ⚔") unter „↶ Zurück", „🏁 Kampf beenden" ragte aus dem Panel
  (feste, nicht umbrechende Knopfzeile). Jetzt steht der Schnellstart nur vor
  dem Austeilen und nach „Kampf beenden" (sl.js, `eng`); im laufenden Kampf
  über Bibliothek → Kämpfe. Test `test_kampfknoepfe_nur_spieler_am_laptop`.

- `tests/browser/test_rundgang_1112c.py`: Wegstecken-Frage offen, Handy
  offline, SL heilt → nach Neuladen keine Frage mehr; Wegstecken → K.O.;
  Kampf beenden, Heilen-Runde (K.O.-Probe, Verletzung, Heilen, Rast) während
  ein Handy offline ist, Schiff-Treffer + Himmelskarte-Reise mittendrin;
  danach alle Handy- und SL-Knöpfe durchgekrochen.
- `tests/test_heilen_zufall.py`: 40 × 120 zufällige Schritte (Treffer,
  Wegstecken, Erholen, Heilen-Runde, Pausieren, Entfernen, ↶). Wache gegen
  Würfe, Wunden außerhalb 0…Max und Stände, die nicht ans Handy gehen.

## 2.0.65 (10.12.2026): Nachtlauf 2 – Abwarten + Pausieren, Zufalls-Abläufe

Neu: `tests/test_zufallsablaeufe.py` spielt lange Zufallsfolgen GÜLTIGER
SL-Aktionen (echte IDs: Austeilen, Freigeben, Abwarten, Eingreifen,
Pausieren, Treffer, Heilen, Gruppen, Anfragen, Rückgängig …) und prüft nach
jedem Schritt Grundregeln: keine Karte doppelt, Aktiver existiert und hat
eine Karte (außer der SL tippt ihn von Hand an), Abwartende haben eine
Karte, Anfragen gehören zu Figuren, Stand ist JSON. Ergänzt den
Müll-Eingaben-Fuzz. 60.000 Schritte lokal, im Test 12 × 250.
- Fund: `_do_bench` nahm die Karte weg, ließ aber `held` stehen. Nach
  „Alle zurückholen" wartete die Figur ohne Karte, das Handy bot
  „Jetzt eingreifen!", und sie bekam einen Zug ohne Karte. Jetzt endet das
  Abwarten beim Pausieren; `_do_intervene` verlangt zusätzlich eine Karte
  (alte Sicherungen). Test: `tests/test_abwarten_pausiert.py`.
- Rundgang 7 Handys (5 Spieler + 2 Gäste) am 1366er-Laptop: Abwarten/
  Eingreifen vom Handy über den Rundenwechsel, Gast verlässt im eigenen Zug,
  13 Figuren in der Zug-Leiste – sauber
  (`tests/browser/test_rundgang_1012b.py`).

## Nachtlauf 2 (11.12.2026): Abwarten endet bei K.O. und Pausieren

Ohne Versionssprung (kommt mit dem nächsten Release, PR #137 zählt hoch).

- **Bug:** Wer beim Abwarten ausgeschaltet oder pausiert wurde, behielt
  „wartet ab". Am Handy stand weiter „Jetzt eingreifen! ⚡", und der Tipp gab
  der Figur einen Zug – am Boden bzw. pausiert ganz ohne Karte. Jetzt:
  Ausgeschaltet oder pausiert beendet das Abwarten (`_do_set_status`,
  `_do_bench`), und `intervene` verlangt Karte, Runde > 0, nicht K.O./pausiert
  (fängt auch alte Stände aus Sicherungen ab).
- Tests: `tests/test_zustaende_ablauf.py` (Server),
  `tests/browser/test_rundgang_1112b.py` (3 Handys warten ab → K.O., pausiert,
  offline + neu laden + betäubt eingreifen → Betäubt-Probe am Handy).

## Nachtlauf 3 (10.12.2026): Handys im Zufalls-Ablauf, Aufnahme beim Neustart

Ohne Versionssprung (kommt mit dem nächsten Release). Kein Bug gefunden.

- `tests/test_spieler_zufall.py`: die Zufalls-Abläufe aus Nachtlauf 2 jetzt
  MIT Handys – SL-Schritte gemischt mit allem, was ein Handy schickt (Zug
  beenden, Aufdecken, Bewegen, Abwarten/Eingreifen, Proben, Wegstecken,
  Anfragen, Erholen, Benny, Geld, Verlassen + Wiederbeitreten). Lokal
  120×400 Schritte sauber. Braucht `tests/test_zufallsablaeufe.py` (PR #137),
  bis dahin übersprungen.
- `tests/browser/test_aufnahme_neustart.py`: Server startet mitten in der
  Aufnahme neu → Browser nimmt in einer neuen Aufnahme weiter auf, alter Ton
  bleibt, Handys verbinden sich wieder. Hinweis: ein Neustart teilt den Abend
  so in zwei Aufnahmen (kein „Weiter" wie beim Neuladen) – bewusst gelassen.
- Ohne Test durchgesehen: Handy-Kriechen (3 Handys) in Angeschlagen/Wunden/
  Betäubt/Außer Gefecht/Gefesselt – keine JS-Fehler, nichts zu breit oder
  durchsichtig.

## 2.0.64 (10.12.2026): Nachtlauf 1 – Auftrag-Stand, Fater-Stein doppelt

Rundgang Geld/Kasse/Fater + Notizen/Truhe/Aufträge mit 3 Handys (Kriechen
über Geld/Notizen/Gruppe, ein Handy offline dazwischen, Neustart +
Fortsetzen): Stände nie im Minus, Fater-Zahl = Steine, kein JS-/Serverfehler.
Zwei Funde, beide Gleichzeitigkeit zweier Handys:
- `notizFertig` (spieler.js) schickte beim Bearbeiten die Felder vom
  ÖFFNEN mit, inkl. „Stand" (steht nicht im Formular, Knöpfe am Zettel).
  Tippte ein anderes Handy derweil „Angenommen", löschte das Speichern es.
  Jetzt kommt „Stand" frisch vom Eintrag.
- `geld_spieler`: war der angetippte Stein schon weg (anderes Handy schneller),
  nahm `steine_nehmen` still den neuesten. Jetzt `geld.steine_da` → nichts
  buchen (alles oder nichts).
- Tests: `test_gleicher_stein_zweimal_angetippt`,
  `test_auftrag_bearbeiten_behaelt_stand_vom_anderen_handy`.

## 2.0.63 (10.12.2026): Nachttest – Wegstecken-Frage nach dem Heilen

Rundgang auf das, was seit dem letzten Nachttest kam (Wegstecken, Karte
frei, Himmelskarte Fokus). Fund: das Wegstecken-Angebot (`c["wegstecken"]`)
überlebte „Alle heilen", Einzel-Heilen, Heilrunde und „Kampf beenden".
Das Handy fragte weiter; ein später Tipp rechnete vom Stand VOR dem Treffer
und gab dem frisch Geheilten Wunden zurück (+ Benny weg).
- `_wegstecken_anbieten` merkt sich den Stand NACH dem Treffer
  (`nach` = `_wunden_stand`: Wunden/angeschlagen/K.O. als Liste, übersteht
  JSON). `Game.apply` räumt nach jeder Aktion Angebote ab, deren Stand
  nicht mehr passt (`_wegstecken_pruefen`); `_do_wegstecken` prüft es
  nochmal. `_do_reset` (also auch Kampf beenden) räumt alle ab.
- Geprüft und sauber: Angebot übersteht Server-Neustart + Fortsetzen,
  Handy offline/neu laden während der Frage, zwei Handys zugleich;
  Himmelskarte mit Wiederbesuchen (A B A C A), 60+ Orten, langen
  Namen/HTML, alles verreist, aktueller Ort gelöscht (kein JS-Fehler,
  Zeichnen < 1 s).
- Tests: `tests/test_wegstecken.py` (Heilen/Kampfende/JSON + Zufalls-
  Eingaben), `test_wegstecken_frage_weg_nach_heilen`,
  `tests/browser/test_rundgang_1012.py`.

## 2.0.62 (09.12.2026): Himmelskarte aufgeräumt (Variante A „Fokus" + Reiseband aus C)

Kalle: mit 15 Orten sah die Karte „einfach nur seltsam" aus – alle Inseln
gleich groß, Nummern überall, Namen übereinander. Vorschläge A Fokus /
B Ausschnitt (zoomen + Mini-Übersicht) / C Etappe + Reiseband, gewählt **A + C**
(Bilder: Projekt-Ordner `screenshots/himmelskarte-neu-2026-12-09/`).

- `karte.js`: `karteStufe` teilt jeden Ort ein (jetzt / neu = letzte 3 /
  alt / ziel), Größe aus `KARTE_STUFE`. Alte Route dünn und blass, die letzten
  vier Abschnitte kräftig. Keine Halt-Nummern und kein Kompass mehr.
- `karteNamenSetzen`: Namen probieren unter/über/neben der Insel, der erste
  freie Platz gewinnt; Felsen und Luftschiff gelten als belegt. Findet ein
  alter Ort keinen Platz, bleibt er ohne Namen – das Reiseband zeigt ihn.
  Namen sind antippbar (Spieler).
- Reiseband (`karteBandHtml`): Medaillons aller Halte, `row-reverse`, damit
  es ohne Skript rechts beim neuesten beginnt.
- Kleine Inseln behalten eine Trefferfläche ≥ 44 px (Test bei 360 px).
- SL-Ziehen behält die Größe (`data-skala`).
- Nebenbei: `.handy-oben` – die „Du bist dran"-Leiste hatte 6 px Abstand zu
  den Reitern, durch den beim Scrollen der Inhalt durchschien. Jetzt ein
  Block (Reiter eckig, Leiste unten rund).
- Test: `test_karte_viele_orte_ruhig` (15 Orte, keine Überlappung, Band,
  Lücke 0).

## 2.0.61 (09.12.2026): Karte frei – Talente als Buchliste (Variante C)

Joker-/Talent-Hinweise lagen am Handy als Pillen UNTEN AUF der eigenen Karte
und deckten die Prachtkarte zu (Kalle). Jetzt `kartenPosten()` (tisch.js,
ersetzt `activeHints`): je Posten Zeichen, Name, knapper Wert, langer Satz
(Tooltip). `kartenListeHtml()` = Liste unter der Karte (`.karten-buch`, Name
in Kapitälchen, Punktlinie, Wert rechts; schmal per Container-Query kleiner).
Auch in „Mein Zug". SL-Zeile zeigt nur noch den Wert („Nahkampf ×2"), der
lange Satz lief am Handy aus der Initiative-Zeile. Kampfzonen am Handy:
Beschriftung einzeilig („Außer Reichweite" brach um), Spalte per `min-width`
(`--zb-breite`, Pergament breiter, < 360 px schmaler), Hinweis „→ hierher"
per Grid darunter. Test `tests/browser/test_karte_frei.py`.

## 2.0.60 (09.12.2026): Nach dem Update ist das Fenster wieder da

Kalle: „Aktualisieren aus der App schließt die App, startet aber nicht neu."
Log (2.0.44 → 2.0.59): neue App lief nach 12 s, aber kein SL verbunden – Edge
im App-Modus war Kind der App (vorher kein Edge offen) und wurde vom Updater
mit beendet; die neu gestartete App öffnet nach einem Update bewusst kein
Fenster (`SWI_NO_BROWSER`). Jetzt:
- `server/run.py` `fenster_falls_keins`: nach Update (`SWS_NACH_UPDATE`,
  `SWS_UPDATER_TAUSCHT` oder `update-stand.json` „fertig" < 3 min – für alte
  Updater bis 2.0.59) 8 s ab Serverstart warten, ob sich ein SL meldet, sonst
  App-Fenster öffnen.
- `aktualisieren.py` `zu_beenden`: Browser (msedge/chrome/…) samt Kindern
  werden nicht mehr mit beendet.
Update-Popup in der Mitte gibt es seit 2.0.16 (Variante A) – geprüft, kommt.

## 2.0.59 (09.12.2026): Extra-Prüfung Runde 2 – zwei SL-Fenster

Programm-Fenster + Browser-Tab (beide localhost = SL): das zweite zeigte bei
laufender Aufnahme „⚠ unterbrochen" + „● Weiter aufnehmen" → zwei Rekorder,
Stücke beider Fenster in derselben Aufnahme. Jetzt `aufnLaeuftWoanders`
(aufnahme.js): Server meldet `letztesStueck` (Spieluhr) < 25 s her, nicht
pausiert, und dieses Fenster hat nie aufgenommen (`sessionStorage.aufnHier`,
übersteht F5) → „Aufnahme läuft in einem anderen Fenster", Status alle 8 s neu.
Test `test_zweites_sl_fenster_bietet_kein_weiter_an`.

## 2.0.58 (09.12.2026): Extra-Prüfung – Uhr-Sprung, volle Platte, viele Bilder

Bereiche, die der Nachttest 09.12. als „noch ungeprüft" hinterließ:
- **Uhr-Sprung** (Windows-Zeitabgleich, CMOS-Uhr): `time.time()` sprang mit.
  Zurück → neue Meldungen „älter" als gesehene: Handy zeigte SL-Nachricht,
  Treffer, Mimi bis zu einer Stunde nicht. Vor → Zug-Uhr sofort abgelaufen,
  Aufnahme +1 h Ton. Neu `server/uhr.py` (Wanduhr beim Start + monotone
  Uhr); `game.now_ms` und `aufnahme.now_ms` nutzen sie. Handy: Merker aus der
  Zukunft (localStorage `lastSeenMsgTs`) → `uhrSprungAbfangen` in
  verbindung.js. Auto-Sicherung: Reihenfolge nach Dateizeit – nach
  Zurückstellen löschte das Aufräumen die FRISCHE sofort; `_als_neueste`
  setzt die Zeit hinter die letzte. Zeitzonen/Sommerzeit: nur Anzeige,
  Namen haben schon Zähler gegen Doppelte – unkritisch.
  Connex-Kapseln (`richtung.py`) stempeln ihre Rahmen jetzt auch mit der
  Spieluhr (`_spieluhr_s`), die Hallo-Runde schickt `seit` in Server-Zeit
  (`halloSeit`, + `App.clockOffset`) – sonst lagen Hallo-Fenster und
  Sprecher-Richtung nach einem Sprung neben dem Ton.
- **Platte voll**: `/api/upload` schrieb halbe Datei unter dem Inhalts-Hash
  → jeder spätere Upload desselben Bildes bekam das kaputte. Jetzt .tmp +
  Tausch, 507 „platte_voll" (Handy: „Festplatte am Laptop ist voll.").
  Aufnahme-Stück: halbes Stück wird abgeschnitten (Browser schickt es
  nochmal, sonst doppelt in der Datei). `_write_json`, Auto-Sicherung,
  Aufnahme-Meta: halbe .tmp weg; Speichern-Fehler einmal je Datei ins Log.
  Zurückholen ohne Vorher-Sicherung → 507 statt 500.
- **Viele Bilder** (600 × 400 KB): Sicherung 0,5 s / 240 MB, Aufräumen und
  Stand flott. Gefunden: Schiffsbild fehlte in der Sicherung; Bilder aus
  SL-Nachrichten galten als verwaist.
Tests: `tests/test_uhr_sprung.py`, `tests/test_platte_voll.py`.

## 2.0.57 (09.12.2026): Wunden wegstecken (Werktags-Vorschläge, A)

Kalle wählte aus A Wegstecken / B kleine Karte / C Bewegungs-Spur nur **A**
(Bilder `screenshots/vorschlaege-2026-12-09/`). C auch neu gezeichnet
abgelehnt („ganz weglassen"), B nicht gewählt.
- SWADE-Soak fehlte ganz (nur im Regel-Spickzettel). `apply_hit` merkt sich
  bei Spieler-Wild-Cards mit Benny `c["wegstecken"]` = Wunden dieses Treffers
  + Stand davor (Wunden, angeschlagen, K.O.). `_do_wegstecken` (Handy-Aktion,
  nur eigene Figur): Benny weg, `weg` Wunden ab, vom Stand VOR dem Treffer
  neu gerechnet – alle weg = nicht angeschlagen, K.O. durch den Treffer weg.
  Angebot verfällt bei `set_status` (SL-Korrektur), neuer Runde, Nein.
- Handy: Daumen „🩸 2 Wunden – wegstecken?" [Wegstecken][Nein] → „Konstitution
  – wie gut?" mit „✗ Nicht geschafft" + je Wunde ein Knopf (Kalle: nicht
  „Daneben"). Ergebnis als grüner Moment (`wegMoment`, art „weggesteckt").
  SL: Einblendung „Tessa steckt 2 Wunden weg".
- Angriffs-Fenster SL: „+1 😵+1🩸" las sich wie „1 +1" (Kalle) → „+1 ●",
  „+2 ●●"; „Erfolg" zeigt 🩸, wenn das Ziel schon angeschlagen ist.
- Tests: `tests/test_wegstecken.py`, `tests/browser/test_wegstecken_browser.py`.

## 2.0.56 (09.12.2026): Kampf-Leiste nach dem Freigeben

Fund im Werktags-Rundgang: In der Zug-Leiste (⚔ Kampf-Reiter) stand nach
„Freigeben" bis zum Aufdecken weiter „⏳ Du bist dran, gleich geht's los" –
`werDran` unterscheidet nicht, ob schon freigegeben ist. Die Leiste in den
anderen Reitern sagte richtig „▶ Du bist dran!". Jetzt beide gleich
(spieler.js, `obenLeiste`). Test `test_handy_leiste_freigegeben_sagt_du_bist_dran`.

## 2.0.55 (09.12.2026): Nachttest – Sicherungen gleichzeitig, böse Texte

Neue Bereiche (bisher nie geprüft):
- **Texte mit HTML/Anführungszeichen/`${…}`** in jedem Feld (Namen,
  Notizen + Steckbrief-Felder, Chronik-Markdown, Schiff, Geld-„wofür",
  Effekte, Gruppen, Countdown, Anfragen, Karte), dann SL + 2 Handys + TV
  komplett durchgeklickt: nichts läuft als HTML, keine JS-Fehler. Als Test
  behalten: `tests/browser/test_boese_texte.py`.
- **Langer Abend** (600 Runden, 13 Figuren, Effekte, Treffer): Kartenstapel
  bleibt 54, Stand wächst nicht unbegrenzt (Verlauf/Meldungen gedeckelt).
- **Gleichzeitiges aus Nebenfäden**: Bug – `sicherung.auto_sichern` lief
  stündlich im Nebenfaden, „🌙 Abend beenden"/Zurückholen/vor dem Update
  zugleich im Hauptfaden. Gleiche Minute → gleicher Name + gleiche `.tmp` →
  eine Sicherung weg, die andere `FileNotFoundError` (Zurückholen 500). Im
  Versuch 23 von 30 Mal. Jetzt `_SPERRE` (threading.Lock) um das Ganze.
  Test `test_zwei_sicherungen_gleichzeitig`.
- `/api/sicherung-jetzt` nahm den Stand ohne Kopie mit in den Nebenfaden –
  genau das, was die stündliche seit 05.11. per `deepcopy` vermeidet.
- `aufnahme._meta_schreiben` / `_profile_schreiben`: `.tmp` je Faden (genaue
  Mitschrift schreibt im Nebenfaden).

## 2.0.54 (08.12.2026): Chronik als Buch (Werktags-Vorschläge, C)

Kalle wählte aus A Erschöpfung / B Fater-Joker / C Chronik als Buch nur **C**
(Bilder `screenshots/vorschlaege-2026-12-08/`). Vorher: Liste „Abend 2: … ▸",
drei Tipps bis zum Text, Titel stand im Text noch einmal.
- `protokollLeseHtml` (protokoll.js): offener Abend = Kapitel-Karte
  (`buch-kap buch-offen`: „Kapitel II", Titel ohne „Abend 2:"-Vorsatz via
  `kapitelTitel`, Datum, Zierlinie, Initiale per `::first-letter`, Band am
  neuesten). Zu = Medaillon-Zeile mit erstem Satz (`kapitelAnfang`, holt dafür
  die Texte aller Abende). „Alles am Stück" wandert nach unten.
- CSS-Präfix `buch-` (NICHT `kb-` – das ist der Kampf-Baukasten). Farben aus den
  Skin-Variablen; Initiale/Band/Medaillon fest (Leder/Bronze), sieht in allen
  Skins gleich aus.
- Test: `tests/browser/test_chronik_buch.py`.

**Dazu Joker-Prachtkarte (gleiches Release):** Kalle: Joker „müssen hochwertiger
werden" → Varianten A Prachtkarte / B Fater / C Foil (`screenshots/joker-2026-12-08/`),
dann „alle alten im neuen Stil, mit Bild nicht ausgeblichen" → „Ja mit C, alle rein".
- `cards.js`: `jokerMotiv` (ohne Bild: Sterne, Strahlen, ferne Inseln,
  `jokerLuftschiff`, `jokerWolke`; mit Bild: Bild pur auf Schwarz), `jokerTitel`
  = Messing-Plakette (Cinzel), `jokerRahmen` = Messing + Filigran-Ecken + Stein,
  `jokerStern` malt nichts mehr, `jokerFoil` über jedem Stil (Lichtstreif,
  Regenbogen-Hauch, Funkeln; nur transform/opacity). `jokerDefs(uid, p, image)`:
  mit Bild Vignette statt Glow-Saum (`rand`) und schwarze Bande (`band`).
- `joker-archiv.js` → `joker-stile.js`, lädt im Spiel direkt nach cards.js
  (index.html, tv.html). Alle 10 Stile in `JOKER_STILE`. Fater-Stil war kurz
  drin, Kalle: „sieht nicht so gut aus … wieder raus" (Mockup-Code in
  `screenshots/joker-2026-12-08/mockup-skript/fater.js`). `JOKER_FARBEN` (eigene
  Farben je Stil) bleibt für künftige Stile.
- Neu `schwingen` (Lichtflügel außen, schlagen) und `astrolab` (Messingringe
  drehen hinter der Karte) – aus A/B/C (`screenshots/joker-neu-2026-12-08/`),
  C Sternbild nicht gewählt.
- **Aussieben + Überarbeiten** (Bilder `screenshots/joker-alt-2026-12-08/`,
  Mockup `mockup-skript/joker4.js`): Kalle behält **7 Stile**: Riss, Siegel,
  Glyphen, Orbit, Blitz, Schwingen, Astrolab. Ritual ging im Siegel auf,
  Zerrissen/Entladung/Splitter/Aura sind raus (Code gelöscht; gemerkte Auswahl
  filtert `setJokerAuswahl`).
  - Siegel: Messing-Runenkreis flach unter der Karte + 5 Kerzen (`kerze`,
    Flamme flackert per scale, Rauch steigt).
  - Blitz: alle 3,2 s Einschlag von oben in den Stein, Licht läuft beidseitig
    um den Rahmen (`stroke-dashoffset` auf pathLength 100), kurzes Knistern.
  - Glyphen: Design wie gehabt, oben in der Runenreihe getarnt „FCK AFD"
    (`GLYPHEN_OBEN`: ᚢ F < K ✱ A F Þ ᚢ – Kalles Wunsch, soll nicht auffallen;
    vorher las man dort zufällig „AFN…").
  - **Kontrast-Regel** (Kalle: „sieht ausgeblichen aus"): Aufblitzen nur als
    Randlicht (`randLichtDefs` → `rl`), nie flach `p.hot` über das Bild;
    Bodenlicht halb; dunkle `VIGNETTE`. Für künftige Stile beibehalten.
- `jokerAuswahlErweitern`: gemerkte Auswahl genau der alten vier = „alle"
  (sonst sähen Geräte, auf denen alles angehakt war, die neuen nie).
- Test: `tests/browser/test_joker_pracht.py`.

## 2.0.53 (08.12.2026): Extra-Prüfung – Update-Balken, unterbrochene Aufnahmen

Geprüft, was der Nachttest noch nicht angefasst hatte:
- **Updater-Ablauf** echt durchgespielt (`aktualisieren.main` gegen lokalen
  Server: normal, Zip ohne Unterordner, halber Download, HTML statt Zip, 404,
  schon neueste) – `data` bleibt immer, Fehler immer „Nichts kaputt".
  Bug: zeigte der Hinweis X und kam vor dem Klick noch Y dazu, holt der
  Updater Y – `update.js` wartete aber auf X und zeigte ewig „App ist kurz
  aus". Jetzt zählt auch `schritt=fertig` mit `version == neu`.
- **Aufnahme mit echtem Ton** (Chromium mit Ton-Datei als Mikro, echte
  Modelle, deutscher Satz): Pause/Teil 2, Neuladen, Server-Neustart. Bug:
  nach einem Neustart mitten in der Aufnahme blieb sie offen (`ende: null`)
  und bekam nie die genaue Mitschrift (die Warteliste lebt nur im Speicher).
  Jetzt `Aufnahmen.unterbrochene_abschliessen` + `Sprache.unterbrochene_nachholen`
  beim Serverstart.
- **Mehrere Verbindungen desselben Spielers** (2 Tabs, 30 gleichzeitig,
  fremdes Gerät mit geklauter ID, Flüstern, Tabs nacheinander zu): sauber.

## 2.0.52 (08.12.2026): Nachttest – kaputte Dateien in data/

Neue Bereiche (bisher nie geprüft): alle HTTP-Routen mit Zufalls-Eingaben
(SL und Handy, 9000 Anfragen) – sauber, kein 500. Dann jede Datei in `data/`
und im Aufnahme-Ordner mit Müll belegt (Nullbytes, leer, halbes JSON, kein
UTF-8, Liste/Zahl/null statt Objekt) und App gestartet + Abend durchgespielt.
- `_read_json` fing nur JSONDecodeError: kein UTF-8 (Strom weg mitten im
  Schreiben) → UnicodeDecodeError → App startete nicht mehr. Jetzt ValueError.
- `settings.json` als Liste/Zahl → AttributeError beim Start; `_lade_liste`
  behält nur Objekte (Zahl in roster.json legte jedes snapshot lahm).
- `einstellungen.json` (Mitschrift) mit `null`/Liste → `/api/aufnahme` und
  Aufnahme-Start 500. `_meta_lesen` nur Objekte, falsche Listen-Felder leer
  (sonst warf die ganze Aufnahme-Liste). Transkript ohne UTF-8 →
  `errors="replace"`. `update-stand.json` als Liste, `.letzter-stand` ohne
  UTF-8 (jede Auto-Sicherung scheiterte) ebenso abgefangen.
- Kaputte `session.json` war schon sauber (Fortsetzen startet leer).
- Tests: `tests/test_dateien_kaputt.py`. Rundgang `test_rundgang_0712.py` grün.

## 2.0.51 (07.12.2026): Nachttest-Extra – falsche Kennungen

Zweiter Lauf am 07.12. (Kalle wollte sofort noch einen), andere Bereiche als
nachts: Zufalls-Eingaben auf ALLE `_do_*`-Aktionen (Kampf, Gruppen, Heilen,
Countdown, Bibliothek), den Handy-Weg über `websocket_endpoint`, das
Einspielen von Sicherungen und die Kampf-Import-Vorschau. Nach jeder Aktion
`snapshot` als strenges JSON, alle 100 Aktionen Speichern + Fortsetzen.
- Gefunden: `roster_upsert` mit Liste als `id` legte den Eintrag so an; danach
  warf JEDES `snapshot` („unhashable") und auch `resume_session` – die App war
  für alle tot, bis roster.json von Hand repariert ist. Kommt nur von Hand
  gebaut, aber die Folge ist zu teuer. Jetzt prüft `_aktion_sauber` am Anfang
  von `Game.apply`: Kennungen (`id`, `combatantId` …) sind Texte, sonst wird
  die Aktion verworfen; `ids` nur Liste von Texten; `name`/`text`/`label`
  aus Zahlen werden Text, Listen/Objekte fallen weg (vorher `.strip()`-Fehler).
- `join` mit Zahl/Liste als `name`/`neuerCharakter` warf mitten im Beitritt.
- Sonst sauber: Handy-Weg, Sicherung-Einspielen, Kampf-Import.

## 2.0.50 (07.12.2026): Nachttest – robuster gegen kaputte Nachrichten

Zufalls-Eingaben (30 000 Stück) auf Geld/Schiff/Karte/👥 Notizen, SL und Handy:
Handy-Wege alle sauber. Gefunden nur am SL-Weg bzw. mit „Infinity" im JSON
(liest Python, schreibt kein Browser):
- `schiff.aendern`: Liste/Objekt als `feld` → „unhashable type" (Set-Suche);
  jetzt erst `isinstance(feld, str)`.
- `_ganz` in `schiff.py`/`geld.py`: `int(inf)` → OverflowError; wird abgefangen.
- Grundsätzlich: `websocket_endpoint` verwirft Nachrichten mit NaN/Infinity
  (`_endlich` in `server/app.py`). Viele `int()`-Prüfungen im Code fangen nur
  TypeError/ValueError – statt alle einzeln anzufassen, kommt so etwas gar
  nicht erst hinein. Im Spielstand gelandet hätte Starlette ungültiges JSON
  (`NaN`) an alle Geräte geschickt.
- Rundgang ganzer Abend als Test: `tests/browser/test_rundgang_0712.py`
  (Geld, Fater, Schiff, Karte, alle Reiter/Panels, Offline, Neuladen,
  Server-Neustart + Fortsetzen, Kampf beenden; prüft auch das Server-Log).


## 2.0.49 (06.12.2026): Himmelskarte mit Reiseroute (Variante A „Pergament")

Kalle: Reiseroute der Gruppe auf einer Karte, Orte zum Antippen; Orte dynamisch
hinzufügen. Varianten A Pergament / B Reise-Pfad / C Nachthimmel (Bilder in
project-files `screenshots/himmelskarte-2026-12-06/`), A gewählt.
- Ein Ort auf der Karte IST eine 👥 Gruppen-Notiz mit Thema „Orte" – die
  Karte (`server/karte.py`, `data/karte.json`) speichert nur Lage
  `{orte: {id: [x, y]}}` und Reihenfolge `route: [id, …]`. Notiz gelöscht =
  Insel und Halt verschwinden beim Zeichnen (nicht in den Daten).
- SL-Aktion `{"type": "karte", "op": reisen|zurueck|setzen|weg|neu}`. `neu`
  legt eine Orte-Notiz an (von „Spielleiter", gleicher Name = vorhandene) und
  reist hin. Neue Orte bekommen von selbst einen freien Platz neben dem letzten
  Halt (`freier_platz`), `setzen` ohne x/y ebenso. Kein Undo-Ziel, keine
  „erste Aktion" (dauerhaft wie das Schiff), mit Sicherung exportiert.
- Client `web/static/karte.js`: SVG-Karte (Inseln aus der Notiz-ID gewürfelt,
  immer gleich), Handy im Reiter „Gruppe" unter dem Schiff, Blatt mit Steckbrief
  (`karteBogenHtml`, Zurück-Geste über `data-zurueck`), SL-Schublade „Karte"
  mit Ziehen per Pointer-Events (erst beim Loslassen an den Server).
  CSS-Präfix `hm-` (`hk-` ist die Handy-Kopfleiste!). 🎛 Funktion `karte`.
- Tests: `tests/test_karte.py`, `tests/browser/test_karte_browser.py`.


## 2.0.48 (06.12.2026): Fater-Vitrine – jeder Stein mit Herkunft (Variante A „Glasvitrine")

Kalle: „Gesammelte Fater als leuchtende Steine mit Herkunft." Mockups A/B/C in
`screenshots/fater-vitrine-2026-12-06/` (Projektordner).

- **Server** (`server/geld.py`): Jeder Fater ist ein Stein `{id, herkunft, ts,
  von, weg, ton}`. Der Stand zählt weiter nur `fater`; die Steine liegen am
  Charakter (`faterSteine`) bzw. in der Kasse (`gruppenkasse.steine`). `steine()`
  bringt die Liste beim Lesen immer auf die Zahl im Stand – alte Stände holen
  die Herkunft aus den Fater-Buchungen im Verlauf. Herkunft = „Woher?" des SL
  beim Geben (App-eigene Texte wie „Vom Spielleiter" zählen nicht). Einlegen/
  Herausnehmen schiebt den Stein mit, der Weg wächst („Korgo → Kasse").
  Handy schickt `steine: [id]` mit; ohne Wahl geht der jüngste. `ton` = Aderfarbe,
  der Server vergibt sie reihum, damit Nachbarn verschieden glühen.
- **Handy** (`geld.js`): Vitrine statt Fater-Zeile (ab 1 Fater), je 3 Steine
  ein Regalboden unter Spotlicht, Messingschild mit Herkunft + Datum. Stein
  antippen → dunkles Blatt (Seit/Von/Weg, Bezahlen / In die Kasse bzw.
  Herausnehmen). `faterSvg(px, ton)` malt die Farbe fest ins SVG (kein filter
  über dem atmenden Rauch).
- Undo des SL lässt `faterSteine` stehen (wie `geld`).

## 2.0.47 (06.12.2026): Notizen-Themen Aufträge/Beute/Eigentum/Schiff + Truhe (Variante B + Brett aus C)

Kalle wollte Notizen-Kategorien Schiff, Aufträge, Beute und „unser Eigentum".
Varianten A/B/C (Bilder in project-files `screenshots/notizen-eigentum-2026-12-06/`),
gewählt B + Auftragsbrett aus C. Nicht gewählt: Beute+Eigentum als ein Reiter
„Besitz" mit „Wem gehört's?".
- `spieler.js`: `NOTIZ_THEMEN`/`NOTIZ_THEMA_SYMBOL`/`NOTIZ_STECKBRIEF` um
  Aufträge (Auftraggeber, Wo, Lohn; mit Haken), Beute (Wert, Wer hat's),
  Eigentum (Wert, Wo ist es), Schiff (frei). Neues Symbol `truhe` in `symbole.js`.
- Auftragsbrett (`auftragsBrettHtml`, CSS `ab-`): nur im Reiter Aufträge.
  Stand „Angenommen" = Feld `Stand` (wie Haltung kein Textfeld, Liste
  `NOTIZ_FELD_KNOPF`), „Erledigt" = normaler Haken `erledigt`.
- Beute → „In unser Eigentum" (`notiz-eigentum`): Thema wird Eigentum,
  „Wer hat's" wird „Wo ist es", eigene Beute wandert in die 👥 Notizen.
- `eigentum.js` (neu): Truhe „Unser Eigentum" im Gruppe-Reiter (Gruppenkasse →
  Geld-Reiter, Eigentum-Einträge = 👥 Notizen) und „Am Schiff" auf der
  Schiffkarte (👥 Notizen Thema Schiff, ＋ legt eine an). Keine eigene Liste am
  Server – ein Tipp springt in die Notizen.
- Server `_notiz_eintrag`: alte eigene Themen „⚓ Schiff", „📜 Auftrag" …
  werden zum festen Thema (`FESTE_THEMEN`), sonst zwei Reiter für dasselbe.
- Tests: `tests/browser/test_notizen_eigentum.py`, `tests/test_runde2.py`.
## 2.0.46 (06.12.2026): KI-Anleitung für Kämpfe kürzer und eindeutiger

Kalle: Prompt „Anleitung für die KI kopieren" (Bibliothek → Kämpfe → Aus Text
einfügen) kürzer und eindeutiger. `kampf_import.anleitung()` neu: Pflicht nur
KAMPF/GEGNER/ANZAHL, Zusatzfelder je eine eigene Zeile mit festen Werten
(`ZONE: Nahkampf | Nahbereich | …`, `VERDECKT: ja`), „kein Fett, kein
Codeblock", „Nichts erfinden". Vorher standen WILDCARD/PARADE/… mit „·" in
einer Zeile – KIs schrieben sie so zusammen. Leser unverändert (gnädig).
Szenen-Idee (Kacheln/Schublade/Abendplan) verworfen: Kämpfe vorbereiten reicht.

## 2.0.45 (06.12.2026): Markierte Gruppe deutlich (Variante A „Lapis-Plakette")

Kalle: markierte Gruppe muss deutlich erkennbar sein, beim Verschieben in einen
Bereich deutlicher, dass die Gruppe mitgeht. Varianten A/B/C (Bilder in
project-files `screenshots/gruppe-deutlich-2026-12-06/`), A gebaut.
- Gewählt = gefüllte Lapis-Plakette + Goldmünze mit Haken (`style.css`,
  `.zones-target .zone-token.ausgewaehlt`, mit `!important`, weil die
  dunklen SL-Skins spezifischer sind). Leere Kreise nur noch bei `:hover`.
- Ziehen (`sl.js`): `ziehGefolge(id, ziel)` sagt, wer beim Ablegen mitgeht –
  Auswahl; sonst bei Zone die ganze Gruppe (wie `group_move`), bei Gruppenfeld
  nur die Figur. Muss zur drop-Logik passen. Mitgehende bekommen `.geht-mit`
  (gestrichelte Lücke, Gruppenfarbe über `--gf`), Zonen-Bahn `.ablage-aktiv`
  mit `--mz` und Siegel `data-plus`. Vorher hatte die Zonen-Bahn beim Ziehen
  gar keine Markierung.
- Zieh-Bild: Fächer aus bis zu 3 Plaketten + Zahl, im Zonen-Panel erzeugt
  (dort gelten Schrift/Farben).
- Test: `test_gruppen_auswahl.py::test_gruppe_deutlich_markiert_und_gezogen`.

## 2.0.44 (05.12.2026): Deckende Menüs und lesbare Formulare

Kalle: ▾-Fenster „In den Kampf" in der Bibliothek fast durchsichtig, „Neuer
Gegner" ausgeblichen. Ursache beides aus 2.0.41 (dunkle Schiff-Palette in
`.schublade` und den Pergament-SL-Panels): `--flaeche` stand auf 5 %
Deckkraft – alles Schwebende malt sich mit `--flaeche`. Und Formulare sind
`.panel`-Kästen, im Pergament-Skin hell wie Papier, die Schrift aber hell aus
der dunklen Palette. Fix: `--flaeche` dort deckend (#2c190d), `.bib-pop` mit
Messingrand, `.panel` in dunklen Panels dunkel (Ende style.css).

Prüfung für überall (`tests/browser/test_deckend.py`, Helfer in `hilfe.py`):
`DURCHSICHTIG_JS` sucht schwebende Fenster mit Bedienelementen ohne deckenden
Hintergrund (auch als `kriechen(..., durchsicht_pruefen=True)` nach jedem
Klick, SL alle Schubladen + Handy). `KONTRAST_JS` meldet Schrift unter 3:1
gegen ihren Untergrund – alle Schubladen + alle „Neu"-Formulare, alle Skins.
Bilder: Projektordner `screenshots/durchsichtig-2026-12-05/`.

## 05.12.2026: Zonen und Nachricht als Leistenknöpfe (Bugfix, ohne Versionssprung)

Plan B3 sah Zonen und Nachricht auch als Knöpfe der Seitenleiste vor, 2.0.41
hatte sie in der linken Spalte gelassen – Kalle fand „Nachricht" nicht.
`STANDARD_ANORDNUNG` hat jetzt alles außer dem Kampf in der Leiste plus `v: 2`.
Gemerkte Anordnungen ohne `v: 2` (2.0.41–2.0.43) holen Zonen/Nachricht einmal
vorn in die Leiste; wer sie danach anheftet, behält das. Sonst fehlte kein
Panel gegenüber vor 2.0.41.

## 2.0.43 (05.12.2026): Mimi kommt öfter

Kalle: Stufe 0 (jeder zweite Abend ein Blick) zu selten, „eher jede Stunde
mal", Kurve sonst passend. `BESUCH_PRO_MIN` in `mimi.js` von
`[1/120, 1/70, 1/45, 1/25, 1/10]` auf `[1/60, 1/40, 1/28, 1/18, 1/8]`
(je Hinschau-Minute). Ruf-Chance, Lug-/Bleibezeiten unverändert.

Rufen am Handy: bisher nur 5× auf `.hk-name` – direkt daneben das Bild
(`label` mit Datei-Eingabe), Fehltipps öffneten die Fotomediathek. Jetzt zählt
auch die freie Kopfleiste; Bild, Münzen, Runde, Knöpfe sind ausgenommen.
Test: `test_mimi_ruf_freie_kopfleiste_nicht_bild`.

## 04.12.2026: Kapseln live – welche Connex-Kapsel hört was (ohne Versionssprung)

Kalle: „Kann ich beim SSL sehen, welche Kapsel grad was macht?" Am Gerät
nicht (nur das Logo), im SSL USB Control Panel nur Regler. Gewählt: B + C.
- Server: `Mithoerer` merkt sich je Kapsel den Pegel (RMS → −60…−15 dB auf
  0..1, Spitze mit Abklingen), `GET /api/aufnahme/kapseln` (nur Laptop),
  `None` ohne frische Werte (>1,5 s).
- Panel: während der Aufnahme mit laufender Sitzplatz-Erkennung das Connex
  von oben (`kapselRing`), lauteste Kapsel gold (ab 0,25). Kapsel 1 oben,
  im Uhrzeigersinn – welche Kapsel physisch wo sitzt, ist ungeprüft.
- Kopfleiste: dieselben vier Bögen klein in der Aufnahme-Pille.
- Farben wie die dunklen Schubladen (2.0.41): Messingrand, lauteste #f3d58c.
- Browser fragt alle 0,2 s; nur Attribute der Bögen ändern sich, kein
  Neuaufbau. Test: `tests/browser/test_kapseln_live.py`.

## 2.0.42 (05.12.2026): Kapsel-Ring und Hallo-Runde

Release-PR ohne eigenen Code: bündelt PR #110 (Kapsel-Ring) und #112
(Hallo-Runde). Version an den üblichen Stellen + RELEASE.md.

## 05.12.2026: Hallo-Runde vor der Aufnahme – Tischrunde (ohne Versionssprung)

Kalle 04.12.: vor der Aufnahme jeder max. ~7 s „Hallo", SL tippt die Person,
Uhr endet von selbst, abgehakt, nächster. Varianten A Namensreihe / B
Tischrunde / C Bühne (`/mnt/project-files/screenshots/hallo-kalibrierung-2026-12-04/`),
**B gewählt**. Baut auf der Vorstellungsrunde (23.11., feste Plätze) auf:

- `aufnahme.js` „🎙 Hallo-Runde": Draufsicht aufs Mikro, offene Namen als Chips
  darunter, wer fertig ist, sitzt mit ✓ rundherum. Name tippen → 7-s-Uhr
  (`Hallo.dauer`), endet selbst; nochmal tippen = sofort fertig, fertigen Platz
  tippen = nochmal. Mit Connex dreht ein Bogen am Mikro live zur Ecke, aus der
  gesprochen wird, und der Platz rückt dorthin (`GET /api/aufnahme/hallo`).
  Ohne Kapseln: Plätze gleichmäßig verteilt.
- Server: `stimme_ende` setzt `bis` + `winkel` am Ereignis (POST
  `/api/aufnahme/stimme` mit `ende`). `stimm_fenster`: Fenster endet an der Uhr
  (+0,5 s) statt nach 20 s/nächstem Namen. `richtung.winkel_aus`: grober
  Winkel aus den Kapsel-Pegeln (Kapsel 1 = oben, Uhrzeigersinn), nur Anzeige;
  `Mithoerer.neueste` hält die letzten ~15 s.
- Mitschrift: `fest_zuordnen(anker=…)` – die Richtungs-Merkmale aus dem
  Hallo-Fenster sind ab der ersten Runde die Ecke des Platzes (vorher fand ein
  Platz seine Ecke nur über die Stimme; ähnliche Stimmen zogen sich falsch).
- Ungeprüft am echten Connex: Kapsel-Reihenfolge/Winkel in der Draufsicht.
  Der Winkel ist nur Anzeige, die Zuordnung nutzt die Merkmale direkt.

## 2.0.41 (04.12.2026): SL-Seite aufgeräumt – Seitenleiste mit Schubladen, alles dunkel

Kalle: mit dem Schiff wurde die SL-Seite „immer unübersichtlicher und größer",
auch eingeklappt fraßen acht Panel-Leisten den Platz. Er wollte selbst Dinge
wegräumen können. Gezeigt: A Mappe mit Karteireitern, B Seitenleiste, C eigene
Seiten (Kampf/Reise/Vorbereitung), D Beitritt/Aufnahme als Kopf-Knöpfe
(Bilder `screenshots/sl-aufraeumen-2026-12-04/`). Gewählt: **B**, aber „nichts
darf den Kampf verdecken" und Schubladen „dunkel wie das Schiff"; dazu **K2**:
alle Panels der SL-Seite im dunklen Schiff-Look. D nicht gewählt.

- **Seitenleiste** (`sl.js`, `seitenleisteHtml`): Lederleiste links mit
  Messingknöpfen (Geld, Schiff, Bibliothek, Beitritt, Aufnahme, Chronik).
  Klick → **Schublade** an der Stelle der linken Spalte (`schubladeHtml`),
  Kampf & Initiative bleiben unverändert (erste Skizze lag als Overlay drüber –
  verworfen; Kampf zur Seite schieben quetschte die Namen – verworfen).
  Roter Punkt am Aufnahme-Knopf, solange aufgenommen wird.
- **Selbst aufräumen:** Panel-Überschrift auf die Leiste ziehen = ablegen;
  Knopf oder Schubladen-Kopf in eine Spalte ziehen bzw. 📌 = herausholen.
  Gespeichert in `panelAnordnung` als dritte Liste `leiste` (wird wie bisher
  zum Laptop gesichert). Alte Anordnungen ohne `leiste` werden einmal
  umgeräumt, sonst sähe wer schon sortiert hat alles wie vorher.
  Kampf & Initiative darf nie in die Leiste (`NIE_IN_LEISTE`).
- `PANEL_DA` sagt, ob ein Panel gerade da ist (🎛), ohne es zu bauen.
- **Dunkel (K2):** nur im Pergament-Skin (die anderen sind schon dunkel und
  behalten ihre Farben); Farb-Variablen werden in den Panels lokal auf eine
  dunkle Palette gesetzt, Gegner hell-rot, Verbündete grün.
- Test: `tests/browser/test_seitenleiste.py`.

## 04.12.2026: Lose ganz raus (ohne Versionssprung)

Kalle: „Hab Lose falsch verstanden, nimm Lose ganz raus." Währung jetzt nur
noch **Fater** (Sammelstück) + **Geld** in Stufen (Funken/Splitter/Dreher/
Schicksal, je 100).

- `server/geld.py`: `ARTEN` ohne `"los"`, kein `lose` im Stand, `posten`/
  `geht`/`buchen` ohne Los-Schlüssel. Aktionen mit `art: "los"` (altes Handy)
  buchen nichts.
- **Altdaten:** `geld.stand` lässt `lose` weg, `geld.verlauf` lässt Buchungen
  mit `art: "los"` weg – alte Spielstände, Sicherungen und Gruppenkasse laden
  ohne Fehler, die Lose sind dann einfach weg (Test
  `test_alte_lose_werden_still_verworfen`).
- `geld.js`: Los-Zeile in Börse/Kasse, Los-Blatt (Ablage, Raster, „anderer
  Wert"), SL-Art „Los", Los im Schatz-Moment/Verlauf entfernt. „＋ Beute
  verteilen" öffnet jetzt direkt Geld. CSS `.g-los*`, `.g-facher`,
  `.g-ablage`, `.g-anz`, `.gm-los` gelöscht.
- Logbuch-Prompt (`aufnahme.py`), Hilfe (`modi.js`), README ohne Lose.

## 2.0.40 (04.12.2026): Unser Schiff – Steampunk-Luftschiff

Kalle: „Unser Schiff" (am 04.12. gemerkt) noch mal, aber als AAA-Steampunk-
Luftschiff wie die Hindenburg, nicht als Segelschiff. Vorschläge A Prachtkarte,
B Bauplan, C Brücke (Bilder `screenshots/luftschiff-2026-12-04/`). Gewählt: **A**
mit den vier Teilen aus B; Traggas/Kohle/Handling raus („zu kompliziert").

- Server: `server/schiff.py` (prüfen/ändern), `game.schiff` in `data/schiff.json`,
  in Sicherung + Import, Bild zählt beim Aufräumen als benutzt. SL-Aktion
  `schiff` (werte / feld+plus / teil+zustand / bild) – wie Geld kein Undo-Ziel
  und keine „erste Aktion". 🎛-Schalter `schiff`.
- Felder nach Kalle: Name, Art, Robustheit + Panzer, Tempo, Proviant (Tage),
  Crew von voll, Lager groß/klein, Schaden. Wie viele Treffer das Schiff aushält,
  stellt der SL ein (`haelt`, 1–10); Schaden = haelt + 1 heißt Wrack (SWADE:
  Fahrzeuge haben Wunden, danach Wrack). „Trefferpunkte" und „Schaden" als EINE
  Leiste gelesen.
- Teile Hülle/Gondel/Antrieb/Steuer: heil / beschädigt / zerstört, als Marken
  1–4 direkt am gezeichneten Schiff.
- `web/static/schiff.js`: Zeppelin + Himmel als SVG (keine Bilddatei; ein
  eigenes Bild des SL ersetzt die Zeichnung). Risse/Rauch je Schaden, Antrieb
  raucht wenn nicht heil, Wrack kippt das Schiff. CSS-Präfix `ls-` (`sf-` war
  schon vom Beitritt-Panel belegt).
- Handy: Karte im Reiter „Gruppe" unter den Mitspielern, nur Ansehen, erst
  sichtbar, wenn das Schiff einen Namen hat. SL: Panel „Unser Schiff" (links
  nach Geld), Zahlen per −/+ oder getippt, Teil antippen → kleine Auswahl.
- D „Treffer-Moment“ (Kalle: „D übrigens auch gut“): steigt der Schaden, zeigt
  jedes Handy ~3 s das getroffene Schiff groß („Treffer!“/„Wrack!“, ohne Vibration – Haptik-Muster
  hatte Kalle früher abgewählt),
  antippen schließt. Merker ab dem ersten Stand, kein Wiederholen beim Neuladen.
- Test: `tests/test_schiff.py`, `tests/browser/test_schiff_browser.py`.

## 2.0.39 (04.12.2026): Einstellungen – Zurück-Knopf, Schrift-Markierung

Kalle nach 2.0.38: „Bei der Schrift-Einstellung muss das Dunkle so markiert
sein, was man ausgewählt hat. Und es fehlt der Zurück-Button."
- Das Einstellungen-Blatt (#spieler-menue) wird beim Neuzeichnen nicht
  erneuert → `applySchrift` setzt `.an` an den Knöpfen selbst (wie applySkin).
- Kopf des Blatts: `zurueckKnopf("einst-zu")` links statt ✕ rechts, Kopf
  `position: sticky` (das ✕ scrollte weg). Gewählte Stufe dunkleres Rot.
- Test `test_schrift_markierung_und_zurueck`.
- CI hing 45 min: `opentelemetry-api` 1.46.0 (am selben Tag erschienen) bricht
  FastAPIs Telemetrie (`get_logger()` TypeError) → jede Anfrage 500, Testserver
  „kam nicht hoch". requirements.txt deckelt `opentelemetry-api<1.46`.

## 04.12.2026: Kampf-Einstellungen nicht mehr verdeckt (ohne Versionssprung)

Bug (Kalle): ⋯ → „Kampf-Einstellungen" ließ das ⋯-Menü offen, es lag über
dem Fenster. Jetzt ist von ⋯-Menü, Kampf-Einstellungen und Treffer-/Heilungs-
Wahl immer nur eins offen (`ereignisse.js`, auch Taste Z). Test in
`test_bedienbarkeit_leiste.py`.

## 04.12.2026: Connex mit SSL-Treiber – Kapseln über ASIO gefunden (ohne Versionssprung)

Kalle (Mini-Jonsbo, SSL-Treiber 5.58): Panel „Connex erkannt", aber „4 Kapseln fehlen".
Am Gerät gemessen:

- Windows-Geräte (MME/DirectSound/WASAPI) heißen „Microphone (SSL Connex)" und
  haben mit SSLs Treiber nur **2 Kanäle**. Die Kapseln gibt es nur über ASIO,
  und das Gerät heißt dort **„SSL ASIO Driver 1"** (6 Kanäle, alle mit Ton,
  Kapseln 3–6 je etwas anders laut). `geraet_finden` suchte nur „connex" im
  Namen → fand es nie. Jetzt zählt auch ein ASIO-Gerät mit „ssl" im Namen.
- ASIO und die Browser-Aufnahme (WASAPI) laufen gleichzeitig – aber nur im
  selben Takt. Ein ASIO-Strom mit anderem Takt (48 k statt der 44,1 k, die
  Windows fuhr) warf WASAPI raus (`AUDCLNT_E_DEVICE_INVALIDATED`). Die App
  nimmt den Takt, den der Treiber meldet – nicht ändern.
- Erstes Öffnen nach einer Pause: PortAudios blockierendes Lesen bricht ab
  („Wait timed out"), der zweite Versuch geht. `kapseln_stumm` versucht es
  darum zweimal.
- Mithörer am echten Gerät: 30 Rahmen in 3 s, wie es sein soll.

## 2.0.38 (04.12.2026): Zustände mit Ablauf, Betäubt-Probe, Schrift am Handy

Werktags-Vorschläge 04.12. (Bilder `screenshots/vorschlaege-2026-12-04/`):
Kalle wählte **B** und **C**. **A Unser Schiff** gemerkt, nicht bauen – beim
nächsten Mal als Steampunk-Luftschiff (Zeppelin wie die Hindenburg) zeichnen,
das Segelschiff im Mockup „sieht komisch aus".

- B Zustände (`server/game.py`): `ZUSTAND_BIS_ZUGENDE` = Verwundbar,
  Abgelenkt. `_zustand_setzen` merkt in `status.bis[cond]` das Ziel in „Zügen
  der Figur" (`c.zuege`): +1, im gerade laufenden eigenen Zug +2 (der zählt
  nicht als „nächster"). `_zug_fertig` → `_zustaende_ablaufen` zählt hoch und
  räumt fällige weg. Abwarten zählt nicht als Zugende. Alte Sitzungen ohne
  `bis` behalten ihre Zustände (nichts Unbekanntes löschen).
- Betäubt: `betaeubt_probe` (Handy nur eigene + wenn dran, `app.py`).
  Geschafft = stunned weg + verwundbar bis Ende des nächsten Zugs; nicht
  geschafft = `_zug_fertig` (betäubt kann nichts tun). Uhr wartet wie bei
  Angeschlagen (`_probe_offen`). Handy: Daumen-Leiste mit Frage (vor allem
  anderen), SL: „✦ geschafft / ✗" in der Aktionsleiste.
- Chips: `zustandChip` (tisch.js) – Uhr-Ring + „bis Zugende" (am Handy-Kopf
  nur die Uhr), Stern bei Betäubt.
- C Schrift: `applySchrift` (start.js, läuft beim Laden), localStorage
  `schrift`, Klasse auf `<html>`; CSS-`zoom` auf `body.player #app` 1.15 /
  1.28 (nur #app: Dialoge/Blätter rechnen mit vh). Kopfleiste per Gegen-zoom normal groß (sonst nur „Te…"), `.handy-oben`/`.wrap`-Abstand dazu umgerechnet. Werte-Kacheln ohne
  Versalien, sonst brach „ROBUSTHEIT" um. ⚙-Blatt: Gruppe „Schrift".
- Tests: `tests/test_zustaende_ablauf.py`, `tests/browser/test_zustaende_schrift.py`
  (kein waagrechtes Scrollen bei „Sehr groß" auf 375 px in allen Reitern).

## 04.12.2026: Nachttest – Talente robuster (ohne Versionssprung)

Nachttest: Server-Tests, Browser-Tests und ein Durchspiel (SL + 3 Handys,
Nahkampf-Überzahl, Zug-Leiste nach Neuladen/Neustart, WLAN weg) grün. Dazu
alle Aktionen mit Müll-Werten beschossen: Nur `talente_setzen` war vom Handy
aus angreifbar (Objekt in der Liste → „unhashable", Speichern scheiterte
still). Jetzt zählen nur Texte; Test in `tests/test_stabilitaet.py`.
SL-Aktionen mit falschen Typen werfen noch (strip/iter), die schickt aber nur
der eigene Laptop – Fehler wird geloggt, Verbindung bleibt.

## 04.12.2026: Weniger rote Test-Mails (ohne Versionssprung)

Kalle bekam oft „Tests: All jobs have failed". Ursache: wacklige Browser-Tests
auf dem Windows-Runner, jedes Mal ein anderer (Klick-Timeout, Wartefrist,
Reihenfolge) – bei 670 Tests reicht ein Wackler für eine rote Mail. Dazu liefen
überholte PR-Zwischenstände 20 min weiter.

- `tests.yml`: `--reruns 2` (pytest-rerunfailures, in requirements-dev), echte
  Fehler bleiben rot; `-rR` zeigt Wiederholte im Log. `concurrency` bricht alte
  PR-Läufe beim neuen Commit ab (main nie). `timeout-minutes: 45`.
- `conftest.py`: abgelehnter WebSocket beim Server-Neustart ist kein JS-Fehler
  (machte `test_server_neustart_und_fortsetzen` zufällig rot).
- Lokal unverändert: ohne `--reruns` sieht man Wackler direkt.

## 2.0.37 (03.12.2026): Zug-Leiste + Aufdecken aufgewertet

Kalle: „Gibt es offizielle Apps, die so ähnlich sind? Lass dich inspirieren."
Gezeigt A Zug-Leiste (Shard/Foundry-Karussell), B Rampenlicht (D&D Beyond),
C Zustand am Handy (Foundry-SWADE-Panel) – Bilder im Projektordner
`screenshots/inspiration-2026-12-03/`. Kalle wählte **A** („solange sie nicht
stört, erst nach dem Austeilen, Übergang nicht starr").

- `web/static/zugleiste.js` (neu, nach tisch.js): `zugleisteSlHtml()` unter dem
  SL-Kopf, `zugleisteHandyHtml()` ersetzt am Handy im ⚔-Reiter die Dran-Zeile
  (nicht in „Mein Zug", nicht in anderen Reitern). Karten sind `data-rkey`-
  Knoten → `domAbgleichen` behält sie, Zugwechsel = Klassenwechsel + Verschieben
  der Spur per `transform` (weich). Glut fest auf `::after`, nur opacity.
- Erscheinen: `zugleisteBereit` merkt Kampf+Runde; nach Wechsel 2,4 s Pause
  (Austeilen), wartet zusätzlich auf `revealLockUntil`. Platz steht fest
  (SL: Reihe nur unsichtbar; Handy: vor dem eigenen Aufdecken der Text in
  gleicher Höhe 82 px) → nichts rückt. Handy zeigt nur tischweit aufgedeckte
  Karten in Reihenfolge, fremde verdeckte als Rückseiten hinten (verraten
  nichts). ⏳ Countdown: zweite Zeile in der Leiste (112 px).
- Aufdecken (Kalle: „alte Ideen aufwerten, soll nicht ruckeln"): alle 6 Stile
  an der eigenen Großkarte bekommen `revealPracht()` (app.js): Ring, Lichthof,
  16 Glutfunken, je Stil ein Akzent (Risse vor Zersplittern, Kompassrose,
  Funkenspur beim Wisch). Umdrehen mit Anheben/Nachschwingen (`prDrehen`,
  gleiche 1,7 s), Abziehen hebt an, Glutnebel zerfließt nach oben. Keine
  Vibration (Vibrationsmuster war abgewählt). Liste/Minis unverändert.
- Vorher/Nachher-Video: Projektordner `screenshots/aufdecken-2026-12-03/`.
- Tests: `tests/browser/test_zugleiste.py`; test_design/test_countdown auf die
  Leiste umgestellt.
- Kampfzonen-Ideen A–F (Bilder `screenshots/kampfzonen-2026-12-03/`): Kalle
  wählte **D Nahkampf-Paare**, F Bewegungs-Spur gemerkt (nicht bauen), A/B/E
  nicht. D: `nahkampfHtml()` in zones.js, Seiten `.nk-feind`/`.nk-freund` mit
  ⚔, Überzahl = Differenz der stehenden Figuren der ganzen Seite (die Zonen
  kennen keine Paare), max +4, Plakette `.nk-ueber` absolut (rückt nichts).
  Test `test_nahkampf_paare.py`.
- Handy: Bereich „Initiative-Reihenfolge“ steht jetzt unter den Kampfzonen
  (Kalle: die Leiste oben reicht). Gespeicherte Reihenfolgen werden einmal
  umgestellt (`localStorage handyBereicheZL`). test_mimi scrollt deshalb zur
  Reihenfolge statt fest 420 px.

## 03.12.2026: Durchleuchtung des installierten Ordners (ohne Versionssprung)

Kalles Ordner (Jonsbo, Desktop\SunderedSkies-App) angesehen: 2.0.35, 1,2 GB,
davon 938 MB Sprachmodelle (alle in Gebrauch), 174 MB `_internal`, 35 MB
Auto-Sicherungen. Zwei Fehler gefunden und behoben:

- **SL-Tab verband sich im Minutentakt neu** (Log 29.11.: 180× GETRENNT/
  VERBUNDEN gm, „Leitung tot"). Chrome lässt Timer in Hintergrund-Tabs nur
  einmal pro Minute laufen; der Heartbeat sah „60 s nichts gehört" und kappte
  eine gesunde Leitung. Jetzt zählt erst ein unbeantworteter Ping (>3 s offen,
  >9 s Stille) als tot. Beim Aufwecken des Handys wird sofort angeklopft und
  nach 3,2 s nachgesehen – eine im Schlaf gestorbene Leitung fällt so weiter
  schnell auf. TV-Ansicht gleich behandelt. Test: `tests/browser/test_herzschlag.py`.
- **Bilder lagen doppelt** in `data/uploads` (3 von 10, bis 2,8 MB), jede
  Auto-Sicherung packte sie mit. Upload-Name jetzt aus dem Inhalt (SHA-256),
  gleiches Bild = eine Datei. Alte Namen bleiben gültig.

## 02.12.2026: Connex-Anleitung mit Bildern (Variante B)

Kalle: „Da brauch ich in der App ne Anleitung für den SL." Vorgeschlagen A
(Schritte direkt in der Zeile) und B (Knopf → Fenster), Kalle wählte **B**.
Bilder: Projektordner `screenshots/connex-anleitung/`.

- Kapseln stumm/fehlen → in der Sitzplatz-Zeile nur „Connex einstellen"
  (statt Satz + „Erneut prüfen"). Fenster (`aufnSitzConnex`): drei gemalte
  Draufsichten (`connexBild`, SVG: − Logo +, gelber Ring = hier drücken),
  darunter „Richtig: grün, alle 8 s kurz gelb" mit blitzendem Punkt (nur
  opacity). „Erneut prüfen" im Fenster.
- Test: `tests/browser/test_connex_anleitung.py`.

## Logbuch-Prompt für Gemini (02.12.2026, ohne Versionssprung)

Kalle: „Der Prompt für das Logbuch muss auch in Gemini funktionieren, ich
glaube das nutzt der SL. Zuweisung stimmt zu Charakteren aus der App?"

- **Bug Sprecher-Zuordnung:** `sprecher_raten` erkannte Figuren auch an
  Füllwörtern im Namen. „Razgar von Jendrichingen" → jedes „von" gab einen
  Punkt für Razgar, der gesprächigste Spieler bekam seinen Namen. Jetzt ohne
  `_NIE`/`_TITEL` aus `namen.py`. Test `test_fuellwort_im_figurennamen_zaehlt_nicht`.
  Sonst passt die Kette: Vorstellungsrunde, Zug-Ereignisse und Prompt-Liste
  nehmen alle den Figurennamen aus der Initiative.
- **Prompt:** Auftrag noch einmal NACH dem Transkript (Google rät bei langem
  Text: Frage ans Ende). Zitiermarken `[cite: …]`, Code-Block, Tabellen
  verboten. Satz, dass „Korgo: …" der Spieler von Korgo ist. Weiter reiner
  Text, keine XML-Tags.
- **Einfügen:** `protokoll_saeubern` (game.py) nimmt Gemini-Zitiermarken und
  ```-Zäune raus, sonst kein Titel aus „# …"; Anzeige filtert alte genauso.
- **Dialog:** zusätzlich „📋 Kopieren & Gemini öffnen" (gemini.google.com/app).
  Hinweis: Gratis-Gemini hat laut Google nur ~32k Token Kontext, ein ganzer
  Abend ist mehr → Gemini mit Abo oder AI Studio, sonst geht Mitte verloren.

## 02.12.2026: Sitzplatz-Erkennung meldete „bereit" bei stummen Kapseln

Abend 27.11. am SL-Laptop mit Connex aufgenommen, Auswertung hatte keine
Richtung. Zwei Fehler gefunden:

- **Anleitung falsch:** „Logo 5 s halten" allein schaltet Immersive nicht ein.
  Laut SSL-Handbuch erst ins Setup (− und + ~1 s halten, bis das Logo
  pulsiert), dann Logo 5 s halten → gelb. Steht jetzt so im Panel, in der
  Anleitung und im Hilfe-Text (`modi.js`). Bleibt im Mikro gespeichert.
- **„4 Kapseln erkannt" war gelogen:** Windows' USB-Treiber meldet die Kanäle
  3–6 immer, bei Immersive aus kommen dort nur Nullen. `richtung.kapseln_stumm`
  hört beim Prüfen 0,5 s hinein; nur Nullen → „4 Kapseln stumm" + Immersive-
  Hinweis statt „bereit". Lässt sich das Gerät nicht öffnen: nichts behaupten.
  `log.txt`: „RICHTUNG hört mit … - Kapseln stumm (Immersive aus?)".
- Ungeprüft: ob Windows' Treiber bei Immersive AN Ton auf 3–6 liefert (SSL-
  Handbuch: Kanäle 3–6 nur mit ASIO-Treiber). Zeigt die Zeile nach dem
  Einschalten weiter „stumm" → „⬇ SSL-Treiber".

## Rundgang 01.12.2026: zwei Fehler am Handy

SL + 3 Handys (320/390 px) einmal komplett durchgeklickt: Beitritt, Kampf,
Treffer, Angeschlagen, Angriff melden, Abwarten, Kampf beenden, Heilen-Runde,
Beute, Geld, Post, Notizen, Gruppe, Einstellungen, Aufnahme. Gefixt:

- Platz-Zeile am Handy sagte „du kommst als Nächstes" auch, wenn man seinen
  Zug schon hatte oder abwartet → jetzt „du warst schon dran" bzw.
  „du wartest ab" (`sl.js`, Reihenfolge-Panel).
- Nach dem Neuladen kam der letzte Treffer bzw. die letzte Heilung noch einmal
  groß: Der erste Stand kommt vor dem Beitritt, ohne die Meldungen an mich -
  der Merker stand auf 0. Merker jetzt ab `serverNow` beim Laden
  (`render.js`, auch für Mimi). Test: `tests/browser/test_rundgang_1201.py`.
- SL-Meldung nach „Beute verteilen" an mehrere: „Je 25 Dreher an 3 gegeben"
  statt „25 Dreher gegeben" (las sich wie 25 insgesamt).
- Volle Grün-/Rot-Knöpfe (`button.good`/`.bad`) erbten `--text`: in der hellen
  Farbe Dunkelbraun auf Dunkelgrün, „Zug bestätigen ✓" kaum lesbar. Jetzt
  helle Schrift (Ghost-Varianten ausgenommen).

## Überblick 30.09.2026 – was heute alles passiert ist (1.4 → 1.5.6)

Für den anderen PC / Mitentwickler: ein Tag mit vielen kleinen Releases.
Details stehen in den einzelnen Abschnitten darunter.

- **Verteilen & Updaten:** Repo ist öffentlich (mit Fanprojekt-Hinweisen,
  `main` geschützt – nur Stefan pusht). Jede Version ist ein GitHub-Release mit
  `SunderedSkies-App.zip`. Im Paket liegt **`Aktualisieren.exe`**: holt das
  neueste Release, ersetzt die App, behält `data/`, mit Ladebalken; aktualisiert
  sich beim nächsten App-Start auch selbst (1.4.1–1.4.2, 1.5.1).
- **Stabilität:** kein stilles Wiederbeitreten fremder Geräte („Probe
  Schnell"-Gast), offene Tabs laden sich nach einem Update selbst neu,
  „☰ Mehr" nicht mehr abgeschnitten, eigene Rückfragen statt
  Browser-Dialogen (die der Browser sperren kann) (1.4.3–1.4.5).
- **Karten:** eigene gemalte Illustration (Himmelsinseln) als
  Standard-Rückseite; der SL kann ein eigenes Bild oder schlichtes Grün
  wählen (1.4.6, 1.4.8). **Neu in 1.5.5/1.5.6:** jeder Spieler wählt die
  Rückseite seiner Karten selbst – Standard, Profil (Charakterbild) oder
  eigenes Bild; ohne Wahl automatisch Profil (falls Bild da), sonst Standard.
- **TV:** deckt Spielerkarten erst nach dem Aufdecken auf und passt immer auf
  einen Bildschirm, nie Scrollen (1.4, 1.4.7).
- **Kämpfe vorbereiten** (1.5): Gegner aus der Bibliothek + Charaktere mit
  Startzone, Notiz; später mit einem Klick einspielen.
- **Mimi** (die Katze): rote Tigerkatze mit Umhang, läuft in 2D auf einer
  Bodenlinie, lässt sich versorgen (Futter/Trinken/Spielen/Streicheln),
  Schabernack dosiert und nur optisch – sie löst nie etwas aus (1.5.2, 1.5.3).
- **Handy-Adresse** kürzer: `http://pnp.local:8000` (1.5.4).

## 2.0.36 (29.11.2026): Gruppen auswählen ohne Klick-Marathon

Kalle: „Wenn der SL eine Gruppe auswählen will, ist's zu viel Geklicke, da immer
die Karte aufgeht. Strg halten ist umständlich. Ziehen in die Gruppe muss
deutlicher aussehen." Vorschläge A Haken / B Lasso / C Pinsel
(`screenshots/gruppen-auswahl/`), gewählt **A + B**, „hochwertiger, AAA".

- **Haken-Kreis** an jeder Figur im Zonen-Board (nur SL, `zones.js` `.t-haken`):
  beim Drüberfahren sichtbar. Klick darauf wählt, Karte bleibt zu. Ist etwas
  gewählt (`.zones-target.waehlt`), wählt JEDER Klick auf eine Figur (Fotoalbum-
  Prinzip), bis ✕/Esc. Umgeschaltet wird beim Loslassen (`pointerup` in
  `ereignisse.js`), damit Ziehen der Gewählten weiter geht. Treffer-/Heil-Modus
  hat Vorrang. Strg-Klick geht weiter.
- **Lasso** (`sl.js`, nur Maus): auf freier Stelle im Board drücken und Rahmen
  ziehen, Figuren mit Mitte im Rahmen kommen DAZU (nicht ersetzen).
- **Auswahl-Leiste** (`tisch.js` `auswahlLeisteHtml`): Lederplatte mit
  Messinglinie, Zahl als Lapis-Siegel; je Gruppe ein Knopf (`auswahl-zu` →
  `group_assign_many`), ＋ Neue Gruppe, Bewegen (`set_zone_many`), ✕.
  Auswahlfarbe jetzt Lapis `#2f63c4` statt Signalblau.
- **Ziehen deutlicher**: `body.figur-zieht` macht die Gruppenfelder zu großen
  Plaketten; das Feld unter der Maus füllt sich mit seiner Gruppenfarbe
  (`--gf` an `.grpN`) und trägt ein Siegel `＋N` (`data-plus`); wer schon in
  der Gruppe ist, leuchtet mit (`data-grp` am Token). Bei mehreren hängt ein
  Stapel mit Zahl am Zeiger (`setDragImage`).
- Test: `tests/browser/test_gruppen_auswahl.py` (Bilder mit `SWI_GRUPPEN_BILDER`).
  Ziehen dort per DragEvents - Playwrights Maus-Ziehen kommt kopflos nicht an.

## 2.0.35 (29.11.2026): Countdown am Handy in eigener Zeile

Testabend mit SL + 5 Handys auf einem zweiten Server (Port 8001, eigener
Datenordner) – lief fehlerfrei. Aufgefallen: am 320-px-Handy stand neben
„Ein Gegner ist dran" nur „Schiff bri… · noch 1". Kalle wählte aus drei
Varianten C: mit Countdown bekommt die Dran-Leiste eine zweite Zeile nur für
die Pille (`.dran-leiste.mit-cd`, feste 64 px, damit bei Zugwechseln nichts
rückt). Erste Zeile jetzt in `.dl-zeile` (sonst stand die Sanduhr allein
über dem Text). „Du bist dran, sobald der Spielleiter freigibt" →
„Du bist dran, gleich geht's los" (passte nicht, auch ohne Countdown).

## 2.0.34 (29.11.2026): Mimi gemalt, versteckt, mit Vertrauen

Kalle: Mimi „richtig hochwertig", aber als sehr verstecktes Gimmick für SL
und Spieler; Faxen, Hunger, fordernd, wirft was um und macht es rückgängig,
unberechenbar wie eine Katze. Dazu: sie muss Vertrauen aufbauen – anfangs
sehr selten und kurz, über 20–40 Abende immer öfter. Vorschläge mit Bildern
in `screenshots/mimi-2026-11-29/` (Projektordner); Kalle wählte Aussehen A.

- **Neue Zeichnung** (`catSVG(pose)` in mimi.js): Verläufe statt Umriss,
  Streifen, Samtumhang mit Goldsaum, Bodenschatten im SVG (kein CSS-`filter`
  mehr). Drei echte Posen: steh (Laufen/Springen), sitz, schlaf (eingerollt).
  Blinzeln, Ohrzucken, Atmen nur über opacity/transform.
- **Bewegung nur per transform** (`translate3d`), vorher `left/top` mit
  Übergang. Boden = Oberkante der festen Leiste unten (Handy: „Karte
  aufdecken"), sonst stand sie dahinter.
- **Kein Schalter mehr** (SL-⚙ „Mimi" und `#mimi-toggle` weg). Vertrauen pro
  Gerät in `localStorage["mimi"]`: `{v, tag, heute, weg}`. Stufen ab 0/10/30/
  60/100. Besuche nur, wenn jemand aufs Gerät schaut (Tipp/Scroll in den
  letzten 90 s). Zahlen oben in mimi.js (BESUCH_PRO_MIN, LUGT_MS, BLEIBT_MS,
  RUF_CHANCE, TAGES_GRENZE=10/Abend) – ausgelegt auf Kalles Runde: ein Abend
  alle zwei Wochen, ~4 h (19:30–0:30; der „Tag" wechselt darum erst um 6 Uhr).
  Stufe 1 nach 2–3 Abenden, Stufe 4 frühestens nach 10, eher 20–30.
  Wer früher `mimi-on` hatte, startet bei 30.
- **Finden:** lugt vom Rand (scheu nur halb, manchmal vorher Pfotenspur);
  antippen = erwischt (+2), sonst huscht sie weg. 5× schnell auf den eigenen
  Namen (Handy) / das Logo (SL) ruft sie – kommt nur mit RUF_CHANCE, dann
  10 min Pause. Lange drücken schickt sie für heute weg.
- **Versorgen:** Wunsch erfüllt +3, sonst +1 (manchmal schnuppert sie nur und
  dreht ab), Streicheln +1 (ab dem 3. Mal in 30 s ggf. Tatze „Fttt!").
  Unerfüllter Wunsch: nach 45 s läuft sie fordernd zur Mitte („MIAU!"), nach
  2 min geht sie beleidigt (−1). Stufenaufstieg: langsames Blinzeln + ♥.
- **Faxen nach Stufe:** ab 1 Pfote/Schlafen/Wünsche, ab 2 Wolle/Putzen, ab 3
  Karte runterwerfen, Knopf anstupsen, Zeilen tauschen, auf der Reihenfolge
  schlafen, Zoomies, Maus-Geschenk; ab 4 Licht aus, Farbe tauschen (Laptop),
  SL-Mimi **wandert** zu einem Spieler (Nachricht `~wandert~`, kein Toast).
  Fiebert mit: `mimiEreignis("joker"|"treffer")` aus tisch.js.
- **Bedürfnisse** (Kalle): Futter/Trinken/Spielen in `M.b`. Pro Abend will sie
  jedes etwa einmal, manches nur jeden zweiten Abend (erst Echtzeit, dann 1–2 h
  gebaut – beides „zu lang"/zu oft). Neuer Abend würfelt je Bedürfnis: 75 %
  halb leer (wünscht es sich, unter 55 %), 25 % satt. Danach sinkt es nur
  langsam in Hinschau-Minuten (0,07–0,1 %/min). Im Menü Goldring = Füllstand.
- **Pissig** (15 % beim Erwischen, ab Stufe 1): Ohren angelegt, faucht, will
  nichts. 3–6 min in Ruhe lassen → +2 und Blinzeln; dreimal nerven → −1, geht.
- **Weitere Faxen** (Kalle: „alles davon + mehr"): Finger jagen (Tipp auf
  leere Fläche), Nachtkatze (23–5 Uhr große Pupillen, aktiver), Fater-Geschenk
  (Stufe 4, nimmt ihn wieder mit – echter Fater nur nach Absprache, siehe
  `recherche/mimi-ideen.md` im Projektordner), Benny-Münze klauen und
  zurückbringen, Kätzchen (ab 8 Abenden auf Stufe 4), Jahrestag-Hütchen,
  Vermisst dich (21 Tage nicht erwischt → eine Stufe scheuer), Tatze von außen,
  sitzt auf der Kopfleiste, niesen, Kratzspuren, Zeile schief schubsen,
  Ätherfunken jagen.
- **Feinschliff „wie die Katze in Stray"** (Kalle, nur das Niveau, eigenes
  Design): Posen weich überblendet, Kopf schief legen, dich anschauen
  (Pupillen), langsames Blinzeln, nach dem Schlafen strecken, vor dem Sprung
  ducken, Staub bei der Landung, beim Laufen Schwanz hoch und Kopfnicken.
- **Lore** (Kalle): Mimi ist die Katze aus der alten Runde – Köpfchen, „weiß
  immer, wie der Hase läuft". Darum hoppelt selten ein Hase vorbei; Mimi jagt
  ihn nicht, schaut nach und blinzelt wissend.
- Release-Notiz verrät bewusst nichts („Etwas schleicht herum").
- Testen: `_lab_mimi.html` (Posen, Stufen, Streiche) oder in der Konsole
  `mimiBesuchJetzt()`, `mimiVertrauen(100)`, `mimiStreich("zoomies")`.
  Browser-Tests: `tests/browser/test_mimi.py`.

## 2.0.34 (29.11.2026): Seitenhiebe – frech, selten, nie im Logbuch

Kalle wollte aus der Aufnahme vom 27.11. „ITler am Montag“-Sprüche für die
Runde (Maultaschen-Kritik vor dem Start, alle reden gleichzeitig, Rüstung auf
die Parade gerechnet …). Neue Datei `web/static/sprueche.js`, alles in Listen
(`SPRUECHE`), damit Sprüche ohne Programmieren dazukommen.

- **Abend starten:** etwa jedes 3. Mal eine Zusatzzeile im Fenster
  („Maultaschen-Kritik bitte jetzt …“) und ein frecher Toast statt „Viel Spaß“.
- **Einwählen am Handy:** Spruch zur eigenen Figur (Korgo, Naxor, Razgar,
  Flix, Svarnok; Schlüssel = erstes Wort des Namens, klein). Höchstens 1× am Tag je Gerät.
- **SL-Laptop:** selten ein sanfter Hieb – nur zur App-Bedienung, erzählen kann er.
- **Falscher Browser (Android):** jeder Browser seinen eigenen Caveman-Text mit
  Grund und Ausweg (Chrome, Samsung Internet oder Firefox). iPhone bleibt in Ruhe.
- **Logbuch: nie.** Kalle: „das Logbuch ist hoch und heilig“ – witzig ja, fies nein.
- Nachtrag (Kalle, 29.11.): Figuren-Sprüche ausgebaut – Korgo (Wildling),
  Naxor (Elb), Flix (Wildling-Chamäleon, leuchtet wild bei Angst), Svarnok
  (Elb, Spitzname „Mohnke“), Razgar (Drakin). Kalle nahm alle Vorschläge.
  Offen: später evtl. Audio.
- Tests: `tests/browser/test_sprueche.py` (`window.spruchZufall = () => 0` erzwingt den Spruch).

## 2.0.34 (29.11.2026): Zug-Uhr 10 s statt 6 s

- Kalle: 6 s im Kampf zu kurz → Standard `TIMER_STANDARD = 10` in
  `server/game.py`. SL stellt weiter frei ein.
- Gespeicherte alte 6 (war nur der Standard) wird einmalig auf 10 gehoben,
  auch in einer alten Sitzung; `settings.json` merkt sich das mit
  `timerStandard: 10`, eine danach bewusst gewählte 6 bleibt. Tests:
  `tests/test_timer_standard.py`.
- Probekampf zum Üben (alle Handys, zählt nicht): erst Vorschläge mit Bildern.

## 2.0.33 (29.11.2026): DAU-Test

Kalle: „wir gehen mal von den DAUs aus … mach damit mal n test". Durchgespielt
(SL + Handys 320–412 px): Doppeltipps (Beitreten, Bezahlen, Kasse von zwei
Handys gleichzeitig, Notiz hinzu, Weiter/Freigeben), gleicher Name zweimal,
leerer Name, HTML/Emoji im Namen, Server weg und wieder da, WLAN weg beim
Notiz-Schreiben, Neuladen mitten im Bearbeiten, Zurück-Geste bei offenem
Geld-Blatt, riesige Notiz. Hielt fast alles. Gefunden + behoben:
- **Bogen/Steckbrief-Entwurf weg nach Neuladen:** Android wirft Tabs im
  Hintergrund aus dem Speicher; zurück aus WhatsApp lud die Seite neu, das
  Getippte war weg. Jetzt `entwuerfeSichern()` (gruppe.js) beim Verstecken in
  den sessionStorage, beim Laden einmal zurück – nur zum selben `playerId`.
  Notizen speicherte `notizenSichern()` schon vorher beim Verstecken.
- **Notizen zu früh voll:** `MAX_NOTIZEN` 8000 → 50 000 Zeichen,
  `MAX_NOTIZ_EINTRAEGE` 200 → 400 (je eigene Liste und Gruppe; Client
  `NOTIZ_PLATZ`/`NOTIZ_MAX` gleich). Mit Steckbrief-Feldern war die Gruppe
  nach ein paar Abenden voll.
- Beitritt „belegt": zwei kurze Sätze statt vier.
- Test: `tests/browser/test_dau.py`.
- Browser-Hinweis (Kalle wählte B + C, Bilder in
  `screenshots/browser-hinweis-2026-11-29/` im Projektordner), `als-app.js`:
  Am Android bleibt die Adressleiste ohne HTTPS in JEDEM Browser, auch Chrome;
  nur die Fullscreen-API (geht über http) nimmt sie weg.
  - C: ⚙-Schalter „Vollbild" + Knopf in der Android-Anleitung
    (`vollbildSetzen`, localStorage `vollbild`). Der Browser verlangt einen
    Tipp; nach App-Wechsel geht es beim nächsten Tipp von selbst wieder rein.
    Nur Android (iPhone kann Seiten-Vollbild nicht).
  - B: `falscherBrowser()` (DuckDuckGo, WebView `; wv)`, Instagram/FB/GSA …)
    → Kasten auf der Beitrittsseite, „In Chrome öffnen" (intent://) +
    „Adresse kopieren" (execCommand, clipboard-API gibt es ohne HTTPS nicht).

## 2.0.32 (28.11.2026): Prüfung 2.0.28–2.0.31 im echten Ablauf

Kalle: „nochmal alles auf Hochwertigkeit prüfen, und ob geänderte Dinge
wirklich funktionieren, so wie der Steckbrief" (der Steckbrief-Bug aus 2.0.30
rutschte durch, weil nur der Weg ohne Neustart getestet war). Durchgespielt:
SL + 3 Handys (320/390/412 px), Neustart mit offenem „Fortsetzen?", Verwerfen,
zweiter Neustart, Update von 2.0.27 und 2.0.30 mit alten Münzen/Notizen bei
offenen Handys (laden selbst neu, Geld richtig zerlegt). Gefunden + behoben:
- **Bild vor dem Fortsetzen verloren:** `set_image` stand in `app.py` hinter
  der Sperre – „Bild wählen" im Steckbrief kurz nach dem Start ging still
  verloren (gleiche Art wie der Steckbrief-Bug). Jetzt vor der Sperre;
  `resume_session` übernimmt auch `image` vom Charakter.
- **Steckbrief-Entwurf weg beim Fortsetzen:** Fortsetzen lädt die Figuren mit
  anderen IDs, `App.gruppeId` fand nichts mehr, Seite zu, Text weg. Jetzt
  wird die Seite über den Charakter (`App.gruppeChar`) wiedergefunden.
- **Zurück beim Bearbeiten:** „‹ Zurück" im Steckbrief war Abbrechen, die
  Geste beim Bearbeiten von Notiz/Bogen verließ die App. Jetzt speichert
  Zurück (Knopf/Geste; `data-zurueck` auf „Fertig"/„Speichern"), „Abbrechen"
  verwirft. Steckbrief schickt nur, wenn sich etwas geändert hat.
- **Geld-Brief:** mehrere Posten kurz nacheinander ersetzten sich – man las nur
  den letzten. Jetzt wächst der offene Brief (`geldBriefMoment`).
- Optik: Schatz-Moment ohne „Ein Fater" über „+1 Fater"; SL-Geldzeile ohne
  „0 Fater", Zahl vor Symbol wie bei den Stufen, kein „0 Funken" neben Fater;
  „Noch kein Steckbrief." bei fremden leeren; Notiz-Themenleiste: Linie nicht
  mehr durch den Goldrahmen.
- Test: `tests/browser/test_pruefung_1128.py`.

## 2.0.31 (28.11.2026): Geld in getrennten Stufen, Wechseln, Geld-Moment

Kalle: „Splitter werden nicht automatisch zu Funken etc. Man hat das dann
einfach, aber man kann es so umrechnen." Und: am Handy eine schöne Nachricht,
wenn man etwas bekommt, beim Ausgeben dezenter. Vorschläge mit Bildern in
`screenshots/geld-moment-2026-11-28/`, Kalle nahm die Empfehlung.
- `server/geld.py`: Stand je Stufe (`funken`, `splitter`, `dreher`,
  `schicksal`) statt eines Funken-Betrags unter `muenzen`. Alte Stände werden
  beim Lesen einmal zerlegt (`zerlegen`), so wie sie angezeigt wurden; ein
  altes Handy mit `art: "muenzen"` bucht Funken. Neue Aktion
  `was: "wechseln"` (`von`, `nach`, `anzahl` = Anzahl der GRÖSSEREN Stufe,
  `konto: "gruppe"` für die Kasse), eine Verlaufszeile `art: "wechsel"`.
  Fater und Lose wechselt man nicht.
- Handy (`geld.js`): unter jeder Stufe „hast N"; reicht sie nicht, bietet das
  Blatt den kleinsten passenden Wechsel an (W-A, Blatt bleibt offen). Oben
  „Bezahlen | ⇄ Wechseln" bzw. „⇄ Wechseln" unter der Geld-Zeile öffnet die
  Wechselstube (W-B: Gebe ⇄ Bekomme, Stepper zählt die größere Stufe).
- Geld-Moment (`geldMomentPruefen`, aus `render()`): erkennt neue Zeilen im
  Verlauf (Börse + Kasse; beim ersten Stand nichts). Vom SL bekommen: Brief
  oben (M-A), bei Fater/Los Schatz-Moment (M-B, über `momentZeigen`). Eigenes
  Bezahlen/Einlegen/Wechseln und SL-Abziehen: leise Leiste unten (X-1); der
  Toast am Handy entfällt dafür. Nur transform/opacity animiert.

## 2.0.30 (28.11.2026): Steckbrief und Bogen speichern wieder

Kalle: „konnte den Steckbrief nicht ausfüllen und speichern“, bei einem
anderen Spieler auch den Bogen nicht. Ursache: Solange beim SL nach dem
App-Start „Fortsetzen?“ offen war, verwarf der Server alle Spieler-Aktionen
außer Notizen und Geld – auch `sheet_update`, `steckbrief_setzen`,
`talents_update`, `set_figur_rueckseite`. Das Handy zeigte trotzdem
„Gespeichert“, das nächste Update brachte den leeren Stand zurück.
- Diese vier gehen jetzt vor der Sperre durch (`server/app.py`). Sie sind
  kein Spielzug, verwerfen die gespeicherte Sitzung nicht (`save_session`
  wartet ohnehin) und landen am Roster-Charakter.
- `resume_session` übernimmt Bogen, Rückseite, Talente, Glück vom Charakter
  auf die geladenen Figuren – sonst überschriebe der alte Stand aus der Datei
  das gerade Gespeicherte.
- Browser-Test `tests/browser/test_steckbrief_speichern.py` (Neustart →
  Steckbrief + Bogen vor dem Fortsetzen → Fortsetzen → beides noch da).

## 2.0.30 (28.11.2026, PR #87): Protokoll-Prompt für echte Tischaufnahmen

Kalle: „Prompt so bearbeiten, dass es tatsächlich Sinn macht – das Mikro
versteht in der Runde nicht alles." Geprüft an 40 min vom echten Abend
27.11. (Teil 2, ab 0:40): Essen/Arbeit-Gespräche, „Drogis eins" statt
Gegnername, englische Fetzen, Erkenner-Schleifen („so ein langer" 40×).

- `baue_prompt`: Abschnitt „ZUM TRANSKRIPT – SO LESEN": roter Faden zuerst,
  Hörfehler über Klang + Zusammenhang auf Namen der Listen zurückführen,
  SL-Beschreibungen am verlässlichsten, Unklares weglassen statt erfinden,
  wörtliche Rede nur bei klaren Sätzen, Sprecher nur als Hinweis, Geld der
  Runde (Funken … Fater, Lose).
- Namensliste im Prompt (`namen.prompt_begriffe`): eigene SL-Liste + alles,
  was die App kennt (Figuren, Gegner-Vorlagen, Bögen, letzte Protokolle) +
  Namen aus Notizen/Steckbriefen. Vorher nur die SL-Liste. Prompt geht nur an
  den SL, Gegner-Vorlagen dürfen also rein.
- `text_sauber`: auch wiederholte Wendungen (2–5 Wörter, ≥3×) einmal.
- Aufnahme-Panel: Sprecherzahl hieß „6 am Tisch" (SL mitgezählt) – Kalle
  las das als 6 Spieler. Jetzt „5 Spieler + SL". Der SL stellt sich in der
  Vorstellungsrunde schon selbst vor (erster Knopf „Spielleiter").
- Probe: `/mnt/project-files/protokoll-prompt-2026-11-28/`.

## 2.0.29 (28.11.2026, PR #85): Sprecher am echten Abend – Sortier-Fix + neue Stimm-Modelle

Kalle wollte wissen, welches Modell die Stimmen am besten erkennt. Gemessen am
echten Abend 27.11. (Teil 1 44 min mit Vorstellungsrunde, Teil 2 2 h 15, mono,
keine Connex-Richtung), 10 Stimm-Modelle von sherpa-onnx. Prüfstellen: die
Vorstellungsrunde + ~30 Stellen, deren Sprecher aus dem Inhalt eindeutig ist.
Ergebnis und Skripte: Projekt-Ordner `recherche/sprecher-2026-11-28/`.

- **Bug:** `sortieren()` machte am echten Abend mit JEDEM Modell alles zu einer
  Person (größte Eigenwert-Lücke immer vor der zweiten). Fix: normierte
  Laplace-Matrix, und „eine Person" nur, wenn die Fenster sich im Mittel
  ähneln (`SORT_EINER` 0,25; echt: eine Person 0,31–0,48, alle 0,11–0,18).
- **Frei sortiert** (ohne Richtung): jetzt das Paar ERes2Net-VoxCeleb +
  CAM++-VoxCeleb, Abdrücke aneinandergehängt (`paar_abdruecke`). Teil 1: 6
  Sprecher, 96 % je Person; Teil 2: wieder 6. ERes2Net large (bisher), TitaNet
  fanden 2–3. Die beiden sind zusammen 55 MB statt 111 MB und ~4x schneller.
  ERes2Net large wird beim nächsten Laden gelöscht (`ALTE_MODELLE`).
- **Feste Plätze:** haben sich heute alle vorgestellt, ERes2Net-VoxCeleb allein
  mit abgezogenem Mittel (88 % gegen 67 % TitaNet). Sonst (gespeicherte
  Stimmen, oder Sitzplatz-Erkennung) weiter TitaNet - gespeicherte Stimmen sind
  TitaNet, gleich lang wie ERes2Net (192), dürfen nicht gemischt werden.
- WeSpeaker (r34, r293, CAM++) unbrauchbar (<45 %).
- Offen: Prüfstellen für Razgar/Flix/Korgo nur 2–6 s je Person → grob.

## 2.0.28 (28.11.2026): Aufnahme in Teilen, Geld in Stufen (PR #83)

Im selben Release: Notiz-Steckbriefe (PR #84) und Zurück/👥 Gruppe (PR #82), Abschnitte darunter.

**Aufnahme in Teilen.** Kalle: eine Tondatei je Abend wird zu groß (zum
Hochladen), „unterbrechen und fortsetzen, zählt als ein Abend, aber mehrere
Dateien". Varianten (`screenshots/aufnahme-teile/`): A Pause = neuer Teil,
B zusätzlich automatisch – gewählt **B mit 24 MB**.
- Browser (`aufnahme.js`): ein MediaRecorder je Teil (jeder Teil ist für sich
  abspielbar, der Datei-Kopf steht nur am Anfang). ⏸ stoppt den Rekorder,
  ▶ „Weiter mit Teil n" startet einen neuen. Ab `AUFN_TEIL_MAX` (24 MB) neuer
  Rekorder ZUERST, dann alten stoppen – kein Wort fehlt. Stücke tragen `?teil=n`.
- Server (`aufnahme.py`): `meta.teile` [{e, ab}] (Endung, Stelle im Ton),
  Dateien `name.webm`, `name.t2.webm` … (Punkt, weil `…-2` schon die zweite
  Aufnahme derselben Minute ist). Erstes Stück mit nächster Nummer legt den
  Teil an. `audio_pfade()` für Genau (`ton_laden` legt Teile hintereinander –
  das ist genau der Ton ohne Pausen, `ton_ms` passt also weiter), Live liest
  Teil für Teil mit (`teile_lesen` in `sprache.py`). Liste: ⬇ Teil n mit Dauer,
  Download `?teil=n`. Alte Aufnahmen ohne `teile` bleiben lesbar.
- „Weiter aufnehmen" nach Neuladen: `start {weiter: true}` hängt einen Teil
  an denselben Abend (Lücke = Pause) – vorher entstanden zwei Aufnahmen.
- Prompt: nur das Logbuch ab Titelzeile, kein Vorspann („Die erste
  Sprachdatei ist verarbeitet …" kam bei Kalle vor).
- Tests: `tests/test_aufnahme.py` (Teile, Neuladen, ton_laden),
  `tests/browser/test_aufnahme_pause.py` (Pause = 2 Teile, voller Teil, Neuladen).

**Geld in Stufen.** Kalle: 100 Funken = 1 Splitter, 100 Splitter = 1 Dreher,
100 Dreher = 1 Schicksal, 100 Schicksal = 1 Fater; Fater und Lose bleiben
sammelbar; Lose „für alles mögliche, nur ein Teil-Chance eines Werts".
Varianten (`screenshots/waehrung-stufen/`): A jede Stufe eine Zeile, B ein
Betrag – gewählt **B**; alte Münzen = Funken, Lose auch auf Stufen.
- Ein Betrag in Funken unter dem alten Schlüssel `muenzen` – kein Umbau der
  Spielstände. Anzeige zerlegt (`geldZerlegen`), Bezahlen: Stufe wählen +
  Zahl, Wechselgeld von selbst. `MAX_FUNKEN` 10^13 (1.000 Schicksal am Stück).
- Lose: Schlüssel `"1000"` (Fater, wie bisher) oder `"10@dreher"`; Aktion
  mit `stufe`. Schein zeigt die Münze der Stufe. Fater/Lose nie umgerechnet.
- Je Stufe eigene Münze (`stufeSvg`): Funken glühend/Stern, Splitter
  Kristall, Dreher Bronze/Raute, Schicksal Silber/Auge. „Münzen umbenennen"
  ist weg (`muenzName` im Server noch, ungenutzt).
- Tests: `tests/test_geld.py`, `tests/browser/test_geld_browser.py`.

## 2.0.28 (28.11.2026, PR #84): Notizen als Einträge, Orte/Leute als Steckbrief

Kalle: Notizen (v. a. „Alle") unübersichtlich – mehrere Zeilen schreiben,
einen Eintrag bearbeiten, ein Eintrag je Sache statt vieler Einzelzeilen; Orte
als feste Kategorie (Exportschlager, was wir dort tun können …). Vorschläge
mit Bildern im Projektordner `screenshots/notizen-2026-11-28/` (A freie
Einträge, B Steckbriefe, C Inhaltsverzeichnis). **Gewählt: B + C**, dazu
eigene Felder („kann man da dynamisch Sachen hinzufügen?").

- **Karten statt Zeilen** (`spieler.js` `notizZeileHtml`): erste Zeile =
  Titel, zugeklappt Titel + eine Zeile, Tipp klappt auf, ✎ bearbeitet.
  Nur Titel = Tipp bearbeitet gleich (wie bisher). Haken nur bei „Offen",
  Sonstiges und schon Erledigten (einen Ort hakt niemand ab).
- **Steckbriefe** (`NOTIZ_STECKBRIEF`): Orte = Exportschlager, Was wir dort
  tun können, Leute, Infos (= Text); Leute = Wer ist das?, Wo, Haltung
  (Freund/Neutral/Feind), Infos. **＋ Feld** für eigene, schon benutzte
  Feldnamen des Themas kommen als „＋ Name"-Vorschlag. Leere Felder werden
  nicht gespeichert, feste stehen beim Bearbeiten trotzdem da. Namen anderer
  Einträge in Feldern („Leute: Vela") sind antippbar und springen hin.
- Orte/Leute-Reiter: **＋ Ort / ＋ Person** statt Eingabefeld, „Für alle" vorgewählt.
- **„Alle" = Inhaltsverzeichnis**: Kachel je Thema (feste immer) + 5 zuletzt
  geänderte. „Gruppe" nach Thema unterteilt.
- **Eingabefeld: Enter = neue Zeile** (vorher anlegen), angelegt wird mit ↑
  oder Strg+Enter.
- Server: Eintrag bekommt `felder` [[Name, Wert]] (max. 12, Name 30, Wert 500,
  `_notiz_felder`) und `geaendert`; Platz zählt Felder mit (`_notiz_groesse`).
  Handy schickt eigene Einträge in Server-Reihenfolge (`notizNormal`), sonst
  hing die lokale Fassung im JSON-Vergleich fest.
- Tests: `tests/browser/test_notizen_steckbrief.py`, `test_notiz_steckbrief_felder`.

## 2.0.28 (28.11.2026, PR #82): Zurück am Handy & Reiter 👥 Gruppe

Ein Kumpel fand am Handy aus geöffneten Fenstern nicht heraus (kleines
„Schließen" zwischen A−/A+, Zurück-Geste verließ die App). Dazu wollte Kalle
einen Reiter, in dem man die Mitspieler mit Bild und Infos sieht – aber ohne
Werte und Geld („sonst zu transparent"). Kalle wählte nach Bildern (Ordner
`screenshots/mitspieler-2026-11-28/` im Projekt): Z-A, Reiter ganz rechts,
der hochwertige Look aus Runde 2 (Runde 1 war ihm „zu billo").

- **Zurück links oben (Z-A):** Chronik, „Was bisher geschah" und Regeln sind
  am Handy ganze Seiten mit großem „‹ Zurück" (`zurueckKnopf()` in
  `zurueck.js`), Kopfzeile bleibt beim Lesen oben. Bild groß/QR-Code und
  Foto vom Papierbogen ebenso. ✕ der Blätter (Einstellungen, Geld) 44 px.
  ⚙/📜 oben rechts verschwinden, solange so eine Seite offen ist.
- **Zurück-Geste:** Jeder Schließen-Knopf trägt `data-zurueck`. Ist einer
  sichtbar, legt `zurueck.js` einen Verlaufseintrag an; die Geste nimmt ihn
  und drückt den obersten Knopf. Selbst geschlossen → Eintrag wird wieder
  entfernt. Prüfung als Microtask, nicht per requestAnimationFrame (ruht in
  verdeckten Fenstern – eine schnelle Geste verließ sonst die App).
- **👥 Gruppe** (`gruppe.js`): Karten mit Goldrahmen, ohne Bild ein Wappen
  mit Anfangsbuchstaben, eigener Charakter mit Siegel „Ich" zuletzt.
  Antippen = ganze Seite mit großem Bild, Volk, „In einem Satz", Aussehen,
  Geschichte. Den eigenen Steckbrief füllt jeder dort selbst aus (Server:
  `steckbrief_setzen`, nur eigener, Längen gedeckelt, kein Undo-Ziel; hängt
  am Roster-Charakter).
- **Weg:** Mitspieler-Bögen mit Werten unten im 📜 Bogen und der
  „Charakterbogen"-Knopf im Figuren-Fenster am Handy (SL sieht weiter alles).
- **Bug:** „Regeln nachschlagen" im Einstellungen-Blatt öffnete die Regeln
  *hinter* dem Blatt. `regelnOeffnen()` klappt das Blatt zu.
- Tests: `tests/browser/test_zurueck.py`, `test_komplett.py`
  (Steckbrief nur eigener).

## 2.0.27 (26.11.2026): Tiefenprüfung – ganzer Abend durchgespielt

Kalle: „Komplett von A bis Z auf die Nieren prüfen … komplett durchspielen."
Gemacht: Server-Zufallstest (~24.000 Aktionen mit Prüfung von Karten,
Wunden, Bennies, Countdown nach jedem Schritt, auch über Speichern/Fortsetzen),
ein ganzer Abend mit SL + 5 Handys (neu: `tests/browser/test_spielabend.py`),
Chaos-Klicks auf SL + 5 Handys (5 × 400 zufällige Klicks), dazu die ganze
Suite. Gefunden und behoben:

- **Countdown/Effekte vor dem ersten Austeilen** zählten beim Austeilen
  schon eins runter (`_deal`: erst ab Runde 2).
- **Heilen-Runde:** Wurde ein K.O. zuerst geheilt, verschwand die
  K.O.-Probe samt Verletzungswurf. Jetzt merkt sich der Eintrag `warKo`.
- **Kampf-Reiter:** `kampfNr` fing nach „Neu" statt „Fortsetzen" wieder
  bei 1 an – Handys mit gemerkter „1" sprangen nicht auf ⚔ Kampf. Jetzt
  Sekunden-Zeitstempel (eindeutig über Abende).
- **Aufdecken mit Nebel/Scherben** an der eigenen großen Karte machte die
  Handy-Seite ~210 px breiter (seitwärts wischbar). `playReveal` setzt
  solange `html.nebel-laeuft` (overflow-x: clip).
- Test-Helfer `tisch.handy()` wartete nicht auf die echte Beitritts-Antwort
  (myPlayerId null passte auf Gegner) – Tests, die gleich neu luden, waren
  wackelig.

Nachträge von Kalle im selben PR:
- **V3 Abwarten bleibt** über den Rundenwechsel (SWADE): `_deal` sammelt bei
  neuer Runde die Karte Abwartender nicht ein, sie bleiben `held`; der
  Erste der neuen Runde ist ein Nicht-Abwartender. Nicht bei Gruppenkarten-Kopien.
- **Verletzung selbst eintragen** („Verletzungen sind nur Vorschläge, was
  eigenes eintragen"): `heil_verletzung` mit `text` würfelt nicht;
  `verletzung_text` schreibt eine bestehende um (✎ in der Heilen-Karte).
  Bild: `screenshots/pruefung-2026-11-26/verletzung_selbst.png`.
- **V1** SL-Nachricht im eigenen Zug (`binDran`) als Leiste oben
  (`.msg-overlay.leiste`, schwebt, pointer-events nur auf der Karte).
- **V2** Überblendungen nacheinander: `momentZeigen()` in app.js reiht
  „Du bist dran" (1,5 s) und Treffer-Moment (2,6 s) auf; die SL-Nachricht
  wartet, solange `momentLaeuft()`. Bilder: `screenshots/pruefung-2026-11-26/`
  (V1_V2_gebaut.png, V2_vorschlag.png).

Tests: `tests/browser/test_pruefung_1126.py`, `test_spielabend.py`, Ergänzungen
in `test_countdown.py`, `test_heilrunde.py`, `test_kampf_nr.py`.
Verletzungstabelle abgeglichen (29.11.): Kopf jetzt nach SWADE 1–3 Narbe,
4–5 Auge, 6 Verstand (war 1–2/3–4/5–6). Rest passte (2 Unterleib, 3–4 Arm,
5–9 Bauch 1–2/3–4/5–6, 10 Bein, 11–12 Kopf).

## 2.0.26 (25.11.2026): 🩹 Heilen-Runde nach dem Kampf

- Kalle: „Nach einem fertigen Kampf soll der SL die Heilen-Runde einleiten …
  gewürfelt, ob die Wunden weggehen oder eine dauerhafte Beeinträchtigung
  bleibt." Aus Varianten **A (SL trägt ein)** gewählt; nicht gewählt: B
  (Handys würfeln selbst mit, Heiler wählt am Handy). Bilder:
  `screenshots/heilen-runde/` im Projektordner.
- Knopf „🩹 Heilen-Runde" steht, wo „Alle heilen" stand (Kampfende/ohne
  Kampf). „Alle Spieler ganz heilen" gibt es weiter in der 🩹 Heilung-Wahl.
- Panel statt Reihenfolge, eine Karte je Verletztem, feste Reihenfolge (auch
  Geheilte bleiben stehen, nur blass): K.O.-Probe Konstitution (mit
  Wundabzug) → „🎲 Würfeln" (Verletzungstabelle 2W6 + W6 würfelt die App),
  „Wer heilt?" + Ergebnis (je Heiler einmal pro Patient), ⏳ Goldene Stunde
  (Knopf schaltet um), 🌙 5 Tage Rast (natürliche Heilung, Patzer +1 Wunde),
  ↶, ✓ Fertig. Am Tisch wird mit echten Würfeln gewürfelt, der SL tippt das
  Ergebnis.
- Regeln (SWADE): Fehlschlag der K.O.-Probe = Verletzung für immer (+
  verblutet, bis jemand heilt), Erfolg = bis alle Wunden heil, Steigerung =
  24 Stunden (fällt bei Rast weg). Patzer = ☠ markiert, der SL entscheidet.
  Die Einträge der Verletzungstabelle stammen aus dem Gedächtnis – mit dem
  Buch abgleichen (`verletzung_aus` in `server/game.py`).
- Verletzungen hängen an Figur UND Charakter (überstehen Neustart), stehen als
  🦴-Marke in der SL-Zeile, unter dem Wund-Abzug am Handy und mit ✕ im ⋯-Feld.
  „Bis alle Wunden heil" verschwindet von selbst, egal wie geheilt wurde.
- Neue Datei `web/static/heilen.js`. Tests: `tests/test_heilrunde.py`,
  `tests/browser/test_heilrunde_tisch.py` (Bilder mit `SWI_HEILEN_BILDER=<ordner>`).


## 2.0.25 (25.11.2026): Uhr wartet auf die Erholungs-Probe

Kalle: Ist ein Spieler zu Zugbeginn **angeschlagen**, darf die Zug-Uhr erst
laufen, wenn die Probe entschieden ist – geschafft, Benny oder nicht geschafft.
Vorher lief sie ab „Freigeben", und wer erst würfelte, verlor die Zeit.

- Server (`game.py`): `_zug_uhr_starten()` bei Freigabe / Auto-Freigabe /
  Eingreifen – angeschlagen (und 🩸-Funktion an) → `timer_ends_at = None`,
  Merker `probe_wartet_id`. `_probe_pruefen()` läuft nach jeder Aktion: nicht
  mehr angeschlagen (egal über welchen Weg) oder verpatzt → Uhr ab jetzt.
- Neue Aktion `probe_verpatzt` (SL und Spieler, nur der Aktive): bleibt
  angeschlagen, Uhr läuft, Zug geht weiter (bewegen). **„✗ Nicht geschafft"
  am Handy beendet den Zug nicht mehr**, danach steht dort „Zug bestätigen";
  Angreifen gibt es angeschlagen nicht.
- SL-Leiste: neben „✓ erholt" ein „✗"; bleibt nach dem Tippen gesperrt stehen
  (sonst rutschten 🪙/Treffer).
- Erholen am Handy hielt die Uhr bisher ganz an (`_timer_anhalten`) – jetzt
  startet sie stattdessen.
- Zeichen „angeschlagen" (😵 → Linien-Symbol) neu: **Sterne, benommen**
  (`benommen` in `symbole.js`, Kalle wählte C von A–E; Bild
  `screenshots/angeschlagen-zeichen/vorschlaege.png` im Projekt). Nicht
  gewählt: A Wirbel, B X-Augen, D Herz mit Riss, E Schild mit Riss.
- Tests: `test_game.py` (Uhr wartet, drei Wege, vor Freigabe verpatzt),
  `tests/browser/test_angeschlagen_uhr.py` (Handy + SL, nichts rutscht).
## 2.0.25 (25.11.2026): Kampfbeginn → alle Handys auf ⚔ Kampf

Kalle: „Wenn ein Kampf beginnt, sollen alle Handys auf den Reiter Kampf
umspringen." Teilt der SL aus (Runde 0 → 1), springt jedes Handy **einmal je
Kampf** auf ⚔ Kampf (`kampfReiterPruefen` in `spieler.js`). Wer danach wieder
in Bogen/Notizen geht, bleibt dort – auch über Neuladen (gemerkter Reiter,
Entscheidung 2C+5, bleibt gültig). Ein Handy, das diesen Kampf noch nicht
kannte (neu beigetreten, beim Austeilen aus), landet beim Laden auf ⚔ Kampf.

- Server zählt Kämpfe: `kampfNr` (+1 bei Runde 0 → 1, in der Sitzung
  gespeichert). Handy merkt sich die zuletzt gesehene Nummer in
  `localStorage.kampfReiterNr`. Vorher war ein Merker „Runde 0 gesehen" im
  Client – der ging verloren, wenn `render()` gerade wegen einer
  Aufdeck-Animation ausfiel (Test fand das).
- Nicht ins Tippen hinein: Fokus in einem Feld, offener Dialog, Finger auf dem
  Glas oder Schwung in der Zielwahl → erst danach umspringen (Timer prüft alle
  0,7 s, zeichnet erst neu, wenn frei). Notiz-Entwurf bleibt erhalten.
- Pausierte Spieler springen nicht; wer mitten im Kampf wieder reinkommt, schon.
- Tests: `tests/test_kampf_nr.py`, `tests/browser/test_kampf_reiter.py`.


## Release automatisch nach dem Merge (25.11.2026)

Kalle: „braucht es wirklich immer mein go? Will dass es auch ohne geht.“ Bisher
hat Claude auf dem Jonsbo gebaut und per Admin-Bypass auf main gepusht; die
Sicherheitsprüfung ließ das nur mit Kalles „go“ im Thread durch.

Jetzt macht es GitHub (`.github/workflows/release.yml`): bei jedem Push auf
main schaut der Workflow, ob es den Tag `v<APP_VERSION>` schon gibt. Wenn
nicht, prüft er alle Versionsstellen + `RELEASE.md`, lässt die Server-Tests
laufen, baut beide .spec (Python 3.14, PyInstaller 6.22.3 wie am Jonsbo),
packt das Zip, startet die gepackte exe als Rauchtest und legt Tag + Release an.
Helfer: `.github/release/release.py` (pruefen / paket / rauch).

**Neuer Ablauf für ein Release:** Der PR selbst zählt die Version hoch
(paths.py, app.js, ?v= in index.html + tv.html, START-HIER.txt) und schreibt
`RELEASE.md` (erste Zeile `# X.Y.Z – Titel`, darunter die Notizen). Merge =
Release. Kein Direkt-Push auf main mehr. PRs ohne Versionssprung lösen nichts
aus. Der Knopf-Update-Test (alte Version → neue über „Jetzt aktualisieren“)
läuft dabei NICHT automatisch; der Updater ändert sich selten – wenn doch,
vorher von Hand testen.

## 2.0.24 (25.11.2026): Aufgeräumt – Erklärtexte raus

- Kalle: „unnötiger AI Slop – braucht niemand so unnötige Erklärungen …
  Alles soll recht clean und aufgeräumt sein." **Regel ab jetzt: keine
  Hinweiszeilen, die erklären, was ein Knopf tut.** Tooltips sind ok.
- Raus: Beitritt-Fußzeile (Fanprojekt-Hinweis bleibt in „Über"), „Antippen –
  schon bist du drin", Erklärung beim Namen (nur „(optional)"), WLAN-Tipp auf
  „Flugmodus an, dann nur WLAN" gekürzt; Geld-Hinweise (Handy + SL-Panel);
  Bibliothek-Hilfen (Charaktere, Gegner, Verbündete, Kämpfe); Hinweise unter
  „Neue Runde", „Oben austeilen …", Treffer-Wahl-Fuß, Start „Ein paar
  Schritte …", Beitritt „Handy-Kamera drauf …" und „WhatsApp …"; Kampfzonen
  „Erreichbare Bahn tippen …"/„Tippe ein Token …"/Ziehen-Hilfe (nur „Diesen
  Zug schon bewegt." bleibt); Anfrage „Der Spielleiter bestätigt …"; Bogen
  (Leer-Text, Parade/Robustheit, Foto-Tipps), Regeln „Im Zweifel …";
  Aufnahme-Pause-Erklärung; Modus-/Anleitung-Untertitel; Als-App-Fuß; Emoji-
  Hinweis; Chronik „Tippen zum Lesen"; Countdown-/Benny-/Kampf-beenden-
  Rückfragen gekürzt.

## 2.0.24 (25.11.2026): Bedienbarkeit – Treffer-Wahl über der Anfrage

- **Fehler:** Bei 1366×768 lag die schwebende Anfrage-Karte (unten rechts,
  z-index 95) über der offenen 🎯 Treffer-/🩹 Heilungs-Wahl der Aktionsleiste
  (90) und verdeckte die untersten Ziele samt „+3". Jetzt hebt sich die Leiste
  auf 96, solange Treffer-Wahl oder Kampf-Einstellungen offen sind – die
  Anfrage bleibt, wo sie ist (nichts springt). Test:
  `tests/browser/test_treffer_ueber_anfrage.py`.
- **Gebaut (Kalle „alles gut" zu 1–3):**
  1 Aktionsleiste: Freigeben links, Weiter rechts – immer, gleich breit; nur
  die Farbe wechselt (vorher tauschten sie je nach Spieler/Gegner den Platz).
  „Tessa ist dran" statt „1 · Tessa" (die Platz-Zahl las sich wie die Runde).
  2 ⋯ der Leiste schwebt als Menü mit Wörtern (Angeschlagen, K.O., Neue Karte
  ziehen, Kampf-Einstellungen) statt vier Zeichen in die Leiste zu klappen
  und Treffer/Heilung wegzuschieben; Klick daneben schließt (über
  composedPath – der Klick hat oft schon neu gezeichnet). „↶ Zurück",
  „⏳ Countdown"/„⏳ noch 3", „★ Wildcard" statt „WC" (auch Bibliothek).
  3 ⋯-Feld an der Zeile: Überschriften Treffer/Zustand/Bennies/Reihenfolge/
  Effekt/Figur, Treffer-Stufen wie in der Treffer-Wahl (😵 bzw. 1 🩸, +1 🩸 …),
  ✕ Entfernen abgesetzt unten rechts.
  Test: `tests/browser/test_bedienbarkeit_leiste.py` (Bilder mit
  `SWI_BEDIENBARKEIT_BILDER=<ordner>`).
- **Auch gebaut (Kalle „Alles gut. go"):** 4 Beitritt fragt „Wie heißt du?"
  VOR der Charakterwahl (vorher darunter – wer antippte, war schon drin, das
  Feld blieb leer). 5 Gruppenkasse grün getönt mit Kopf „Gruppenkasse ·
  gehört allen" (`.g-kasse`), Börse bleibt braun. 6 SL-Panels: „Vermögen" →
  „Geld", „Aufnahme & Protokoll" → „Aufnahme", „Protokolle" → „Chronik der
  Abende" (auch Handy-Knopf und Anleitungstexte). Bilder + Skripte:
  `/mnt/project-files/screenshots/bedienbarkeit-2026-11-25/`.

## 2.0.23 (24.11.2026): 🎙 Vorstellungsrunde = feste Plätze

Kalle: „Die Sprach-Erkennung mag ich nicht, das sollten feste Slots sein, die
per Knopfdruck an und aus gehen." Gezeigt: A SL drückt, wer spricht; B jeder
drückt am Handy „Ich rede"; C beides + Erkennung füllt Lücken (Bilder:
Projektordner `screenshots/sprecher-slots/`). Kalle fragte dann: „Nur ne Art
Vorstellungsrunde – reicht einmal über mehrere Sessions?" → **D gewählt**:
keine Knöpfe während des Spiels, die vorhandene Stimm-Anmeldung wird zur
Vorstellungsrunde, und wer vorgestellt ist, ist ein **fester Platz**.

- **Mitschrift** (`sprache.plaetze_sortieren`, `fest_zuordnen`): Sind alle
  bekannt (SL + Figuren der Aufnahme + heute vorgestellte Gäste, je mit
  gespeicherter Stimme oder Vorstellung von heute), sortiert der genaue
  Durchgang nicht mehr frei. Jedes 1,5-s-Fenster geht an die ähnlichste
  vorgestellte Stimme; die Stimmen passen sich in 4 Runden an heute an
  (halb gespeichert, halb heute), die Zahl der Plätze bleibt. Vorstellung von
  heute zählt doppelt (gleiches Mikro/Raum), die unähnlichere Hälfte ihrer
  Fenster fliegt raus (jemand redet dazwischen). Sitzplatz (Connex) zählt mit.
- **Namen stehen fest** (`Aufnahmen.sprecher_fest`): kein Raten mehr; „Wer ist
  wer?" ist vorausgefüllt („nach der Vorstellungsrunde"), der Prompt sagt
  „nach der Stimme zugeordnet". Fehlt jemand → frei wie bisher (sonst landete
  diese Person stumm bei einer anderen).
- **Panel**: Klappe heißt „🎙 Vorstellungsrunde", zeigt „noch N" + wer fehlt
  bzw. „✓ feste Plätze". Neu „+ Gast" (Name eintippen, Gast spricht). Gleich
  danach ein anderer Name (< 3 s, vertippt) zählt nicht.

**Gemessen** (nachgebaute Runden wie 15.11., je Runde ein 5-min-„Abend davor"
für die gespeicherten Stimmen, dann 12 min; `recherche/sprecher-2026-11-15/fest_mess.py`):

| Runde | frei sortiert (bisher) | fest, Stimmen vom letzten Abend | fest, nur heute vorgestellt |
|---|---|---|---|
| gemischt, 6 | 89,7 % (7 Sprecher) | 98,0 % | 98,0 % |
| 5 Männer + 1 Frau | 91,7 % (7 Sprecher) | 97,7 % | 97,3 % |
| mit 2 Gästen, 8 | 87,9 % | 92,6 % | 98,1 % |

Bei „fest" ist auch der **Name** in diesen Anteilen richtig (frei: nur die
Gruppe). Schneller: TitaNet klein statt ERes2Net (~13 s statt ~80 s je
12 min). Grenze der Messung: dieselbe Kunststimme an beiden Abenden – echte
Stimmen schwanken mehr (Erkältung, anderer Platz); dafür das Anpassen an heute.
Wenn es an einem Abend nicht passt: Name nochmal tippen und kurz sprechen.

## 2.0.22 (23.11.2026): ⏳ Countdown für alle

Kalle wählte aus der Vorschlagsrunde 23.11. (Bilder: Projektordner
`screenshots/vorschlaege-2026-11-23/`) den **Countdown**. Gemerkt für später:
3 Händler/Kaufen, 4 „Unser Schiff". Nicht gewählt: 1 Dem SL schreiben.

- SL: Knopf ⏳ in der Kampf-Knopfzeile (nur im Kampf oder solange einer
  läuft) → „Was passiert?" + „In wie vielen Runden?" (1–99). Läuft er, zeigt
  der Knopf die Zahl; Antippen bietet −1, +1, Ändern …, Wegnehmen.
- Server (`countdown` = {text, runden}): zählt bei jeder neuen Runde eins
  runter, bleibt bei 0 als „jetzt!" stehen, bis der SL ihn wegnimmt. Weg bei
  Karten einsammeln/Kampf beenden (`_do_reset`). Mit ↶, in der Sitzung
  gespeichert, Handys sehen ihn (Spieler dürfen ihn nicht setzen - Whitelist).
- Anzeige: rote Pille im Titel „Kampf & Initiative" (SL) und rechts in der
  Dran-Leiste am Handy (feste Höhe 40 px - nichts rückt, Test prüft das).
- Tests: `tests/test_countdown.py`, `tests/browser/test_countdown_browser.py`.
  Bilder: Projektordner `screenshots/countdown/`.

## 2.0.21 (22.11.2026): Geld-Verlauf eingeklappt

Kalle: „Der Verlauf wird zu lang." Jetzt zeigt jeder Geld-Verlauf (Handy: Börse
+ Gruppenkasse, SL-Panel „Vermögen") nur die letzten 3 Buchungen. Schalter
„Alle N ▾" / „Weniger ▴" rechts in der Überschrift (Handy) bzw. in der
Verlauf-Zeile (SL). Kalle hat **A** gewählt (Schalter in der Überschrift). Nicht
gewählt: B breite Leiste unter den 3 Einträgen, C nach Tagen gruppiert. Offen/zu
gilt je Konto, nur im Browser (nicht gespeichert). Ausgeklappt jetzt alle
Buchungen (Server hält max. 200), vorher fest 40. Bilder:
Projektordner screenshots/kassen-verlauf/. Test: test_verlauf_eingeklappt.

## 2.0.20 (22.11.2026): Abenteuerbuch-Stil + Notiz-Thema „Leute"

Kalle: „mehr nach Pen and Paper oder Sundered Skies". 4 Gesamt-Stile als Bilder
(Projektordner `screenshots/pen-paper-design/`, Mockup-CSS in `mockup-css/`):
1 Abenteuerbuch, 2 Luftschiff-Brücke (Messing/Mahagoni), 3 Jenseits der
Barriere (Nachthimmel/Rauchglas/Fater-Glut), 4 Navigator-Karte. Kalle wählte
**1 als Standard** (2–4 nicht gewählt, liegen als Mockup-CSS bereit, falls je
weitere Skins gewünscht sind).

- **Abenteuerbuch** (Block am Ende von `style.css`, nur Skin Pergament =
  Standard): Papierkörnung (SVG-Rauschen als Bild, statisch), Doppelrahmen in
  Tinte + kleine Eckzier unten, Panel-Titel in IM Fell English (Kapitälchen) mit
  Zierlinie, Text in EB Garamond (17 px ≈ vorher Inter 15 px), Kopf als
  Lederrücken mit Messinglinie, Hauptknopf als Siegellack, Initiative als
  Register-Zeilen, Zonen mit Doppellinie, Reiter am Handy als Lesezeichen.
  Schriften offline in `web/static/schrift/` (OFL, siehe LIZENZ.txt).
  Bauteile über `:where(body.theme-pergament)` auf Grund-Gewicht, damit
  Zustände (dran, Zone erreichbar, gehalten …) weiter darüber liegen.
  Maße/Abstände unverändert – nichts rückt.
- **Notizen: „NSC" heißt „Leute"** (Kalle: zu technisch). Server benennt alte
  Einträge beim Lesen um (`_notiz_eintrag`), am Handy wird ein gemerkter
  Reiter „NSC" auf „Leute" umgelenkt.

## 2.0.18 (19.11.2026): Durchleuchtung – Fehler aus dem Rundgang

Kalle: „Durchleuchte alles bis es wirklich komplett auf Entwicklerstudio-Niveau
ist." Ganze App per Playwright fotografiert (SL 1024/1366/1400/1920, Handy
320/390, alle Reiter, Panels, Menüs, Blätter) und vermessen (Tippflächen,
abgeschnittener Text, Seitwärts-Scrollen). Bilder im Projektordner
`screenshots/durchleuchtung-2026-11-19/`. Gefundene Fehler sofort behoben:

- **SL-⚙ sprang beim Öffnen ~150 px nach unten** (`#skinbar` `align-items:
  center` im hohen Menü) → `flex-start`, das Zahnrad bleibt unter der Maus.
- **Handy-Tippflächen:** ⚙ und Protokolle-Knopf (30 px) und das
  Erledigt-Kästchen der Notizen (24 px) bekommen eine unsichtbare ~44-px-Fläche
  (`::before`/`::after`) – sehen gleich aus, trifft man aber mit dem Daumen.
  Beim Protokolle-Knopf `::before`, weil `::after` der Neu-Punkt ist.
- **Rückseiten-Kachel:** „Bild hochladen" lief aus der gestrichelten Kachel →
  „Foto wählen" / „Bild wählen".
- **Bogen, Rennen:** Platzhalter „6 oder 6+2" am Handy zu „6 oder"
  abgeschnitten → eigener Platzhalter „z. B. 6", gleiche Breite wie die
  anderen Felder (`wuerfelWahl(…, platz)`).
- Test: `tests/browser/test_rundgang_fehler.py`.

Vorschläge mit Bildern, Kalle wählte **alles** (bei 3 Variante B):

- **1 Linien-Symbole statt der letzten bunten Emoji** (`symbole.js`):
  😵 ☠ 🩸 💥 🔄 ⏸ 🤝 ⚠ ⬇ ⏳ 🫥 📱 … → Lucide (lucide-static 0.460). Jedes SVG trägt
  jetzt `ic-<name>`; `.ic-droplet` bleibt rot (Wunde auf einen Blick). 🪙 bleibt
  bunt (Benny = Goldmünze), ebenso Mimis 🐈.
- **2 SL-⚙ als aufgeräumtes Menü** (`start.js slMenueHtml`, `render.js`):
  gleiche `es-*`-Bausteine wie das Handy-Blatt, schwebt unter dem Zahnrad
  (`#skinbar.einst-sl`). Rückseite für alle als 3 Kacheln (Standard / Grün /
  Eigenes Bild), Aufdecken, Joker-Stile, Farben mit Namen, Mimi als Schalter
  (klickt Mimis versteckten Knopf, damit mimi.js die einzige Stelle bleibt),
  QR groß.
- **3B Anfrage-Karte unten rechts über der Leiste**: oben mittig deckte sie
  „Handys verbunden", „Voller Kampf" und ☰ ab.
- **4 Bogen am Handy**: Name über dem Feld, Felder 46 px, zweispaltig.
- **6 Handy-Anfragen**: Benny / Angeschlagen / Wunde / K.O. (`.req-haupt`)
  als große Kacheln mit Symbol, Zustände schlichter darunter. Benny mit der
  gemalten Münze statt 🪙.
- Tests ebenfalls in `test_rundgang_fehler.py`. Bilder gebaut: `…/gebaut/`.

## 2.0.18 (19.11.2026): Haptik-Runde – rollende Zahlen, Benny-Flug, Drücken fühlbar

Kalle wollte die App „haptischer und hochwertiger“. Sechs Vorschläge mit Bildern
(`screenshots/haptik-2026-11-19/` im Projektordner), gewählt: **4, 5, 6**.
Nicht gewählt (nicht neu vorschlagen): 1 Vibrations-Muster je Moment + Tick je
Knopf, 2 synthetische Tisch-Klänge, 3 Folien-Glanz der Karte beim Neigen.

- **4 Rollende Zahlen** (`rollZahl`/`zahlenRollen` in app.js, läuft nach jedem
  `render()`): Bennies im Handy-Kopf, Wunden (Handy-Kopf, SL-Zustandszelle),
  Runde, Bennies im SL-Kontextmenü, Geld (Handy-Truhe, SL-Panel „Vermögen“).
  Wert steht in `data-wert`; ändert er sich, rollt die neue Zahl herein, die alte
  malt `::after` aus `data-alt` hinaus (als echter Text stand sie sonst im
  Seitentext: „Runde 21“). Erstes Auftauchen rollt nicht. Schein = festes
  `::before`, nur opacity (Regel-Test verbietet animierte Farbe/Schatten).
- **5 Benny-Flug** (`bennyFlug`, nur Handy): +Benny → goldene Münze über der
  eigenen Karte, fliegt im Bogen mit Funkenspur in den Münz-Zähler, Ring-Schein.
  −Benny → Münze steigt aus dem Zähler und verglimmt. Web Animations, nur
  transform/opacity, `pointer-events: none`. Läuft eine Kartenaufdeckung, kommt
  der Flug danach (render wartet dann ohnehin).
- **6 Drücken fühlbar**: `button.big`, `button.primary`, Geld-Zeilen,
  Einstellungs-Links. Beim Drücken Innenschatten (springt, ohne Übergang) +
  Lichtfleck genau unter dem Finger (`--fx/--fy`, `::after`, nur opacity
  blendet). Schon positionierte Knöpfe behalten ihre Lage (`drueck-rel` nur bei
  `position: static`).
- „Weniger Bewegung“ im System: kein Rollen, kein Flug.
- Test: `tests/browser/test_haptik.py`.

## 2.0.17 (18.11.2026): Geld: Börse + Gruppenkasse

Kalle: „Jeder Char einzeln eine Geldbörse, einzahlen, auszahlen, automatisch.
Und ne Gruppenkasse." Story Teil 2 spielt im Himmel nach der Barriere, neue
Währung. Mockups im Projektordner `screenshots/geld/` (Runde 1–3), gebaut:
`…/geld/gebaut/`. Gewählt: **B – eigener Reiter „Geld"** (nicht unter Notizen).

**Währung** (Kalle): **Fater** = schwarzer, rauchender Seelenstein, ändert ein
Schicksal, unheimlich viel wert („1 Milliarde"). **Lose** = Scheine mit festem
Wert ½ … 1/100.000 Fater, man BEZAHLT damit – kein Glücksspiel (Runde 2 hatte
„Einlösen: Gewinn/Niete", falsch verstanden). **Münzen** = Kleingeld, winzig;
echter Name noch offen → SL stellt ihn ein (`muenzName`, Panel „Vermögen").
Die App rechnet **nicht** um (Kurs unbekannt), zählt nur. Wechselgeld = zwei
Buchungen.

- Server `server/geld.py` (prüfen/buchen/Verlauf, nie ins Minus, alles oder
  nichts), `Game.geld_spieler` (bezahlen/einlegen/herausnehmen/kasse_bezahlen –
  **kein „einstecken" mehr**, siehe unten) und `geld_sl` (geben/nehmen an mehrere Ziele). Börse am
  Charakter (`geld`, `geldVerlauf`), Kasse in `data/gruppenkasse.json`. Kein
  Undo-Ziel (wie Notizen), reist in der Sicherung mit. Eigene Börse nur ans
  eigene Handy (`meinGeld`, in `broadcast_state` je Handy), alle nur an den
  SL (`geldAlle`). 🎛-Schalter „Geld".
- Client `web/static/geld.js`: Schatulle (dunkles Holz, 3 Zeilen), Blatt von
  unten: Münzen per eigenem Zahlenblock (keine Handy-Tastatur), Lose nur
  antippen (Scheine mit ×Anzahl, Raster der Werte, „1/…" für Sonderwerte),
  Fater mit − / +. Wörter: Bezahlen, Kasse Herausnehmen/Einlegen,
  SL Abziehen/Geben. Fater-Symbol als SVG nach Kalles Bild (Verläufe einmal
  im Dokument, sonst änderte sich das HTML bei jedem Zeichnen).
- Fünf Reiter: Symbol über Wort (`.handy-reiter.fuenf`), sonst passte es auf
  320 px nicht. Bei offenem Geld-Blatt steht die Bestätigung oben
  (`body.geld-offen`), unten lag sie über „Bezahlen".
- **Neues Geld nur vom SL** (Kalle 20.11.2026: „Spieler können sich selber
  Geld geben – macht keinen Sinn"). „Einstecken" + Los-Raster am Handy weg,
  Server lehnt `einstecken` ab (alte Handys buchen nichts). Spieler bewegen
  nur, was da ist: bezahlen, in die Kasse legen, aus der Kasse nehmen/bezahlen.
  Ohne Bestand steht „Neues Geld gibt dir der Spielleiter".

### 2.0.19 (20.11.2026): Rechte-Prüfung Spieler-Aktionen

Alle Handy-Aktionen in `app.handle_message` durchgesehen. Gefixt:
- Geld aus dem Nichts (s. o.).
- **Abwarten jederzeit** → nach dem eigenen Zug abwarten + „Eingreifen" =
  zweiter Zug. Jetzt nur, wenn man dran ist (wie der Knopf am Handy).
- **👥 Notiz-Schreiber fälschbar**: `von`/`vonId` kamen vom Handy. Jetzt setzt
  der Server sie; Rückgängig nach Löschen holt den echten Schreiber aus
  `_geloeschte_gruppen_notizen`.
- **Notizen voll still**: 👥 Notiz kam bei vollen 8000 Zeichen nicht an,
  bei eigenen warf der Server die ältesten weg. Jetzt Meldung am Handy (Text
  bleibt im Feld), Server lehnt zu volle Listen ab statt zu kürzen.
- **Erledigte Notizen gezielt löschen** (Kalle wählte D, 20.11.): in der
  aufgeklappten Erledigt-Liste „Auswählen" → Kreise antippen (auch Text) →
  „🗑 N löschen", ohne Rückfrage, dafür ↶ Rückgängig (7 s, mehrere auf
  einmal, `App.notizWeg.teile`). Nicht gewählt: A alle Erledigten auf einmal,
  B automatisch nach 30 Tagen, C 🗑 je Zeile.
Von Kalle bestätigt, bleibt so (20.11.): Talente/Glück stellt jeder selbst (Glück =
mehr Bennies), Erholen „Probe geschafft" ohne Benny auf Ehrenwort, jeder darf
aus der Gruppenkasse nehmen, jeder darf 👥 Notizen anderer ändern/löschen.
- Tests: `tests/test_geld.py`, `tests/browser/test_geld_browser.py`.

## 2.0.17 (17.11.2026): Update-Hinweis kommt zuverlässig

Kalle: „Hinweis für den SL als Popup, wenn ne neue Version verfügbar ist?" –
gab es schon (seit 2.0.7), kam aber praktisch nie. Varianten in
`screenshots/update-hinweis/` (A Dialog wie bisher, B Karte unten rechts,
C Zeile in der Startfläche) – Kalle wählte **A**.
- **Bug:** Dialog wurde unterdrückt, solange „Gespeicherte Sitzung gefunden"
  dastand (fast immer), und nur 6 s/90 s nach dem Laden versucht → nie gesehen.
  Jetzt prüft jeder Zustand vom Server (`updateVonSelbstZeigen` in
  `verbindung.js`): kommt im ersten ruhigen Moment (nach Fortsetzen/Verwerfen,
  nach Kampfende), 1,5 s verzögert. Nie im Kampf, bei Aufnahme, offenem Dialog
  oder wenn der SL gerade tippt.
- **Einmal je Version UND App-Start** (`update.START` in `/api/update`,
  localStorage `updateGezeigt` = `version@start`). „Später" = Ruhe bis zum
  nächsten Start; vorher einmal je Version für immer.
- **GitHub stündlich** statt nur beim Start (`update.ABSTAND_S`), App holt alle 20 min.
- **Kopf-Knopf** „⬆ Version X da" ganz links in der Knopfgruppe – schob beim
  Erscheinen vorher „Handys"/„Voller Kampf" weg.

## 2.0.16 (17.11.2026): AAA-Rundgang – 6 Bereiche + 3 Optik-Fehler

Kalle: „Schau dir an, was noch nicht auf AAA-Studio-Stand ist.“ Ganze App
durchgegangen, 6 Vorschläge mit Bildern (Projektordner
`screenshots/aaa-2026-11-17/`, gebaut: `…/gebaut/`), Kalle wählte **alle**.

- **1 Handy-⚙ als Einstellungen-Blatt** (`spieler.js spielerMenueHtml`,
  `start.js`, `render.js`): Blatt von unten mit Gruppen (Wenn ich dran bin /
  Karten / Farbe / Reihenfolge / Mitspieler holen), Schalter statt Häkchen
  (echte Checkbox liegt unsichtbar darüber, `data-act` unverändert),
  Rückseiten gleich als Kacheln (`rueckseiteWahlHtml(mine, true)`), Farben mit
  Kurznamen (`SKIN_KURZ`), „Spiel verlassen“ abgesetzt ganz unten. Die alte
  Kiste blendet `#skinbar.einst-blatt` aus (SL und Beitrittsseite unverändert).
  Joker-Häkchen gibt es dadurch zweimal im Menü → `change` zählt nur die
  Gruppe, in der getippt wurde.
- **2 Bibliothek-Zeilen** (`sl.js bibListeHtml`, `BIB_ART`): Avatar, Name,
  Werte-Zeile (Spickzettel), „⚔ In den Kampf“ = 1 Klick in gemerkter
  Startzone, ▾ = schwebendes Fenster (Anzahl/Zone/verdeckt), ⋯ = Bearbeiten/
  Bogen/Löschen, Tipp auf den Namen = Bearbeiten (scrollt zum Formular). Suche
  ab 5 Einträgen. Direkter Knopf setzt immer EINEN sichtbaren Gegner.
- **3 Aufdecken nur einmal (Handy):** kein „Antippen zum Aufdecken“ auf der
  Karte, wenn unten „Karte aufdecken“ steht (`body.leiste-aufdecken`); in der
  Reihenfolge statt „Erst deine Karte aufdecken“ „Runde X · N im Kampf“
  (gleiche Höhe, nichts rückt).
- **4 Beitritt-Panel** (`renderConnectPanel`): QR + große Adresse (IP, weil
  pnp.local nicht an jedem Handy geht), „QR-Bild kopieren“ / „Groß zeigen“ / ⋯
  (Teilen, WhatsApp), „Am Tisch“ als Avatare mit Online-Punkt; WLAN, Adress-
  bereich, Firewall und Checkliste hinter „Handy kommt nicht rein?“. Warnungen
  (Adresse gewechselt, öffentliches Netz, kein WLAN) bleiben oben.
- **5 Nachricht/Bennies als Komposer** (`renderMessagePanel`): Empfänger-Pillen
  (Spieler an-/abwählen; mehrere = an mehrere flüstern, keiner = alle; TV),
  Feld mit rundem ↑ (Enter schickt), Bennies-Zeile „+1 an …“ + SL-Pool, letzte
  3 Nachrichten sichtbar. Test `test_sl_fluestert_nur_einem_handy` tippt jetzt
  die Pille statt der Auswahlliste.
- **6 Protokoll-Zeilen** (`protokoll.js`): Buchrücken mit Abend-Nummer, Tipp =
  lesen, „Freigeben“ bzw. grüner Chip „Spieler sehen es“ (Klick zieht zurück),
  Bearbeiten/Löschen hinter ⋯.
- Schwebende Fenster: Panels `bibliothek`/`connect`/`protokolle` haben
  `overflow: visible` (sonst schnitt das Kopfband-`overflow: hidden` sie ab).

Optik-Fehler (ohne Rückfrage behoben):

- **Treffer-Knöpfe „zu weit“ durchsichtig:** `.gz-weg` setzte `opacity` auf die
  ganze schwebende Leiste samt Hintergrund – Wundpunkte und ⋯ der Zeile
  schienen durch die Knöpfe. Jetzt sind nur die Knöpfe blass.
- **Untere Leiste bei 1366 px:** mit Angriffswerten des Gegners („Säbel:
  Kämpfen W8 …“) blieb von „danach: …“ nur ein „d“, der Name brach ab.
  `.gz-leiste` ist unter 1500 px höchstens 190 px breit (Werte stehen im Tooltip).
- **Alte Schrift:** Titel in Regeln/Protokoll/Chronik-Fenstern und die
  Abschnittsnamen im Regel-Spickzettel liefen noch in Georgia (vor der
  Cinzel/Inter-Umstellung) – jetzt `--schrift-titel` bzw. `--schrift`.

## 2.0.15 (17.11.2026): Ein-Klick-Update blieb beim Tauschen stehen

Kalles echtes Update 2.0.13 → 2.0.14: Dialog hing bei „App kurz beenden,
Dateien tauschen", App aus, nichts getauscht, `%TEMP%\sws-update-*` blieb liegen.
Ursache: „⬆ Jetzt aktualisieren" startet Aktualisieren.exe als **Kind der App**,
und `app_beenden` nutzte `taskkill /F /T /PID <app>` – der Baum enthielt den
Updater selbst. Release-Tests sahen das nicht, weil dort der Updater von außen
gestartet wurde (Playwright fing `/api/update/start` ab).

- `aktualisieren.py`: `zu_beenden()` sammelt App + Nachfahren über einen
  Toolhelp-Schnappschuss (`_eltern_ctypes`), lässt den Updater und seine
  Vorfahren aus, beendet einzeln **ohne `/T`**.
- Echt nachgestellt (2.0.13-Kopie startet ihren Updater selbst, Download von
  GitHub): vorher stirbt der Updater beim Beenden der App, mit Fix fertig in 18 s.
- **Wirkt erst ab dem Updater dieser Version.** Das nächste Update (von 2.0.14)
  läuft noch mit dem alten Updater: einmal App schließen und
  Aktualisieren.exe im App-Ordner per Doppelklick starten.
- Release-Test künftig mit `scratchpad/kind.py`-Muster: App startet den
  Updater selbst (kein Abfangen).

## 2.0.14 (17.11.2026): Notizen-Umfeld auf Studio-Niveau

Kalle: „Notizen etc. brauchen noch ne Verbesserung – wie aus einem AAA-Studio."
7 Vorschläge mit Bildern (Projektordner `screenshots/notizen-studio-2026-11-16/`),
Kalle wählte **alles**:

- **1 Ruhige Notizzeile** (`spieler.js` `notizZeileHtml`): kein ✎/🗑 mehr je
  Zeile. Tipp auf den Text = bearbeiten; „🗑 Löschen" steht im Bearbeiten-Modus
  links (rot, weit weg von „Fertig"), Rückfrage + ↶ bleiben.
- **2 Themen als Linien-Symbol mit Farbton** (`NOTIZ_THEMA_SYMBOL`,
  `notizThemaHtml`): NSC (seit 22.11. „Leute")/Orte/Beute/Offen/Gruppe/Sonstiges; eigene Themen
  behalten ihr Emoji (Klasse `th-roh`, in `SYMBOL_ROH`).
- **3 Komposer**: Feld + „🔒 Nur ich | 👥 Für alle" in Worten + runder ↑.
  🔍 oben rechts im Notizen-Kopf (schon ab 4 Notizen statt 8).
- **4 Gruppen-Notiz**: Initiale + Schreiber + Uhrzeit statt Farbbalken.
  Server setzt `ts` beim Anlegen (`gruppen_notiz`, `_notiz_eintrag`).
- **5 Post**: Kopfzeile „An alle · 20:31 · 🔖" (Lesezeichen merkt als Notiz,
  danach „In Notizen"). SL-Verlauf mit Uhrzeit, 🔁/📺 als Linien-Symbol rechts.
- **6 📌 Merken ohne Dialog** (`aufnahme.js` `aufnMarkeKarte`): schwebende Karte
  unter dem Knopf („✓ Gemerkt 0:45:00" + Stichwort), weg nach 6 s ohne Tippen,
  Esc/Klick daneben. Vorher hielt ein Dialog das Spiel an. Im Aufnahme-Panel
  „Gemerkte Momente" mit ✎ (`/api/aufnahme/marke` `nachtragen` + `index`,
  Status liefert `aktiv.momente`).
- **7 Lesen** (`protokoll.js`): A−/A+ in 4 Stufen (`localStorage.protSchrift`)
  im Protokoll- und Chronik-Fenster; Chronik mit ✦-Ornament, zentriertem
  Kapitelkopf und Initiale (`display: flow-root`, sonst ragte die Initiale beim
  Drucken über das Fenster).
- Tests: `test_notizen_studio_runde_2026_11_16`, Marken-Index in
  `test_stichwort_zur_letzten_marke`, angepasst `test_notiz_bearbeiten_suchen_loeschen`.

## 2.0.13 (16.11.2026): Ladebalken beim Update

Kalle: „da fehlt ne Art Ladebalken“ – nach „⬆ Jetzt aktualisieren“ stand nur
„im schwarzen Fenster sieht man den Fortschritt“. Gewählt: Variante A (Dialog
in der App mit drei Schritten; Bilder in `screenshots/update-balken/`).

- **Neue Reihenfolge im Updater** (`aktualisieren.py main`): erst laden und
  entpacken, DANN die App beenden und tauschen. Die App läuft während der
  ~83 MB weiter und ist nur noch für den Tausch aus (~20 s statt ~1 min).
- **Fortschritt per Datei:** `--stand <datei>` (nur mit `--auto`), der Updater
  schreibt `data/update-stand.json` (`schritt`: laden/entpacken/tauschen/
  fertig/fehler, `geladen`/`groesse`, `fehler`, `alt_heil`). Die App liest sie
  über `GET /api/update/fortschritt` (nur SL), plus laufende `version`.
- **Dialog** (`update.js`, `updateLaufZeigen`): eigenes Fenster (nicht
  wegklickbar, schluckt Tasten), Balken per `transform: scaleX` und nur
  Teil-Updates (kein Flackern), Restzeit aus den letzten 5 s. Keine Antwort =
  „App ist kurz aus“ (wandernder Balken). Neue Version antwortet → Neuladen →
  „✓ Version X läuft“ (sessionStorage `updateZiel`; F5 mittendrin setzt den
  Balken fort). Fehler → „Nichts kaputt“ + „Nochmal versuchen“.
- **Schwarzes Fenster startet minimiert** (`STARTUPINFO`). Braucht der Updater
  doch den SL (App nicht mehr startfähig), holt er sich nach vorn
  (`konsole_zeigen`). Aus der App heraus wartet er sonst nie auf Enter – die
  App zeigt den Fehler. App ließ sich nicht beenden → Fehler in der App statt
  Enter-Schleife im unsichtbaren Fenster.
- Ungeprüft: echter Lauf unter Windows (minimiertes Fenster, Neustart). Erst
  das Update VON der Version mit diesem Stand auf die nächste zeigt den Balken –
  das Update auf diese Version läuft noch mit dem alten Updater.

## 2.0.13 (16.11.2026): Sitzplatz-Zeile zeigt den echten Zustand

Am Jonsbo ist kein SSL-Treiber installiert – das Connex läuft mit Windows'
eigenem USB-Audio-Treiber (`usbaudio2.inf`), und die vier Kapseln sind trotzdem
einzeln zu sehen. Die Zeile zeigte „SSL-Treiber installiert" (Annahme „Kapseln
da = Treiber da" in `connex.zustand`). Jetzt:

- Punkte: „Connex erkannt" und „4 Kapseln erkannt/fehlen". Kapseln da →
  „bereit", vom Treiber steht nichts mehr da.
- Kapseln fehlen → zuerst der Immersive-Hinweis; „⬇ SSL-Treiber" nur noch als
  kleiner zweiter Knopf (und in der Anleitung als Schritt 3 „falls nötig").
- `zustand()["treiber"]` ist nur noch der echte Registry-Eintrag.

## 2.0.12 (16.11.2026): SSL-Treiber per Klick (Sitzplatz-Erkennung einrichten)

Kalle: „Der Treiber fürs SSL soll ins Game mit rein für den SL."

- **Mitliefern geht nicht.** SSLs Lizenz (General End User License Agreement,
  Abschnitt 6) verbietet, die Software an andere weiterzugeben oder in andere
  Programme einzubauen – Repo und Releases sind öffentlich. Vorgeschlagen mit
  Bildern (A Anleitung, B Ein Klick), Kalle wählte **B mit A als Rückfall**.
- **`server/connex.py`**: `Einrichtung` kennt drei Dinge – Connex da? SSL-Treiber
  da (ASIO-Eintrag in der Registry)? Kapseln einzeln zu sehen (Immersive)?
  `treiber_holen()` liest den Download-Link frisch von SSLs Connex-Seite
  (Zendesk-JSON, Attribut `data-link`; sonst der bekannte Link v5.58.05), lädt
  **nur** von SSLs eigenem Speicher (`link_erlaubt`), prüft die
  Windows-Signatur (`Get-AuthenticodeSignature` = Valid) und startet erst dann
  den Installer. Alles andere → Fehler → die App zeigt die Anleitung.
- **Zustimmung:** Bei SSL steht vor dem Download „Agree & Download". Die App
  zeigt darum denselben Hinweis mit Link zur Lizenz; erst „Zustimmen &
  installieren" lädt.
- **UI** (`aufnahme.js`, `aufnSitzHtml`): Zeile „Sitzplatz-Erkennung" im
  Aufnahme-Panel mit drei Punkten, nur wenn ein Connex am Rechner hängt und nur
  unter Windows. Nach dem Start des Installers sieht die App zehn Minuten lang
  alle 10 s selbst nach (kein „Erneut prüfen" nötig).
- **Nebenbei behoben:** PortAudio merkt sich die Geräteliste vom Programmstart.
  Wer Immersive erst danach einschaltete, wurde bis zum Neustart nicht erkannt.
  Jetzt liest `richtung_starten` die Liste vor jeder Aufnahme frisch ein
  (`richtung.uebersicht(neu=True)`), nie während der Mithörer läuft.
- Route `POST /api/sprache/sitzplatz` (`aktion`: `pruefen` / `treiber`), nur
  vom SL-Rechner selbst.
- **Ungeprüft (braucht Windows + echtes Connex):** heißt das Gerät ohne
  SSL-Treiber schon „…Connex…"? Trägt der Treiber sich unter `SOFTWARE\ASIO`
  mit „SSL"/„Solid State" ein? Will der Installer einen Neustart? Tests decken
  die Logik mit eingesetzten Attrappen ab (`tests/test_connex.py`).

## 2.0.12 (16.11.2026): Karte ließ sich am Handy nicht aufdecken

Bug am echten iPhone (Korgo, Runde 4): weder Antippen der Karte noch
„Karte aufdecken" wirkten, der SL hat weitergeschaltet. Ursache: das Handy
merkt sich aufgedeckte Karten als „Figur:Karte" (`App.revealed`), und
`revealBigCard` ignoriert einen Tipp auf eine schon gemerkte Karte (gegen
Doppel-Tipps). Die Figur eines Spielers bleibt aber den ganzen Abend
dieselbe, und nach jedem Joker wird neu gemischt - zog Korgo eine Karte, die
er früher schon einmal aufgedeckt hatte, war der Tipp tot.

- `cardSlot` (tisch.js): Sagt der Server „noch verdeckt", wird der Schlüssel
  vergessen (außer während der eigenen Dreh-Animation) - Tipp und Knopf
  wirken wieder. Fremde verdeckte Karten ebenso, damit sie beim nächsten
  Aufdecken wieder drehen.
- Neuer Browser-Test `tests/browser/test_aufdecken.py`: Korgo zieht dieselbe
  Karte erneut und deckt sie per Knopf bzw. Antippen auf.

## 2.0.11 (16.11.2026): Sprecher besser erkennen – neues Sortieren + Sitzplatz

Kalle: „Bessere Modelle? Darf auch 5 GB groß sein, Hauptsache Sprecher werden
gut erkannt. Meist 5 Spieler + SL." Mikro: **SSL Connex** (4 Kapseln).

**Gemessen** an 7 nachgebauten Runden à 15 min (Piper-Stimmen, Raum mit Hall
per pyroomacoustics, 20 % Reinreden, SL mit verstellter NSC-Stimme; SL + 5,
zweimal SL + 7; Runden mit fünf Männern; Kapseln einmal als Kugeln im Kreis,
einmal als Nieren nach vier Seiten) + einer mit 50 min. Zahl = Redezeit beim
richtigen Sprecher.

| | schlechteste | Mittel | beste |
|---|---|---|---|
| bisher (pyannote-Trennung + TitaNet klein + Nachschärfen) | 65 % | 78 % | 90 % |
| neues Sortieren + ERes2Net (ein Kanal, wie bisher aufgenommen) | 84 % | 89 % | 93 % |
| neues Sortieren + Sitzplatz (4 Kapseln) + TitaNet klein | 98,6 % | 98,8 % | 99,2 % |

**Größere Modelle allein bringen nichts** (TitaNet groß, WeSpeaker ResNet34/293,
CAM++, ERes2Net v2, Segmentierung Reverb v1/v2 im alten Ablauf: gleich oder
schlechter). Der Engpass war das Sortieren: sherpa-onnx fasst ganze Segmente
zusammen und fand in einer Männerrunde nur 2 von 6 Leuten – das Nachschärfen
kann Zusammengelegtes nicht mehr trennen. Nicht messbar hier: pyannote
community-1, DiariZen (brauchen PyTorch + Hugging Face, hier gesperrt);
Sortformer kann nur 4 Sprecher. Text-Erkennung: nichts Neues für sherpa-onnx.

**Teil 1 – neues Sortieren** (`sprache.sortieren`, `sprecher_sortieren`):
Stimmabdruck je 1,5-s-Fenster, Spektral-Clustering (jedes Fenster behält nur
seine ähnlichsten Nachbarn, Gruppenzahl aus der größten Eigenwert-Lücke,
Nachbar-Anteil stimmt sich selbst ab – ein fester Anteil kippte je nach
Runde), danach das bekannte Nachschärfen. Ohne scikit-learn (eigenes kleines
k-Means). Ab 800 Fenstern Stichprobe (Eigenwerte kosten n³), zugeordnet werden
alle. Neues Modell `stimme_genau` (ERes2Net large, 111 MB) lädt wie Canary von
selbst nach; fehlt es, läuft der alte Weg. Rechenzeit: ERes2Net braucht hier
~2 min je 15 min Ton (4 Kerne) – etwa eine halbe Stunde mehr für einen
4-h-Abend, am ThinkPad mehr.

**Teil 2 – Sitzplatz** (`server/richtung.py`): Das Connex gibt im Modus
„Immersive" die Kapseln einzeln heraus (USB-Kanäle 3–6, braucht den
SSL-Treiber). Der Browser kann nur Stereo, darum hört der **Server** während
der Aufnahme selbst mit (sounddevice) und schreibt je 0,1 s nur Merkmale nach
`<name>-richtung.bin` (4 h ≈ 10 MB, kein zweiter Ton): Pegel je Kapsel +
Laufzeit je Kapselpaar (GCC-PHAT). Bewusst ohne die Bauform zu kennen – es
wird kein Winkel gerechnet, nur „gleiche Ecke?" verglichen. Beim Auswerten:
Zeit über die Aufnahme-Meta (Pausen fallen weg), Rest-Versatz über die
Lautstärke-Kurve; die Merkmale zählen beim Sortieren (60 %) und Nachschärfen
mit; zwei Gruppen vom selben Platz werden EINE Person (NSC-Stimme des SL).
Mit Richtung reicht TitaNet klein (schneller als bisher). Liefert das Mikro
nichts Brauchbares (Immersive aus, Treiber fehlt, Kanäle stumm/gleich,
Mikro umgesteckt), läuft Teil 1 allein. Im Aufnahme-Panel steht dann
„Sitzplatz-Erkennung an (4 Kapseln)"; `data/log.txt` nennt mit „RICHTUNG …"
das Gerät oder alle Eingänge mit Kanalzahl.

**Ungeprüft – braucht Kalles echtes Mikro:** ob Windows/der SSL-Treiber die
6 Kanäle hergibt, während der Browser dasselbe Mikro aufnimmt (WASAPI wird
vor ASIO versucht); wie stark die echten Kapseln unterscheiden (Köpfe drehen
sich, Leute lehnen sich vor). Erster Test: Immersive an, 10 min aufnehmen,
`log.txt`-Zeile „RICHTUNG" und das Transkript ansehen. Paketbau: `sounddevice`
+ `_sounddevice_data` stehen in beiden .spec.

Testwerkzeug (nicht im Repo, Projektordner `recherche/sprecher-2026-11-15/`):
`gen2.py` baut die Runden (Piper über sherpa-onnx **1.13.8** – in 2.0.1 ist
die Piper-Ausgabe kaputt), `e2e.py`/`lang.py` messen mit dem echten Code.

## 2.0.11 (16.11.2026): Updater beendet nur noch die eigene App

- **Bug beim Release-Test 2.0.9:** Ein-Klick-Update in einer Testkopie hat auch
  Kalles echte App (Port 8000, anderer Ordner) beendet. Ursache bestätigt in
  `aktualisieren.py`: PowerShell verglich `$_.Path -eq '<Ordner>\…exe'` als Text.
  Die Testkopie lief unter einem Kurzpfad (`KALLEN~1`), der Updater kennt seinen
  Ordner als Langpfad → kein Treffer → Rückfall `taskkill /IM` traf **alle**
  `SunderedSkiesInitiative.exe`.
- **Jetzt:** Prozessliste mit Programmpfad über die Windows-API (`ctypes`,
  `K32EnumProcesses` + `QueryFullProcessImageNameW`; PowerShell nur noch als
  Rückfall fürs Auflisten). Pfade werden vor dem Vergleich aufgelöst
  (`GetLongPathNameW` + `realpath`: Kurz→Langname, Junctions/Symlinks) und
  normalisiert (Groß/Klein, `/` vs. `\`, doppelte/abschließende Trenner,
  `\\?\`-Präfix) – `pfad_schluessel`, `ist_eigene_app`, `eigene_pids` sind
  reine Funktionen. Beendet wird nur per PID (`taskkill /F /T /PID`).
- **Kein Rückfall nach Namen mehr.** Findet der Updater die eigene Kopie nicht,
  bittet er im Fenster: „App-Fenster schließen, dann Enter" (bis 5×), sonst
  Abbruch ohne Änderung. Lieber eine Frage mehr als eine fremde App weg.
- **Wirkt erst ab dem übernächsten Update:** das Update auf die nächste Version
  führt noch der installierte (alte) Updater aus. Bis dahin beim Testen keine
  zweite Kopie parallel laufen lassen.
- Tests: `tests/test_aktualisieren.py` (Kurzpfad, Varianten, Junction, genau
  der Fall vom 11.11.). Nur am Windows-PC prüfbar: ob `QueryFullProcessImageNameW`
  /`realpath` dort die Pfade wirklich so liefern → Release-Test mit Testkopie
  unter Kurzpfad neben laufender echter App.
## 2.0.10 (15.11.2026): Patch mit den Abschnitten darunter

Studio-Optik (PR #55), Studio-Runde 2 + 3 (PR #56) und Bedienbarkeit (PR #57).
Nur Versionsnummer + Paket. Updater unverändert (Aktualisieren aus paket-209
übernommen, nur Ordner-Spec gebaut).

## Nach 2.0.9 (15.11.2026): Bedienbarkeits-Prüfung – drei Bugs

Kalle: „Bedienbarkeit ist das oberste Gut." Ganzen Abend durchgespielt (SL
1366×768 + 5 Handys 320–390 px), Klicks und Trefferflächen gemessen. Gefixt:

- **Name im Handy-Kopf abgeschnitten:** im Kampf kommt „Runde 1" dazu – am
  360-px-Android wurde „Brannigan" zu „Branni…", am 320er „Korgo" zu „Ko…". Bei
  3–4 Bennies zeigt der Kopf auf Handys ≤ 400 px jetzt eine Münze mit „×3"
  (`mz-voll`/`mz-kurz` in `muenzenKopf`, tisch.js), Name etwas enger gesetzt.
- **Benny-Münze zu klein zum Tippen** (22 px, schmal 18 px): unsichtbar
  vergrößerte Trefferfläche über `button.muenze::after`, Optik gleich.
- **Notiz-Thema doppelt:** eigenes Thema „nsc" stand als zweiter Reiter neben
  „👤 NSC". `notizThemaWaehlen` nimmt bei gleichem Namen (Groß/klein egal) das
  vorhandene.

Test: `test_handy_kopf_name_ganz_und_thema_ohne_doppel`.

Dann Kalles „Mach alles" (Vorschläge 1–7, bei 1 Variante B), Test
`test_bedienbarkeit_runde_2026_11_15`, Bilder screenshots/bedienbarkeit-2026-11-15/gebaut/:

1. **Gegnerzug: Treffer in der Zeile** (B). Die Karte „X greift an – wen?" ist
   weg (verdeckte bei 1366×768 die Zeilen 4–9). Vier Stärke-Knöpfe schweben
   rechts in der Zeile jedes Ziels über Zustand + ⋯ (`gegnerzugZiel`,
   `gegnerzugZeileHtml`, sl.js) – Zeile bleibt gleich hoch. Angriffswerte und
   „✗ Daneben" in der Leiste (`gegnerzugLeisteHtml`). Bei „nur Offene" fehlen
   fertige Spieler in der Liste – dann über 🎯 Treffer.
2. **Startfläche bleibt bis zum ersten Austeilen** des Abends, erledigte
   Schritte mit ✓ (`startflaecheNochZeigen`).
3. **Anfrage beim SL:** „✓ Übernehmen" (grün) / „Ablehnen" statt ✓/✕ 30×21 px.
4. **⋯ an der Zeile** (und die Zustands-Zelle) öffnet das schwebende
   Rechtsklick-Menü – mit Bennies und jetzt auch Effekten. Das aufklappende
   Feld unter der Zeile (schob alles) wird nicht mehr geöffnet.
5. **Handy-Anfragen** als 2er-Raster mit 46 px hohen Knöpfen.
6. **Handy angeschlagen:** dritter Knopf „✗ Nicht geschafft" = Zug vorbei.
7. **Kampf-Baukasten:** „oder neu: Name, Anzahl, Parade, Robustheit, ＋ Dazu"
   (Enter geht auch) – legt den Typ in der Bibliothek an (gleicher Name =
   vorhandener) und setzt ihn in den Entwurf. Getipptes im Baukasten steht
   sofort im Entwurf (übersteht Server-Updates).

## Nach 2.0.9 (15.11.2026): Studio-Runde 3 – Momente + fühlbare Knöpfe

Kalle wählte „Alles (1–4)" (Bilder: `screenshots/studio-runde3-2026-11-15/`):

1. **Dein-Zug-Moment** (`app.js` `zugMoment`, aus `checkTurnNotify`): 1,5 s
   eigene Karte + „DU BIST DRAN" + Runde/Name, dann „Mein Zug". Vibration gab
   es schon (abschaltbar).
2. **Runden-Banner** (`app.js` `rundenBanner`, aus `verbindung.js` bei jedem
   Stand): „RUNDE N" schwebt 1,6 s quer über SL + Handys, wenn die Runde steigt.
3. **Treffer-Moment** (`tisch.js` `trefferMoment`): bei `art: getroffen` statt der
   kleinen Meldung groß „−1 WUNDE"/„ANGESCHLAGEN"/„AUSGESCHALTET" + Wunden-Punkte
   + wer, roter Rand, kurze Vibration. Heilung bleibt Meldung.
4. **Knöpfe fühlbar**: `:active` scale(0.97), `:focus-visible` Goldring.

Alle Momente `position: fixed`, `pointer-events: none` (blockieren keinen
Knopf), Keyframes nur opacity/transform; bei reduzierter Bewegung aus.
Test: `test_studio_runde3_momente`.

## Nach 2.0.9 (15.11.2026): Nichts springt am Handy, schnellerer Abgleich

Messung (Playwright, SL + 3 Handys, CPU 4× gedrosselt, `layout-shift`,
`longtask`, Bild-Lücken) über einen typischen Zug. Gefundene Sprünge am Handy
beseitigt (Bugs, ohne Rückfrage):

- **Dran-Leiste** eine Höhe (40 px) für „X ist dran" / „Gleich bist du dran" /
  „Du bist dran!"; bleibt im Kampf auch ohne Text stehen.
- **Zustand** (Angeschlagen, Wunden) schwebt rechts unter der Leiste
  (`.zustand-schweb`) statt als eigene Zeile über der Karte. Ohne Leiste (Ruhe)
  weiter als Zeile.
- **„Antippen zum Aufdecken"**, **Talent-Hinweise** (Joker: +2 …) und **Zug-Uhr**
  liegen auf der Karte (`.karten-buehne`) statt darunter.
- **Laufende Anfrage** als Plakette an der Ecke des Anfrage-Knopfs (`.req-offen`)
  statt eigener Zeile.
- **Reihenfolge gesperrt** (eigene Karte zu): alle Zeilen als „verdeckt" mit
  Zeile „Erst deine Karte aufdecken" statt kleinem Kasten - gleiche Höhe wie
  danach. Sind alle offen, bleibt die Trennzeile („Alle Karten liegen offen").
- `.mein-platz` feste Höhe.
- **Abgleich** (`render.js`): gleiche Teilbäume (`isEqualNode`, ohne
  Formularfelder) werden übersprungen → am gedrosselten Handy ~halb so viel
  Rechenzeit pro Server-Update (40-55 → 20-25 ms).

- Kleinkram aus dem Rundgang: ✎ wird überall zum Linien-Stift (`symbole.js`),
  „ROBUSTHEIT" in den Werte-Kacheln läuft am kleinen Handy nicht mehr über.

Bewusst geblieben: Wechsel auf „Mein Zug", Reiterwechsel, Kampf beenden
(Ansicht wechselt), Zonen-Panel wächst, wenn Figuren umziehen.
Test: `test_handy_springt_nicht_bei_aufdecken_dran_und_zustand`.

## Nach 2.0.9 (14.11.2026): Studio-Runde 2 – Dialoge, Meldungen, Ladebild, Verbindung

Kalle wählte „Alles" (Bilder: `screenshots/studio-runde2-2026-11-14/`, gebaut
unter `…/gebaut/`):

- **Dialoge** (`dialoge.js` `dialogKopf`): erster Absatz/erste Zeile = Titel,
  Rest = Erklärung (`.app-dialog-text`), Symbol-Kachel links (Emoji vorn im
  Text → Symbol; `art`: gefahr/frage/hinweis). Lange Ein-Absatz-Fragen werden
  am ersten „? " geteilt. Für neue Rückfragen: „Titel?\n\nErklärung".
- **Meldungen** (`toast` in sl.js): Symbol + Farbe je Art (●=Aufnahme rot,
  ✓/■=grün, „nicht/kein/fehl"=Warnung, sonst Hinweis). SL unten rechts.
- **Ladebild** in `index.html` innerhalb von `#app` – das erste Zeichnen
  ersetzt es. Pille oben solange aus.
- **Verbindung kurz weg**: Leiste unten (Spiel bleibt sichtbar), ab 25 s / auf
  Mobilfunk wie bisher das Blatt mit Prüfpunkten, jetzt unten. Keine zweite
  „Getrennt"-Pille mehr.
- **Leerer Bogen**: Symbol, ein Satz, „Werte eintragen" + „📷 Foto vom
  Papierbogen" (öffnet direkt den Foto-Reiter, `data-reiter` an
  `bogen-bearbeiten`).
- **Übergänge**: Dialog/Menü/Panel/Anfrage blenden 140–200 ms ein, nur
  opacity/transform; `prefers-reduced-motion` schaltet sie ab.
- Nebenbei: roter Knopf auf Pergament hatte dunklen Text auf Dunkelrot → hell.

Test: `test_studio_runde2_dialog_meldung_ladebild_leerer_bogen`; Foto-Test
angepasst (leerer Bogen hat jetzt 2 Knöpfe).

## Nach 2.0.9 (14.11.2026): Studio-Optik – Schrift, Symbole, Beitritt, Startfläche

Kalle: „Soll hochwertig wirken und professionell, wie von einem Entwickler-Studio."
Gewählt aus 7 Vorschlägen: 1A + 2 + 3A + 4 + 5 + 6 + 7 (Bilder:
`screenshots/studio-2026-11-14/`, gebaut unter `…/gebaut/`). Nicht gewählt:
1B (Fraunces statt Cinzel), 3B (Beitritt schlicht mit App-Symbol).

- **1A Schrift** mitgeliefert in `web/static/schrift/` (Inter 400–700 für Text,
  Cinzel 600/700 für Überschriften, Panel-Köpfe, Wortmarke; OFL, `LIZENZ.txt`).
  Offline – am Spieltisch gibt es kein Internet. CSS-Variablen `--schrift`,
  `--schrift-titel`; Klasse `.wortmarke`.
- **2 Linien-Symbole** statt Emoji: `web/static/symbole.js` (Lucide, ISC) VOR
  `app.js`. `symboleEinsetzen(html)` tauscht ein Emoji direkt hinter einem
  öffnenden Tag gegen ein SVG – läuft in `domAbgleichen` und `el()`, also für
  alles, was gezeichnet wird. Emoji mitten im Text, in Attributen, in
  `<textarea>` bleiben. Ausnahme Notiz-Themen (`notiz-chip/-reiter`,
  `data-emoji`): dort wählen Spieler ihr Emoji selbst. Neues Emoji in einem
  Knopf → in `SYMBOL_ZU` eintragen, sonst bleibt es bunt.
- **3A Beitritt am Handy**: Kartenkunst (`rueckseite.svg`) als Bühne mit fester
  Höhe + Wortmarke, Formular als Karte, Verbindungstipp eine Zeile.
- **4 Startfläche** (`startflaecheHtml` in sl.js) bei leerem Tisch: Einladen
  (QR groß) / Kampf vorbereiten / Abend starten.
- **5 ☰ Mehr** in Gruppen Spiel/Daten/Hilfe, Zeilen `.km-zeile` ohne Rahmen.
- **6 SL-Kopfleiste**: Logo + Wortmarke + „Spielleiter", Punkt „N Handys
  verbunden" (`handysKopfHtml`, feste Mindestbreite) statt Pille; die Pille
  zeigt beim SL nur noch Getrennt/Verbinde-neu. Knöpfe als Gruppe.
- **7 Panels** beim SL hell, runde Ecken, weicher Schatten (`--flaeche`,
  `--schatten-farbe`; dunkle Skins behalten ihre Panel-Farbe). Maße gleich.

Neuer Test `test_studio_optik_schrift_symbole_startflaeche`.

## Nach 2.0.9 (14.11.2026): Zwei kleine Optik-Bugs beim SL

Gefunden bei der Vorschlagsrunde „Studio-Optik" (Bilder im Projektordner unter
`screenshots/studio-2026-11-14/`, noch nichts davon gebaut):

- **„Verbunden"-Pille stand mitten auf der schwebenden Anfrage.** Die Pille
  liegt außerhalb von `#app`, `.wrap` bildet eine eigene Stapel-Ebene – der
  höhere z-index der Anfrage half deshalb nicht. Jetzt: Pille ausgeblendet,
  solange eine Anfrage schwebt UND die Verbindung steht (getrennt bleibt sie
  sichtbar). Test in `test_sl_anfrage_und_kampfknoepfe_schieben_nichts`.
- **☰ Mehr: „Sicherung importieren" größer als die anderen Einträge** (ist ein
  `<label>` für das Datei-Feld, kein Knopf) – jetzt gleiche Schrift/Polsterung.

## 2.0.9 (11.11.2026): Patch mit dem Abschnitt darunter

Nur Versionsnummer + Paket. Updater unverändert (Aktualisieren aus paket-208
übernommen, nur Ordner-Spec gebaut). Rauchtest der .exe auf Port 8001 mit eigenem
data-Ordner (Start mit umgeleitetem stdin „z“, weil Kalles App 8000 hält).

## Nach 2.0.8 (11.11.2026 abends): Kampf beenden, schlanke Handy-Liste, beim SL rückt nichts mehr

Kalles Wahl aus der zweiten Vorschlagsrunde des Tages: **1A, 2, 4** – dazu die
Ansage: „allgemein, vor allem beim SL, soll nichts mehr geschoben werden".
Nicht gewählt (nicht neu vorschlagen): 1B (Kampf-beenden-Dialog mit Haken),
3 (leere Zonen-Bahnen am Handy als dünne Streifen).

- **🏁 Kampf beenden (1A).** Ein Knopf mit Text im Kampf-Panel statt der zwei
  Symbole ⟲ und 🧹. Neue Server-Aktion `end_combat`: Gegner und Verbündete weg,
  Karten eingesammelt, Runde 0 – Spieler bleiben **im Spiel** (nicht pausiert),
  zurück in der Startzone. Dadurch zeigen die Handys sofort „Gerade kein Kampf".
  Das alte `clear_all` (pausiert alle) gibt es als Aktion weiter, hat aber
  keinen Knopf mehr; „🌙 Abend beenden" nutzt jetzt auch `end_combat`.
  ⟲ (nur Karten einsammeln, Gegner bleiben) steht unter ☰ Mehr.
- **Handy-Reihenfolge (2).** Eine Zeile je Figur: Zonen-, WC-, „Verbündet"- und
  Benny-Abzeichen der anderen sind am Handy weg (`combatantRow`, `handy`).
  Joker, Talente, Wunden und Zustände bleiben.
- **Anfragen schweben (4).** `renderRequestsPanel` baut kein Panel mehr,
  sondern eine Karte oben in der Mitte (`.anfragen-schweb`, `position: fixed`).
  Der Panel-Schlüssel `requests` bleibt leer bestehen, damit gemerkte
  Anordnungen weiter passen.
- **Beim SL rückt nichts mehr.** Mit einem Skript nachgemessen (Position aller
  Zeilen vor/nach jedem Ereignis). Was vorher schob und jetzt fest ist:
  - „🧹 N entfernen" und „🩹 Alle heilen" waren eigene Zeilen über den Knöpfen →
    jetzt kleine Knöpfe IN der Knopfzeile (feste Höhe, kein Umbruch).
  - Die Zeile „Vorbereitet: … ▶ Starten" kam und ging mit jedem Kampf → steht
    jetzt in derselben Knopfzeile. Darum sind die Beschriftungen kürzer
    („Austeilen", „Neue Runde austeilen", „⚔ Kämpfe").
  - Pille „✓ Runde beendet" unter den Knöpfen → weg, steht in der Leiste unten.
  - Filter „nur Offene" machte die Überschrift 9 px höher → feste Höhe.
  - Zeilen der Reihenfolge waren 49/51/53 px je nach Abzeichen → alle 54 px.
  - „✓ erholt"/🪙 in der Zeile der aktiven Figur → nur noch in der Leiste unten.
  - Leiste unten: „Zug bestätigen" ist schmaler als „Freigeben + Weiter",
    🎯 Treffer/Heilung sprangen seitlich → feste Breite/Höhe.
  - Panel-Kopf mit/ohne ⓘ 1 px Unterschied → feste Höhe.
  Bleibt (liegt in der Sache): die Reihenfolge sortiert sich beim Austeilen neu,
  und das Zonen-Board wird niedriger, wenn eine Bahn eine Token-Zeile verliert.
  **Regel für Neues:** nichts einbauen, das bei einem Ereignis aufklappt und
  Inhalt wegschiebt – schwebend oder mit festem Platz bauen.
- **🩹 Alle heilen außerhalb des Kampfes** (Kalle, gleicher Abend): steht ohne
  Kampf immer in der Knopfzeile, ausgegraut wenn niemand verletzt ist (kommt
  und geht also nicht). Im Kampf weiter nur, wenn kein Gegner mehr steht.
  „⚔ Kämpfe verwalten" ist dafür in dieser Zeile nur noch das Symbol ⚔.
- Tests: `test_kampf_beenden_tisch_wie_am_anfang` (Server),
  `test_kampf_beenden_handys_sofort_ruhig`,
  `test_sl_anfrage_und_kampfknoepfe_schieben_nichts`,
  `test_handy_reihenfolge_eine_zeile` (Browser).

## 2.0.8 (11.11.2026): Patch mit der Design-Runde

Bündelt PR #52 (die zwei Abschnitte unten). Dazu ein Updater-Fix aus dem
2.0.7-Rauchtest, der nur lokal lag: `selbst_tausch_starten` startet das
Tausch-Skript ohne `DETACHED_PROCESS` (nur `CREATE_NO_WINDOW`), sonst öffnete
jedes tasklist/find im Skript ein eigenes sichtbares Fenster und es hing.

## Nach 2.0.7 (11.11.2026): Design-Runde – Kopfleiste, Reiter, Benny sofort

Kalle: „weitere Verbesserungen am Design, Vereinfachungen?" Sechs Vorschläge
mit Bildern (Projektordner `screenshots/design-2026-11/`), Kalle wählte 1B,
2C, 3, 4, 5. Nicht gewählt und nicht neu vorschlagen: 6 Joker gibt jedem Held
einen Benny (Setting-Regel „Joker's Wild").

- **6 und 9 unterstrichen (1B)** – `rangStrich` in `cards.js`, beide Ecken,
  auch die Badge-Ecke der Porträtkarten. Die untere Ecke steht auf dem Kopf,
  dort las man 6 als 9.
- **Feste Kopfleiste am Handy (2C)** – `handyKopfHtml` (spieler.js): Bild,
  Name, Bennies, Runde fest oben. Die „Verbunden"-Pille ist im Normalfall weg,
  der Punkt am Bild zeigt die Verbindung (`body[data-verbindung]`, gesetzt in
  `setStatus`); bei Ärger kommt die Pille unter der Leiste hervor. Vorher
  schien beim Scrollen der Inhalt hinter der Pille durch, und die volle
  Statusleiste fing oben Tipps ab. „✓ Gesund" steht nicht mehr als
  Dauerzeile da; Zustände (angeschlagen, Wunden …) als Zeile unter den Reitern,
  nur wenn etwas ist. `body.mit-kopf` nur nach dem Beitritt.
- **Reiter am Handy (5)** – ⚔ Kampf (Karte, Reihenfolge, Zonen), 📜 Bogen,
  📝 Notizen, ✉ Post; was der SL im 🎛 ausschaltet, fehlt. Gemerkt in
  `localStorage.handyReiter`. Reiter + Dran-Leiste kleben zusammen unter der
  Kopfleiste (`.handy-oben`). Der Daumen-Knopf unten gilt auf jedem Reiter;
  „Karte aufdecken" holt den Kampf-Reiter nach vorne. In der Kurzansicht
  „Mein Zug" keine Reiter. Das ⚙ sortiert nur noch Reihenfolge/Zonen im
  Kampf-Reiter. Keine „neu"-Zahl am ✉ (jede Nachricht kommt ohnehin als Banner).
- **Benny sofort (3)** – `_do_request` kind `benny` zieht direkt ab (nur −1,
  nur Wild Card mit Vorrat, nur mit 🎛 Bennies), SL sieht eine Einblendung
  („… gibt einen Benny aus (noch 2)") statt ✓/✕. Geht auch bei abgeschalteten
  Anfragen. Münzen oben antippen oder „Etwas anfragen → Benny" fragen einmal
  nach. Die Hausregel „Benny an den SL-Pool" greift weiter.
- **Ein Knopf „📜 Mein Charakter" (4)** – bei leerem Bogen statt „Bogen
  ausfüllen" + „Foto vom Papierbogen"; das Foto ist der Reiter 📷 im Bogen.

Nebenbei: `test_update_hinweis_einmal_als_dialog_dann_knopf` setzte einen
Titel ohne Strich – seit dem Kleinfix in 2.0.7 (Titel auf den Teil hinter dem
Strich kürzen) blieb er leer, Test rot. Titel im Test jetzt wie ein echter.
Tests: `tests/test_durchleuchtung.py` (Benny), `tests/browser/test_design.py`
(Kopfleiste, Reiter, 6/9); Browser-Tests nutzen `Seite.reiter(...)`.

## Nach 2.0.7 (11.11.2026): „Karte aufdecken" verschwindet sofort

Beim Durchsehen fürs Design gefunden: Nach dem Tipp auf „🂠 Karte aufdecken"
blieb der Knopf ~3 s stehen (Neuzeichnen ist während der Dreh-Animation
gesperrt, `App.revealLockUntil`), darüber „Deck erst deine Karte auf", obwohl
die Karte schon offen lag. `revealBigCard` blendet die Daumen-Leiste jetzt
sofort aus (`.daumen-leiste.weg`, nur Deckkraft). Test:
`test_aufdecken_knopf_verschwindet_sofort`.

## 2.0.7 (11.11.2026): Release mit Update-Hinweis, Ein-Klick-Update, Durchleuchtung

Bündelt PR #50 (Aktualisieren.exe tauscht sich selbst aus, Limit-Meldung) und
PR #51 (die zwei Abschnitte unten). Rauchtest am Windows-PC: Testkopie mit
SWI_NEUESTE_VERSION=9.9.9 und START-HIER auf 2.0.5 → „⬆ Jetzt aktualisieren"
beendete die App, holte 2.0.6 von GitHub, tauschte (auch den Updater selbst)
und startete die App nach ~20 s wieder. Kleinfix dabei: SWI_NEUESTE_TITEL wird
wie ein echter Release-Titel auf den Teil hinter dem Strich gekürzt.
Erstes Update aus 2.0.6 läuft noch von Hand (2.0.6 kennt den Knopf nicht).

## Nach 2.0.6 (10.11.2026): Gewählte Ideen aus der Durchleuchtung

Kalle wählte nach Bildern (Mockups in der echten Optik): I1-C, I2, I3, I4
(neueste zuerst), I9-A, V2 **ohne** Löschen („Ton nicht löschen, aber anzeigen
wie viel Speicher es braucht"), V3. Nicht gewählt und nicht neu vorschlagen:
I5 Erschöpfung, I6 Machtpunkte, I7 Glutwahn, I8 Spieler führt Verbündeten.

- **Update-Hinweis (I1)** – `server/update.py`, `web/static/update.js`. Die App
  fragt beim Start einmal im Hintergrund nach der neuesten Version (über
  `aktualisieren.neueste_version`, ohne Internet passiert nichts). SL sieht
  einmal je Version einen Dialog, danach den Knopf „⬆ Version X da" in der
  Kopfleiste. Nie mitten im Kampf oder in der Aufnahme von selbst. „Jetzt
  aktualisieren" sichert, startet `Aktualisieren.exe --auto`; die beendet die
  App, tauscht und startet sie wieder (`app_starten`, ohne zweites Fenster –
  das alte lädt sich über `veraltetNeuLaden` neu). Während einer Aufnahme
  gesperrt. Ohne Aktualisieren.exe (Entwickler-Start) nur der Link.
  Zum Ansehen ohne Release: `SWI_NEUESTE_VERSION=9.9.9` vor dem Start setzen.
  **Am echten Windows noch nicht gelaufen** (Start der .exe, Neustart der App).
  Der Updater einer älteren Installation kennt `--auto` nicht: er fragt dann
  wie bisher „Jetzt beenden? (j/n)" und startet die App nicht selbst. Ab der
  Version mit diesem Stand zieht die App den neuen Updater beim Start nach.
- **Handy bleibt wach (I2)** – `web/static/wach.js`, `wach.mp4`. Solange
  gekämpft wird (Runde > 0). Ohne https gibt es am Handy kein
  `navigator.wakeLock`; dann läuft ein stilles 32×32-Video (4 KB, mit stiller
  Tonspur – ohne die zählt es am iPhone nicht). Start beim ersten Tipp.
  Schalter im ⚙ („☀ Bildschirm anlassen …"), Standard an.
  **An echten Handys (iPhone + Android) noch prüfen.**
- **🌙 Abend beenden (I3)** – `abendBeenden` in `aufnahme.js`. Knopf im
  Aufnahme-Panel, solange aufgenommen wird: Aufnahme beenden, Kampf abräumen
  (`clear_all`), Sicherung (`POST /api/sicherungen/jetzt`), je mit Haken. Die
  genaue Mitschrift startet nach dem Ende der Aufnahme ohnehin von selbst.
- **📖 Chronik (I4)** – `protokoll.js`. Alle Abende am Stück, neueste zuerst,
  Kapitelnummern ab dem ersten Abend. Handy: „Alles am Stück lesen" im 📜.
  SL: „📖 Chronik" im Protokoll-Panel, sieht auch Unfreigegebenes, „🖨 Drucken /
  PDF" (`body.chronik-druck` + `@media print`, sonst druckte Strg+P überall
  anders). Der Titel aus „# Titel" im Text wird nicht doppelt gezeigt.
- **📷 Foto vom Papierbogen (I9)** – eigener Reiter im Bogen (`bogen.js`),
  Feld `bogen.foto` (nur eigene Uploads, `BOGEN_FOTO`). Wird sofort
  gespeichert, 2400 px Kante. Sichtbar wie der Bogen (selbst, SL, Mitspieler).
  Zählt beim Bilder-Aufräumen und in der Sicherung mit.
- **Speicherplatz (V2)** – eine Zeile unter den Aufnahmen: Aufnahmen,
  Sprachmodelle, frei auf der Platte; Warnung unter 2 GB. Kein Löschen.
- **Beenden-Nachfrage (V3)** – Rechtsklick → Beenden fragt (Windows-Fenster,
  „Nein" vorbelegt), wenn eine Aufnahme wirklich läuft oder pausiert ist
  (`run.beenden_warnung`). Bei laufendem Kampf nicht: der ist gespeichert.

Tests: `tests/test_ideen.py`, `tests/browser/test_ideen_browser.py`.

## Nach 2.0.6 (10.11.2026): Durchleuchtung – 4 Bugs, Sicherung vollständig

Kalle: „nochmal alles durchleuchten". Code gelesen (Server, Updater, Aufnahme,
Verbindung), SL + 3 Handys im Browser durchgespielt. Liste mit Ideen im
Projektordner `recherche/durchleuchtung-2026-11-10.md`. Gefunden und behoben
(Tests: `tests/test_durchleuchtung.py`):

- **↶ löschte einen am Handy angelegten Charakter** samt Bogen und Notizen
  (auch auf der Platte): `_restore` holt die Charakterliste von VOR der letzten
  SL-Aktion zurück, `charakter_anlegen` war aber kein Rückgängig-Schritt.
  Ebenso nahm ↶ Talente/Glück und das Bild zurück, die ein Spieler selbst
  gesetzt hatte. Jetzt trägt `Game._in_verlauf` alles, was Spieler an ihrem
  Charakter pflegen, auch in die Rückgängig-Stände ein. Das Bild vom Handy
  läuft über `bild_vom_spieler` (kein Rückgängig-Schritt mehr). Wer nach dem
  zurückgeholten Stand beigetreten ist, behält seine Figur
  (`_verbundene_behalten_figur`) statt wieder vor der Beitrittsseite zu stehen.
- **Anfragen vom Handy ungeprüft:** Beschriftung beliebig lang (reiste in jedem
  Update an alle), `detail` ohne Formprüfung – eine kaputte Anfrage ließ sich
  beim SL nur ablehnen. Jetzt `Game._anfrage_sauber` (nur bekannte Arten,
  kleines flaches Objekt, Beschriftung 120 Zeichen), höchstens 40 offene.
- **Fremder Host-Name galt als SL:** `_is_loopback` prüfte nur Absender-IP und
  Origin. Per DNS-Rebinding (fremde Seite zeigt mit ihrem Namen auf 127.0.0.1)
  wären Sicherung und Aufnahmen lesbar gewesen. Jetzt muss auch der Host-Kopf
  localhost/127.0.0.1 sein.
- **Sicherung unvollständig:** Export enthielt nur 4 Einstellungen. Jetzt alle
  (Spielmodus 🎛, Hausregeln, Ton, Kartenrückseite samt Bild) und die gemerkten
  Stimmen (`stimmprofile`). Alte Sicherungen lassen die neuen Schalter in Ruhe.
- **Aktualisieren beendete jede laufende Kopie** (`taskkill /IM`), auch aus
  einem anderen Ordner. Jetzt gezielt per Pfad (PowerShell, `app_beenden`),
  taskkill nur noch als Rückfall. Am echten Windows prüfen.

## 2.0.6 (09.11.2026): App wirkt wie ein Programm (kein Tab, kein schwarzes Fenster)

Kalle: „mehr als festes Programm statt HTTP". Varianten A/B/C gezeigt
(Projekt-Ordner `screenshots/programm-fenster/`), **B gewählt, C gemerkt**.

- **SL-Fenster:** `server/fenster.py` öffnet Edge/Chrome im App-Modus
  (`--app=URL`): eigenes Fenster ohne Adressleiste/Tabs, eigenes Symbol in der
  Taskleiste. Standard-Browser zuerst (dort liegt die Mikrofon-Freigabe), sonst
  Edge, sonst Chrome, sonst normaler Tab. Normales Browser-Profil, kein eigenes
  → Kumpel-Laptops bleiben unverändert.
- **Kein schwarzes Fenster:** .spec `console=False` + `icon=web/static/app.ico`.
  Stattdessen Symbol neben der Uhr (pystray, neu in requirements.txt):
  Fenster öffnen (Doppelklick), Handy-QR-Code (`/static/beitritt.html`),
  Ordner mit Spielstand/Log, Beenden. Fenster zu = Handys spielen weiter.
  Ohne Konsole sind stdout/stderr None → `fenster.ausgaben_umleiten()` VOR
  uvicorn (sonst Absturz an `isatty`). Fehler beim Start → Windows-Meldung.
  „Läuft bereits" fragt nicht mehr, sondern öffnet das Fenster wieder (zweite
  Kopie nur noch per Konsole/`python -m server.run`).
- **Start-Warnungen** (OneDrive, schreibgeschützter Ordner) standen nur in der
  Konsole → jetzt `startHinweise` in `/api/info` (nur SL) und einmal als Dialog.
- **Symbol** `web/static/icon.svg` (+ PNGs, `app.ico`, `apple-touch-icon.png`
  ohne Transparenz, sonst schwarze Ecken am iPhone), `manifest.json`.
- **Handy „Als App"** (`als-app.js`, Variante 2): einmaliger Streifen nach dem
  Beitritt + Knopf im ⚙, Anleitung iPhone/Android. Name „Sundered Skies",
  frei änderbar. iPhone öffnet dann ohne Safari-Leiste (eigener Speicher →
  einmal Charakter wählen); Android nur Verknüpfung (Vollbild braucht HTTPS).
  Das Symbol merkt sich die IP → feste IP im Router empfohlen.
- **Am echten Windows prüfen:** Taskleisten-Symbol des App-Fensters,
  Tray-Menü, Beenden, Mikrofon im App-Fenster.
- **Gemerkt (C):** pywebview-Eigenfenster (✕ = App aus, +~10 MB; Mikrofon und
  Downloads im WebView2 erst testen).

## Nächste Version: Updater-Limit nachgeschärft

Kalle bekam trotz 2.0.5 wieder „Keine Verbindung … 403 rate limit exceeded“.
Grund: Ein alter Updater (vor 2.0.5) fragt nur die API; der neue Updater kommt
erst mit dem nächsten App-Start nach einem Update an (`updater_nachziehen`) –
aus einem alten Stand holt man 2.0.5+ also einmal per Zip von Hand. Zusätzlich:
- Scheitert nur die Größen-Probe des Zips (nicht 404), nicht mehr auf die API
  ausweichen (dort sitzt das Limit); Größe liefert der Download.
- 403/429-Limit sagt nicht mehr „Keine Verbindung“, sondern „GitHub-Limit, in
  einer Stunde nochmal oder Zip von releases/latest holen“.
- **Updater tauscht sich jetzt selbst** (Kalle: „über Aktualisieren.exe soll
  ALLES geupdatet werden“): nach dem Update startet er unsichtbar ein kleines
  cmd-Skript, das wartet, bis sein Fenster zu ist, und dann `*.neu` einsetzt
  (alt beiseite → neu rein → alt löschen; scheitert es, alt zurück).
  `updater_nachziehen` beim App-Start bleibt Rückfall. Echter Test unter
  Windows in CI (`test_updater_tauscht_sich_selbst_nach_dem_schliessen`).
  Greift erst ab dem Updater dieser Version – alte Updater kommen weiter über
  den App-Start.

## 2.0.5 (09.11.2026): Aktualisieren ohne GitHub-Abfrage-Limit

Kalle bekam beim Aktualisieren „HTTP Error 403: rate limit exceeded“. Die
GitHub-API erlaubt ohne Anmeldung nur 60 Abfragen pro Stunde je
Internetanschluss. `aktualisieren.py` liest die Version jetzt über den Link
`releases/latest` (Weiterleitung auf den Tag) und lädt von
`releases/download/<tag>/<zip>`; die API ist nur noch Rückfall (PR #48).

## 2.0.4 (09.11.2026): Notiz löschen fragt nach

Kalle: „Notiz löschen braucht ne sind sie sicher frage." Bisher löschte 🗑
sofort, nur mit ein paar Sekunden „↶ Rückgängig" – am Handy übersieht man
das leicht, und eine Gruppennotiz ist dann für alle weg.

- `notizLoeschen` (spieler.js) fragt jetzt mit `frage(…, "Löschen", true)`,
  zeigt den Notiztext (gekürzt auf 80 Zeichen), bei 👥 Gruppennotizen den
  Zusatz „verschwindet für alle". Gilt auch für „leer gespeichert = löschen".
- Das „↶ Rückgängig" bleibt als zweites Netz.
- Browser-Test `test_notiz_bearbeiten_suchen_loeschen` prüft Abbrechen
  (Notiz bleibt) und Löschen.

## 2.0.4 (09.11.2026): 🎛 Spielmodus + 📖 Anleitung für den SL

Kalle: „kleine Hilfe für den SL, was alles möglich ist" und „Spielmodi – was
wir alles verwenden möchten, mit Toggle (angreifen oder ohne: nur Karten
austeilen für Reihenfolge und wo ist wer)". Varianten mit Bildern
(`screenshots/spielmodi-hilfe/`), gewählt **A + A**. Nicht gewählt: nur
Schalterliste ohne Vorlagen (B), ein einziger Umschalter (C), Abend-Fahrplan
mit Haken, Rundgang mit Spotlight.

- **🎛 „Was nutzen wir heute?"** (Knopf oben in der Kopfleiste zeigt den
  Modus, auch ☰ Mehr, und ein Link in ⋯ → ⚙): Kacheln *🃏 Nur Reihenfolge* /
  *⚔ Voller Kampf* / *✎ Eigene Auswahl* + Einzelschalter. Kampf: Zonen,
  Zug-Uhr, Angreifen & Treffer, Wunden & Angeschlagen, Zusatz-Zustände,
  Bennies, Anfragen. Abend: Aufnahme & Protokoll, Notizen, Nachrichten,
  Charakterbögen, Regel-Spickzettel. Karten sind immer an.
- Vorlagen setzen nur ihre Schalter (Zug-Uhr und „rund um den Abend" bleiben).
  „Eigene Auswahl" = passt zu keiner Vorlage.
- Server (`game.py`): `FUNKTIONEN`, `funktionen` in settings.json und im
  Zustand, Aktion `set_funktionen {werte}`. Zustände/Anfragen laufen über die
  alten Felder `conditionsEnabled`/`requestsEnabled`. Treffer ohne Wunden geht
  nicht: Wunden aus → Angreifen aus, Angreifen an → Wunden an. Angreifen aus
  räumt offene Angriffe weg und lehnt neue ab. Zug-Uhr aus: `_uhr_ab_jetzt()`
  liefert None, der Zug endet nur per ✓/Weiter. **Kein Spielzug**: kein Undo,
  keine „erste Aktion" – sonst verlöre, wer vor „Fortsetzen" umschaltet, den
  gespeicherten Kampf.
- Client: `funktionAn(name)` (app.js), TV `tvAn`. Ausgeschaltet = nur
  ausgeblendet (Wunden, Bennies, Notizen bleiben gespeichert): Panels
  (`PANEL_BAU`), Leiste (Treffer/Heilung/Gegnerzug/Erholen), Wunden-Spalte,
  😵/☠ auf Karten, Bennies (Pills, Münzen, Kontextmenü), Handy-Bereiche
  (`bereichAn`), „Mein Zug" ohne Bögen, Regeln-Knöpfe, Tasten T/H/Z, TV
  (Zonen, Wunden, Uhr). Läuft eine Aufnahme, bleibt ihr Panel trotz „aus".
- **📖 Anleitung** (`modi.js`, ☰ Mehr): Kapitel links, nummerierte Schritte
  rechts, Tipp-Kasten. Kapitel/Schritte mit `f` erscheinen nur, wenn der Teil an
  ist; Kapitel „⌨ Tasten" nutzt `tastenTabelleHtml()` (sl.js).
- Tests: `tests/test_funktionen.py`, `tests/browser/test_modi.py`.

## 2.0.3 (07.11.2026): Aufnahme pausieren und fortsetzen

Kalle: „Aufnahme stoppen und fortsetzen button?" Drei Varianten gezeigt
(`screenshots/aufnahme-pause/` im Projektordner), gewählt **B + Erinnerung**:
- **⏸** oben neben 📌 Merken und **⏸ Pause** im Aufnahme-Panel. In der Pause
  steht oben „Pause 0:42:11" (Warnfarbe, Quadrat statt Punkt) mit
  **▶ Weiter**, im Panel „▶ Weiter aufnehmen" / „■ Aufnahme beenden". 📌 gibt
  es in der Pause nicht (Server lehnt Marken in der Pause ab).
- Nach 15 min Pause: „Pause seit 16 min", Pille glimmt (fester Schein auf
  `::after`, nur opacity) – sonst spielt man nach der Pizza ohne Aufnahme weiter.
- Technik: `MediaRecorder.pause()/resume()` – EINE Tondatei, die Pause fehlt
  darin (Chromium macht keine Lücke, im Browser-Test mit av nachgemessen),
  EINE Mitschrift, „genau" wartet weiter aufs ■ Beenden (Aufnahme bleibt
  aktiv). Vor dem Anhalten `requestData()`, damit live nichts hängt.
- Server (`aufnahme.py`): `pausen` [[von, bis]] in der Aufnahme-.json,
  `POST /api/aufnahme/pause {an}`. `ton_ms()` rechnet Wanduhr → Stelle im Ton
  ohne Pausen; Marken, Kampfzeiten, Züge und `dauerMs` laufen darüber – sonst
  lägen sie nach einer Pause um deren Länge zu spät im Transkript. Live-Zeilen
  kommen schon in Ton-Zeit. Der Prompt nennt die Pausen („PAUSEN … bei
  01:12:30 (25 min)").
- Seite in der Pause neu geladen: wie bisher „Weiter aufnehmen" = neue
  Aufnahme, die alte ist sauber beendet.
- Tests: `tests/test_aufnahme.py` (Zeiten, Beenden in der Pause),
  `tests/browser/test_aufnahme_pause.py` (echter MediaRecorder, Oszillator als Mikro).

## 2.0.2 (06.11.2026): Kampf aus Text (Gemini & Co.) einfügen

Kalle: der SL will Kämpfe unterwegs (auch aus dem Auto diktiert) mit Gemini
erstellen und erst am Spielabend in die App holen. Varianten mit Bildern
(`screenshots/kampf-import/`): A Einfügen, B Textdatei, C OneDrive-Ordner -
gewählt **A + B**. Nicht gewählt: C (Kampf-Ordner, der automatisch gelesen wird).

- **Format** (`server/kampf_import.py`): `KAMPF:`, `GEGNER:` (oder
  `VERBÜNDETER:`), `ANZAHL:`, optional `ZONE:`. Mehr braucht es nicht (Kalle:
  „nur Wolkenpirat, Anzahl 4 – Parade & Co. entscheidet man später").
  Optional verstanden: NOTIZ, WILDCARD, PARADE, ROBUSTHEIT „8 (2)", PANZER,
  VERDECKT, TALENTE, WERTE. Gnädig gelesen: Groß/klein, Markdown/Sternchen,
  KI-Geplauder davor, ohne Doppelpunkt („Gegner Wolkenpirat"), mehrere Felder
  in einer Zeile (`;`/`,`), „Wolkenpirat ×4". **Kurzform** ganz ohne
  Schlüssel (Kalle: „kampfpirat 3, Chefpirat 1, orks 2"): Stücke „Name Zahl"/
  „Zahl Name" je Komma/Zeile/„und"; greift nur, wenn irgendwo eine Zahl steht
  (sonst wäre KI-Geplauder ein Gegner); Name ohne KAMPF-Zeile = Aufzählung der
  Gegner. Verdeckt in Kurzform: „Chefpirat 1 verdeckt", „Chefpirat (verdeckt)"
  oder Zeile „verdeckt: Chefpirat, Kapitän". Unbekannte Zeilen bei einem
  Gegner landen in seinen Spielwerten. Mehrere KAMPF-Zeilen = mehrere Kämpfe.
- **Werte aus der Bibliothek**: gleichnamige Vorlage (Groß/klein egal) liefert
  Parade/Robustheit/Spielwerte/Bild/Glück; was der Text nennt, gewinnt und
  frischt die Vorlage auf (Leeres löscht nie). Häkchen „Neue Gegner in die
  Bibliothek" legt Unbekannte als leere Vorlage an. Charaktere: alle,
  Nahbereich (wie neuer Kampf im Baukasten).
- **Oberfläche** (`sl.js`): Bibliothek → Kämpfe „📋 Aus Text einfügen" +
  Ablage „📄 Textdatei hierher ziehen / Datei wählen"; im leeren Baukasten ein
  Hinweis. Dialog mit Live-Vorschau (Server `POST /api/kampf-import/vorschau`,
  nur SL), „✨ Anleitung für die KI kopieren" bzw. als .txt fürs Handy
  (`GET /api/kampf-import/anleitung`).
- **Bug gefunden & behoben**: Bibliothek pflegen (Gegner/Verbündete/Kämpfe
  anlegen, ändern, löschen) zählte als „erste Aktion" und warf das
  „Fortsetzen?" weg - wer am Abend erst den Kampf einfügt, hätte den
  gespeicherten Kampf verloren. Jetzt `BIBLIOTHEK_AKTIONEN` in `game.py`:
  solange die Frage offen ist, kein Ende der Frage und kein Rückgängig-Schritt.
- Tests: `tests/test_kampf_import.py`, Browser `test_kampf_aus_text_einfuegen_und_datei`.

## 2.0.2 (05.11.2026): Prüfung des bisher Ungeprüften – 4 Lücken zu

Kalle: „Überprüfe das, was du noch nicht überprüft hast. Stelle alles in
Frage." Angesehen: Updater, Auto-Sicherung/Zurückholen, Aufnahme-/Modell-
Pipeline, .spec, Server-Schnittstellen, Wiederbeitritt, Langzeit-Grenzen.
Gefunden und behoben (Tests: `tests/test_pruefung.py`):

- **Jede Datei des Laptops war für Handys lesbar:** `/uploads/{name}` prüfte nur
  auf „..". Unter Windows ersetzt pathlib bei `ordner / "C:\…"` den ganzen Pfad
  → `/uploads/C:%5CUsers%5C…` lieferte beliebige Dateien. Jetzt nur noch
  Bildnamen wie beim Hochladen (`UPLOAD_NAME`).
- **Fremde Figur per Spieler-ID übernehmbar:** Die Spieler-IDs aller stehen im
  Zustand jedes Handys. Wer im Browser die eigene gegen eine fremde tauschte,
  wurde dieser Spieler – mit dessen Geflüstertem und privaten Notizen. Jetzt
  bekommt jedes Gerät beim Beitritt einen geheimen **Geräte-Schlüssel**
  (`schluessel`, localStorage), ohne den die ID nicht reicht (`Game.schluessel_passt`).
  Spieler aus alten Sitzungen ohne Schlüssel kommen wie bisher rein und bekommen
  einen. Gilt auch vor „Fortsetzen" (gegen die gespeicherte Sitzung geprüft),
  über ↶ und Fortsetzen hinweg.
- **Fremde Webseite im SL-Browser galt als SL:** Alles von 127.0.0.1 war SL –
  auch ein Formular/WebSocket einer beliebigen anderen Seite, die der SL offen
  hat (Sicherung einspielen, Aufnahmen löschen, Kampf steuern). `_is_loopback`
  lehnt jetzt einen fremden `Origin` ab.
- **Auto-Sicherung las lebende Listen im Nebenfaden:** speicherte ein Handy
  gerade Notizen/Bogen, konnte eine halbe Fassung in die Zip geraten oder die
  Sicherung abbrechen. Jetzt Kopie im Event-Loop.
- **Auto-Sicherungen in derselben Minute falsch sortiert:** bei gleicher
  Dateizeit stand `…_10-01.zip` als Text nach `…_10-01-2.zip` (Punkt > Strich)
  → die ältere galt als neueste, das Aufräumen löschte die neuere. Nummer jetzt
  als Zahl (`sicherung._reihenfolge`). Fiel als Wackel-Test auf.

Geprüft, ohne Befund: Updater (Abbruch beim Download → Zip kaputt → nichts
geändert; Austausch mit Rücktausch), Modell-Download (Teil-Datei, Tar mit
`filter="data"`), Zip-Import (nur Bildnamen, Größengrenzen), Aufnahme-Namen
(Muster), Grenzen für Nachrichten/Notizen/Undo/Log, .spec (alle Skripte über
`web`, `_lab*` gefiltert).

## 2.0.2 (04.11.2026): CI ruhiger – keine roten Wackel-Läufe, keine Doppel-Mails

Nach 2.0.1 kamen viele „Run failed: Tests"-Mails. Ursachen:
- `test_handy_ist_ruhig_wenn_nichts_passiert` (tests/browser/test_design.py)
  wartete fest 1,5 s nach „Du bist dran". Die App schiebt neue Stände während
  der Aufdeck-Animation auf (`App.revealLockUntil` → `App.pendingRender`); auf
  dem langsamen Windows-Runner kam das aufgeschobene Zeichnen erst in der
  Messung → main rot, derselbe Commit als Tag-Lauf grün. Jetzt
  `_warte_bis_ruhig`: Sperre vorbei, nichts aufgeschoben, Seite 1 s still
  (max. 15 s). Kein App-Fehler. Ganze Browser-Suite unter Volllast (4 Kerne
  dauerhaft belegt) grün.
- Jeder Commit lief doppelt (push + pull_request), jeder Release-Tag nochmal.
  tests.yml: Push nur noch auf main, Branches über ihren PR, Tags gar nicht;
  dazu „Run workflow" von Hand. Abdeckung gleich. checkout/setup-python auf
  v5/v6 (Node-20-Warnung).
- Mails: GitHub → Settings → Notifications → System → Actions →
  „Only notify for failed workflows" (oder Haken bei E-Mail weg).

## 2.0.1 (04.11.2026): Komplett-Test SL + Spieler

Kalle: „ALLES testen, komplett SL und Spieler". Dafür gibt es jetzt
**Browser-Tests** (`tests/browser/`), die dauerhaft im Repo bleiben:
- Echter Server pro Test (eigener Datenordner, eigener Port), SL-Browser über
  127.0.0.1, Handys als Handy-Browser mit Test-Cookie (`testserver.py` – nur dort
  zählt `swi_test_rolle=spieler` als Handy, nie im echten Spiel).
- **Knopf-Kriecher** (`test_kriechen.py`): drückt JEDEN sichtbaren Knopf (auch
  aufgeklappte) beim SL und am Handy – mitten im Kampf, leerer Abend, wartendes
  „Fortsetzen?", Handy dran/ruhig/Beitritt, TV; Rückfragen einmal abgebrochen,
  einmal bestätigt. Fehlschlag bei jedem JS-Fehler; am Handy (320/375/390/412/
  768 px) zusätzlich, wenn die Seite breiter als der Bildschirm wird.
- **Abläufe** (`test_ablauf.py`): Kampfrunde austeilen→aufdecken→Züge→neue
  Runde, Joker, Abwarten/Eingreifen, Zonen (einmal pro Runde), Treffer/Heilung/
  Erholen mit Benny, K.O.+Aufräumen, Bogen, eigene/Gruppen-Notizen (privat,
  Neuladen, Server-Neustart, Suche, Bearbeiten, Löschen), Flüstern, Bennies,
  Anfragen, Protokoll freigeben/zurückziehen, Kampf vorbereiten+starten,
  Verlassen+Wiederkommen, Neuladen, Neustart+Fortsetzen, ↶, Export→Import in
  frischen Server, SL-Schnittstellen fürs Handy gesperrt.
- Laufen bei jedem `pytest` mit (Kalle: „will die besten Tests"): Playwright
  steht in requirements-dev.txt, `run-tests.bat` holt Chromium einmalig. Ganzer
  Lauf ~5 min; nur die schnellen Server-Tests: `pytest --ignore=tests/browser`.
  GitHub Actions (Windows) holt Chromium ebenfalls und prüft alles. Fehlt
  Playwright/Chromium, werden die Browser-Tests übersprungen statt rot.
- `tests/test_komplett.py`: die 11 bisher ungetesteten SL-Aktionen, Rechte-
  Matrix Handy (fremde Figur, SL-Aktionen, kaputte Nachrichten), was Handys/
  Beamer nicht bekommen dürfen.

Design/Flüssigkeit am Handy (Kalle: „kein Stottern, smooth und clean"):
- Gemessen mit Playwright, CPU 4× gedrosselt: Bildfolge, lange Aufgaben,
  springende Inhalte, laufende Animationen bei Austeilen, Aufdecken, Dran,
  Treffer, Neue Runde, Scrollen. Bilderserien: Projektordner
  `screenshots/design-test/`.
- Gefixt: Verwerf-Glut und Goldring „neu gezogen" (Schnell/Kühler Kopf) und der
  Anfragen-Puls beim SL animierten box-shadow (Hausregel verletzt) → feste
  Ebene `.flip-inner::after` bzw. `::after`, nur Deckkraft. Zonen-/Reihenfolge-
  Gleiten (`playTokens`/`playFlip`) liest erst alle Positionen, dann schreibt es.
  Papiermuster der Karten wird in einer ruhigen Sekunde gebaut statt beim
  ersten Austeilen.
- Tests: `tests/test_design_regeln.py` (CSS: Keyframes nur transform/opacity,
  Ausnahmen mit Grund; kein transition auf filter) und
  `tests/browser/test_design.py` (zur Laufzeit nur flüssige Animationen in 3
  Größen, Ruhe ohne Neuzeichnen/Springen, kein Hänger > 400 ms gedrosselt,
  große Karte passt auf 320–412 px).
- Grenze: Die Grafikkarte eines echten Handys lässt sich im Test nicht
  nachbilden – das letzte Wort hat ein Blick am echten Handy.

Gefundene Bugs (gefixt):
- **SL-Notiz an Figuren** („flieht bei 2 Wunden") stand im Zustand jedes Handys
  und des Beamers – nur die Anzeige war SL-only. `_fuer_spieler` nimmt `note`
  jetzt immer raus.
- **Handy ohne Beitritt** (Beitrittsseite, nach „Verlassen") galt als Besitzer
  der ersten Figur ohne Handy (Gegner, vom SL eingesetzte Charaktere): konnte
  deren Zug beenden, Zone ändern, Abwarten, als „Ork" Gruppen-Notizen schreiben.
  `handle_message` verlangt jetzt eine playerId.

## 2.0.0 (04.11.2026): erstes großes Release, Stresstest vorab

Erster Sprung der Hauptversion (Kalle wollte das so). Der Updater vergleicht
Zahlen, 1.5.37 → 2.0.0 geht also normal durch.

Durchgespielt mit SL + 7 Handys im Browser (Playwright): gleichzeitiger
Beitritt, 3 Runden mit Aufdecken/Zug beenden/Freigeben, 21 Gruppen-Notizen
gleichzeitig, Neuladen mitten im Kampf, 20 s Netz weg, Server-Neustart +
„Fortsetzen". Sync blieb überall gleich. Gefunden und behoben:

- **↶ Rückgängig des SL löschte Spieler-Notizen und Charakterbogen:** das
  Rückgängig stellte die ganze Charakterliste von VOR der letzten SL-Aktion
  her. Jetzt bleiben Notizen, Bogen und Kartenrückseite (pflegen die Spieler)
  unangetastet (`Game._restore`).
- **Zug des Nächsten übersprungen:** zwei „Zug zu Ende" auf einmal (Leertaste
  doppelt, Handy „Zug beenden" + SL gleichzeitig, Timer läuft ab während der
  Spieler beendet) beendeten auch den Zug des Nächsten. „Neue Runde" doppelt
  = zwei Runden. Der Browser schickt jetzt mit, für wen/welche Runde er es
  meint (`fuer`, `endsAt`, `runde`), der Server verwirft Veraltetes
  (`Game._veraltet`). Alte Geräte ohne Angabe wie bisher.
- **„Verlassen" vor dem Fortsetzen verwarf den gespeicherten Kampf** (zählte
  als erste Aktion). Jetzt nur der vorläufige Eintrag weg.
- „Verlassen" ohne Figur ließ den Spieler für immer als verbunden stehen.
- Tests: `tests/test_stresstest.py`.

Vorschläge danach (Bilder `screenshots/stresstest-2.0/`): Kalle wählte **3 „Neu
in 2.0"-Karte** (gebaut), **2 getrennte Runden/Kampagnen** nur merken (falls
mal eine andere Kampagne mit anderem Regelwerk). Nicht gewählt: 1 automatische
Sicherungen, 4 Handy-Text bei offenem „Fortsetzen?".

- **✨ Neu in 2.0** (`start.js` `neuigkeitenZeigen`): einmal nach dem Update
  auf 2.x eine Karte mit 5 Neuerungen, SL und Handy je eigene Liste (Handy
  erst nach dem Beitritt). Wer die App zum ersten Mal öffnet, bekommt sie
  nicht. Gemerkt in localStorage `neuGesehen`. Ansehen vorab: `?neu=1`.
  Für die nächste große Version `NEU_STAND` + Listen anpassen.
- **🛟 Automatische Sicherung** (Kalle doch „ja": still, etwa stündlich,
  ältere löschen): `sicherung.auto_sichern` legt 1 min nach dem Start und
  dann stündlich `data/sicherungen/auto-<datum>_<zeit>.zip` an (wie der
  Export: Charaktere mit Notizen/Bogen, Bibliotheken, Kämpfe, Protokolle,
  Gruppen-Notizen, Bilder) - nur wenn sich seit der letzten etwas geändert hat
  (Hash in `.letzter-stand`), die letzten 10 bleiben. ☰ Mehr → „🛟
  Automatische Sicherungen" listet sie, „↺ Zurückholen" spielt eine ein und
  sichert vorher den jetzigen Stand. Der laufende Kampf ist nicht drin (der
  hat `session.json` + Fortsetzen).
- **⚔ Kämpfe vorbereiten leichter finden** (lag im 3. Bibliotheks-Reiter;
  Varianten A Reiter vorne / B eigenes Panel / C Knopf, Kalle: C, aber „nicht
  zu auffällig, wenn ich keinen vorbereiteten Kampf will"): Knopf im
  Kampf-Panel NUR solange kein Kampf läuft - „⚔ Kampf vorbereiten" (öffnet
  gleich den Baukasten) bzw. neben „Vorbereitet: … ▶ Starten" „⚔ Kämpfe
  verwalten". Im Kampf verschwindet er.

## 1.5.37 (04.11.2026): Notizen gingen bei offenem „Fortsetzen?" verloren

- **Bug (Kalle: „Notizen für alle geht nicht, sehe keine"):** Nach dem Start
  wartet „Fortsetzen?" auf den SL, die Handys melden sich aber schon an.
  Solange zählte der Server KEINE Spieler-Aktion - auch keine Notiz. 👥
  Gruppen-Notizen tauchten deshalb nirgends auf, eigene standen nur
  scheinbar da (Handy-Fassung) und waren nach dem Neuladen weg.
- **Fix (`server/app.py`):** `notizen_setzen` und `gruppen_notiz` werden vor
  der Fortsetzen-Sperre behandelt. Sie hängen am Charakter bzw. an
  `gruppen_notizen.json`, nicht am Kampf - die Fortsetzen-Frage bleibt
  stehen, alle anderen Spieler-Aktionen zählen weiter erst danach.
- Test: `test_notizen_gehen_auch_solange_fortsetzen_offen_ist` (zwei Handys).

## 1.5.36 (04.11.2026): Sprecher nachschärfen

Erster Testabend mit Aufnahme (Kalle spielt Korgo und SL, 3:44 min, schnelle
Wechsel). Audio nachgemessen: zwei klar trennbare Stimmen (SL tief ~105 Hz,
Korgo ~140 Hz). Fehler im Transkript: kurze SL-Einwürfe („Du hast
gewürfelt", „Nächste Runde", „Rambo Rainer ist ausgeschaltet") standen bei
Korgo, „Ich hab's geschafft" beim SL, und ein Rest-Sprecher S02 war in
Wahrheit der SL.

Ursache: die Sprechertrennung (pyannote + Clustering, Schwelle 0,7) legt
Blöcke von bis zu 50 s einem Sprecher zu; kleine Sprecher gingen danach nach
**Zeit** an den Nächsten statt nach **Stimme**.

Fix (`sprache.stimmen_nachhoeren` / `nachschaerfen`): danach Stimmabdrücke in
1,5-s-Fenstern (alle 0,5 s), jedes Fenster zur ähnlichsten Stimme (k-Means,
Start = Sprechertrennung). Kleine Sprecher (< 3 s) gehen in einer ähnlichen
großen Stimme auf, sonst bleiben sie (leise Spielerin). Kostet ~1/8 der
Sprechertrennung.

Gemessen (Redezeit beim richtigen Sprecher):
- Testabend: 28/36 → 36/36 Stücke.
- Nachgebauter Tisch, 6 Piper-Stimmen, Hall, Brummen, schnelle Wechsel:
  65–74 % → 91–97 %.
- Dasselbe mit Durcheinanderreden (Überlappungen, Reinquatschen in die
  Erzählung): 58–59 % → 66–75 %. Wo zwei gleichzeitig reden, bekommt der Text
  nur einer – ein Erkenner hört nur eine Mischung.

Testwerkzeug: Piper-Stimmen von k2-fsa/sherpa-onnx `tts-models` (GitHub,
Hugging Face ist gesperrt), gesprochen mit `pip install piper-tts`.
## 1.5.36 (04.11.2026): Aktualisieren klappt auch mit OneDrive

- **Fehler:** Kalles App im OneDrive-Desktop, Aktualisieren 1.5.34→1.5.35 brach
  bei jedem Versuch mit „[WinError 5] Zugriff verweigert: …\_aktualisieren.neu"
  ab. Ursache: Der Updater löschte einen Ordner und legte ihn sofort unter
  demselben Namen neu an. Hält noch jemand (OneDrive, Virenscanner) einen Griff,
  ist der Ordner unter Windows nur „zum Löschen vorgemerkt" → Neuanlegen
  verweigert. Beim nächsten App-Start löschte `updater_nachziehen` den Inhalt
  von `_aktualisieren`, das Umbenennen scheiterte → **leerer Updater-Ordner**
  (Aktualisieren.exe startet nicht mehr). App selbst blieb heil (1.5.34).
- **Neu (`aktualisieren.py`):** nie mehr „löschen + gleich neu anlegen".
  1. Neues unter `*.kommt` in den App-Ordner kopieren (alt unberührt).
  2. Je Eintrag alt nur beiseite **umbenennen** (`*.weg-<zeit>`), neu einsetzen.
     Scheitert es → alles zurücktauschen, alte Version startet weiter.
  3. Beiseitegelegtes löschen, soweit es geht; Reste räumt der nächste Start
     (`aufraeumen`). Schreibschutz (OneDrive) wird dabei aufgehoben.
  - Gesperrt → bis 60 s geduldig wiederholen, mit Hinweis „warte …".
  - Updater-eigene Dateien sind Nebensache: hängen sie, wird die App trotzdem
    aktualisiert. `START-HIER.txt` (Versionsquelle) kommt zuletzt – ein halber
    Austausch hält sich nie für fertig.
  - `updater_nachziehen`: alten Updater nur beiseite umbenennen, bei Fehler
    zurückholen; leere `.neu`-Reste weg.
  - Fehlermeldung sagt jetzt, ob die alte Version heil ist, und gibt den
    OneDrive-Tipp (Synchronisierung kurz anhalten, nochmal starten).
- **Einmalig für Kalle:** sein `_aktualisieren` ist leer → 1.5.35/1.5.36 einmal
  per Zip von Hand (data rüberkopieren); danach läuft der neue Updater.
- Tests: `tests/test_aktualisieren.py` (Sperren per gepatchtem `rename`).

## 1.5.36 (04.11.2026): Notizen als Liste mit Themen-Reitern

Kalle: Notizfeld fühlte sich an wie eine .txt bearbeiten, soll hochwertig sein.
Varianten gezeigt (Bilder im Projektordner `screenshots/notizen/`), gewählt:
Themen-**Reiter** (Alle · 👤 NSC · 🗺 Orte · 💰 Beute · ❓ Offen · eigene über ＋)
+ Zeilen mit **Haken**, ✎/🗑 je Zeile, abgehakte unten **zugeklappt**
(„✓ 2 erledigt ▸“). Gewählter Reiter = Thema der nächsten neuen Notiz. Löschen
ohne Rückfrage, dafür 7 s „↶ Rückgängig“. Mehrzeilige Notiz: erste Zeile fett.

- Server (`game.py`): `notizen` am Charakter jetzt Liste `{id, text, thema,
  erledigt}`; `_notizen_liste()` bereinigt und wandelt den alten Freitext
  zeilenweise um (feste IDs `alt0…`, gespeichert erst bei der nächsten Änderung).
  `notizen_setzen` nimmt `eintraege` (Liste) oder – altes Handy – `text`.
- Handy (`spieler.js`): schickt nach jeder Änderung die ganze Liste; eigene
  Fassung gilt, bis der Server sie zurückmeldet. Reiter/eigene Themen merkt
  sich das Handy (localStorage). Beim Verstecken der Seite wird offenes
  Bearbeiten/Getipptes gespeichert.
- Nicht gemacht: Wischgesten (versteckt), Gruppen untereinander (Mix 1).

Danach 8 Zusatz-Ideen gezeigt (`screenshots/notizen/ideen.png`), Kalle wählte
2, 3, 6, 8:
- **👥 Gruppen-Notizen**: 🔒/👥 neben dem Feld (gilt nur für die eine Notiz,
  sonst landete die nächste private bei allen), Reiter „👥 Gruppe“. Alle
  Spieler sehen/ändern sie, Schreiber steht klein drunter. Server:
  `gruppen_notizen` in `data/gruppen_notizen.json` (dauerhaft, in der
  Sicherung), Aktion `gruppen_notiz` mit einzelnen Schritten neu/aendern/
  loeschen – eine ganze Liste hätte gleichzeitige Einträge anderer Handys
  überschrieben.
- **✨ Namen beim Tippen**: `/api/notiz-namen` (Charaktere + Fachwörter aus
  FREIGEGEBENEN Protokollen, nie Gegner-Vorlagen/Spickzettel – verriete die
  SL-Vorbereitung) plus Namen aus den Notizen. Thema automatisch setzen ging
  nicht zuverlässig (Protokoll sagt nicht, ob NSC oder Ort) → weggelassen.
- **💬 SL-Nachricht merken**: „📝 Merken“ unter jeder Nachricht → eigene Notiz
  (Thema Offen, Feld `quelle` = Nachrichten-ID → „✓ In Notizen“).
- **🔎 Suche**: ab 8 Notizen, über alle Themen + Gruppe, Treffer markiert.
- Nebenbei: private Notizen gingen bisher im Roster auch an den SL-Laptop –
  jetzt nirgends mehr außer ans eigene Handy.
- Nicht gewählt: 📌 Anheften, 🌙 Abend-Stempel, 📜 Vorschläge aus Protokoll,
  ⚡ Schnell-Notiz-Knopf.
- **Eigene Themen mit Emoji** (Kalle „ja“): ＋ öffnet Dialog mit
  Sundered-Skies-Vorschlägen (💎 Seelensteine, ⚓ Schiff, 📜 Aufträge, 🏴‍☠️
  Fraktionen, ⚔️ Feinde, 🤝 Kontakte, 🐉 Kreaturen, 🔮 Magie, 🗝️ Geheimnisse,
  🧭 Routen), Emoji-Raster, eigenes Emoji per Tastatur. Emoji steht vorne im
  Themennamen („💎 Seelensteine“) – reist so mit jeder Notiz, auch zu fremden
  Handys, ohne Themen-Liste auf dem Server. Reiter lange drücken/Rechtsklick:
  umbenennen, Emoji ändern, löschen (Notizen → Sonstiges). Feste Themen
  (NSC/Orte/Beute/Offen) nicht änderbar.

## 1.5.35 (04.11.2026): Notizen nach Neuladen weg

Kalle: Spieler-Notiz gespeichert, Seite neu geladen → Feld leer. Der Server
hatte sie (roster.json), Fehler lag im stückweisen Neuzeichnen
(`render.js`/`knotenAbgleichen`): der Kinder-Abgleich zieht neue Knoten aus dem
Template heraus, danach war `neu.value` der `<textarea>` leer und das Feld wurde
auf "" gesetzt. Betraf jedes Feld, das leer gezeichnet und dann mit Inhalt
nachgezeichnet wird (auch `<select>`-Auswahl). Jetzt Sollwert VOR dem Abgleich
gelesen. Zusätzlich schickt das Handy die Notiz beim Verlassen/Verstecken der
Seite sofort (vorher nur nach 900 ms Tipp-Pause). Test:
`tests/test_render_formular.py` (echter Chromium über Node-Playwright, ohne
Node/Playwright übersprungen).

## 1.5.34 (02.11.2026): Ideenrunde 2 + Bugs

Durchgespielt als SL, mit 4 Handys und als Schriftführer (Testabend mit
Piper-Stimmen). Kalle wählte 1, 2, 5, 6, 7, 10–13 und „Bugs immer beseitigen".
Nicht gewählt: Wurf vom Handy eintippen, Karte deckt sich selbst auf, ⭐ am
Handy, Kampf-Höhepunkte in den Prompt.
- **Gegnerzug-Karte** (`sl.js`, `gegnerzugHtml`): ist ein Gegner dran, steht
  über der Leiste, was er kann (Angriffs-Zeilen aus den Spielwerten) und wen
  er erreicht (Nahkampf/Fernkampf-Abzug/zu weit, P/R) mit 😵/+1/+2/+3. „✗
  Daneben / nichts" schließt sie für diesen Zug.
- **🌅 Abend starten** (Aufnahme-Panel, `abendStarten`): Bennies auf
  Startwert, Aufnahme an, neuestes Protokoll freigeben – ein Tipp. Mit
  wartendem „Fortsetzen?" nur ein Hinweis (sonst wäre der Kampf weg).
- **Ruhige Ansicht zwischen Kämpfen** (`spieler.js`, `kampfRuheJetzt`): keine
  Karte, oder keine Gegner mehr und Runde durch → Werte, „📜 Was bisher
  geschah", 📖 Regeln, Notizen statt großer Kartenrückseite. „🃏 Kampfansicht"
  holt die Karte für diese Runde zurück.
- **„Was bisher geschah"**: ein neu freigegebenes Protokoll geht am Handy
  einmal von selbst auf – nur in der ruhigen Ansicht (`protokollAuto`).
- **📝 Eigene Notizen** am Handy: am Charakter (`roster[].notizen`), reisen
  in der Sicherung mit, gehen nur an das eigene Handy (`meineNotizen`,
  `notizen_setzen`); im Spieler-Snapshot aus dem Roster entfernt.
- **Prompt mit Vorgeschichte** (`baue_prompt(vorgeschichte=)`,
  `Game.protokoll_vorher`): das letzte vor der Aufnahme angelegte Protokoll
  (neu: `erstellt`) steht als „WAS BISHER GESCHAH" vor dem Transkript.
- **Namen aus Protokollen** (`namen.fachwoerter_aus_spiel`): die 5 neuesten
  Protokolle liefern Namen für die Namenskorrektur. Test: „Graufels" kam
  vorher als „Grauwölz"/„Kraufels", danach richtig.
- **Stimmen über Abende** (`sprache.stimm_abdruecke`, `aufnahme.py`
  Stimmprofile): nach „Genau" je Sprecher ein TitaNet-Abdruck
  (`<name>-stimmen.json`); gelernt aus Stimm-Anmeldung und „Wer ist wer?"
  (je Aufnahme einmal, `stimmenGelernt`), gemerkt in `data/stimmprofile.json`.
  Nächster Abend: Kosinus ≥ 0,55 → Name, nach der heutigen Anmeldung, vor dem
  Raten; nur SL und Figuren aus der App. Im Panel 👂 = bekannt. Test: zweiter
  Abend ohne Anmeldung, Spielerin richtig erkannt.
- **Protokoll-Titel aus dem Text**: der Titel entsteht erst beim Schreiben
  (Kalle). Der Prompt lässt Claude oben „# Titel" setzen; Titelfeld beim
  Einfügen leer = diese Zeile wird der Titel (sonst „Spielabend <Datum>").
- **📌 Merken mit Stichwort**: Zeit sofort, danach optional ein Stichwort
  (`marke_text`, `nachtragen`).
- **Bugs**: vor dem ersten Austeilen „tippt eure Karte an!" (B1); „+ Kampf"
  setzte beigetretenen Charakter doppelt ein (B2); Treffer-Meldung nannte den
  aktiven Mitspieler als Angreifer – jetzt nur Gegner oder ausdrücklich (B3);
  „7 (2) (2)" bei Panzer schon in der Robustheit (B4); „Mira (Mira)" im
  Prompt, wenn Spieler wie Figur heißt.

## 1.5.33 (02.11.2026): Tempo, SL, Spieler, Mitschrift

Kalle wählte aus einer Ideenrunde 1, 2, 5, 6, 7, 9, 10 (nicht gewählt:
Sprachsteuerung lokal, mehrere Gegner auf einmal treffen, echten Abend messen).
- **Stückweise neu zeichnen** (`render.js`, `domAbgleichen`): statt
  `root.innerHTML = html` wird der neue Stand mit dem DOM abgeglichen –
  unveränderte Knoten bleiben stehen (Karten-SVGs, laufende Animationen,
  Bilder). Zeilen mit `id`/`data-cid`/`data-rkey` werden über die Kennung
  zugeordnet. Formularfeld mit Fokus wird nicht angefasst. Gemessen
  (Playwright, CPU ×4, 10 Updates): Handy 1,3–1,5 s statt 1,9–2,1 s
  Rechenzeit, SL 0,5–0,9 s statt 1,4 s; Layout 4–20× weniger.
- **„Genau" schneller** (`sprache.py`, `erkennen_parallel`): Parakeet und
  Canary laufen gleichzeitig (je halbe Threads) statt nacheinander. Gemessen
  auf 4 Kernen, 3,5 min Tischprobe: Text-Teil 64 → 57 s, Erkenner allein
  74 → 54 s, Ergebnis Wort für Wort gleich. Sprechertrennung parallel dazu
  brachte nichts (verworfen).
- **➕ Noch einer** (Rechtsklick auf Gegner/Verbündeten, `npc_verstaerkung`):
  Verstärkung mit Werten, Bild, Zone, „verdeckt". Bibliothek mit Anzahl gab
  es schon.
- **📖 Regeln** am Handy (`regeln.js`): Zug, Würfeln, Angriff, Zielen/Deckung,
  Tricks & Tests, Angeschlagen, Bennies, Joker – zum Aufklappen. Im ⚙ und in
  der Zug-Ansicht.
- **Kurzansicht „Mein Zug"**: ist man dran (Karte offen), stehen statt der
  großen Karte Parade/Robustheit/Tempo, Abzug durch Wunden, Waffen mit
  Würfel-Tipp, Fertigkeiten; darunter nur die Zonen. „Alles zeigen" für
  diesen Zug, abschaltbar im ⚙ (`localStorage zugKurz`).
- **Stimm-Anmeldung** (Aufnahme-Panel, `/api/aufnahme/stimme`): SL tippt
  Name, Person sagt ein, zwei Sätze. `stimmen_zuordnen` gibt dem Sprecher mit
  ≥ ⅔ der Rede im Fenster (bis nächster Tipp, max. 20 s) sicher diesen Namen,
  vor allem Raten; „Spielleiter" schlägt auch die Vielredner-Regel.
- **Fachwörter** für die Namenskorrektur (`namen.fachwoerter_aus_spiel`):
  Waffen, Talente, Handicaps, Ausrüstung aus Bögen, Spielwerte der Gegner,
  Namen vorbereiteter Kämpfe – nur großgeschriebene Wörter, die NICHT im
  Wörterbuch stehen.

## 1.5.32 (31.10.2026): Nacherzählung im Charakter

Kalle: „ingame ist jeder im Charakter: nicht ‚Korgo macht jetzt …', sondern
‚ich gehe da hin …'. Wichtig ist, dass die Gruppe eine Geschichte erlebt und
die nacherzählt wird, auch wenn es im Kampf spannend oder krass wird. Max 2
Seiten DIN A4."
- Prompt: Nacherzählung des ganzen Abends, höchstens 2 DIN-A4-Seiten
  (~1000 Wörter inkl. Listen). Kämpfe nicht mehr „1–2 Sätze", sondern als Teil
  der Geschichte mit ihren Höhepunkten (knappe Rettung, Volltreffer, Joker),
  ohne Rundenablauf. Ich-Form im Charakter = Figur des Sprechers, in der
  Nacherzählung dritte Person mit Figurennamen. Listen nur noch kurz am Ende.
- Wer ist wer: Anrede zählt jetzt von jedem („Korgo, warte!" vom Mitspieler)
  für den nächsten anderen Sprecher - im Charakter oft der einzige Hinweis
  neben dem Zug im Kampf.

## 1.5.31 (31.10.2026): Sprecher passend zur Runde

Kalle: meist SL + 5 Spieler, selten 2 Gäste dazu; der SL spricht NSCs mit
verstellter Stimme.
- Genau: höchstens so viele Sprecher wie Leute (bekannt: Einstellung bzw.
  App = Spieler + SL; unbekannt: 8). Überzählige mit der wenigsten Redezeit
  gehen an den zeitlich nächsten (`kleine_sprecher_weg(…, hoechstens)`) - eine
  NSC-Stimme wird so keine weitere Person. Mit bekannter Zahl erzwingt die
  Sprechertrennung diese Zahl schon (wie bisher); Gäste, die nicht in der App
  stehen → „8 am Tisch" einstellen.
- „Wer ist wer?": Hinweis „NSC-Stimme vom SL: auch ‚Spielleiter' wählen"
  (mehreren Sprechern denselben Namen geben ging schon).
- Prompt: Claude weiß jetzt, dass SL-Zeilen NSC-Rede sein können.
- Kalle: „will nicht alles selber auswählen, kann man das aus dem Kontext
  schließen?" → **Zahl nie mehr erzwingen**, nur Obergrenze: selbst
  eingestellt = genau die, aus der App = Spieler + SL + 2 Gäste, unbekannt 8.
  Tisch-Simulation: Schwelle fand alle 4 Stimmen, „genau 4" legte Tessa und
  Mira zusammen.
- **Wer ist wer automatisch** (`sprecher_raten`, nach jedem genauen
  Durchgang, nur solange der SL nichts zugeordnet hat): SL = redet am meisten;
  Spieler sagen ihre Figur an („Korgo zieht seine Axt", Satzanfang zählt
  doppelt, „Tessa, hilf mir!" = Anrede zählt nicht); SL spricht eine Figur an
  → der nächste Sprecher; im Kampf redet, wessen Zug es ist (neue Ereignisse
  `zug` aus `beobachten`). Jede Figur einmal, nur mit klarem Vorsprung (1,5×),
  sonst bleibt S0x. „Wer ist wer?" zeigt es vorausgefüllt, der Prompt sagt
  Claude, dass es automatisch ist.

## 1.5.30 (31.10.2026): Immer das beste Transkript, von selbst

Kalle: „Ist die Live-Mitschrift schlechter als im Nachhinein? Ich will nur das
beste Ergebnis … Live muss dann nicht sein." Ja: live ist nur Parakeet in
kurzen Stücken; genau = beide Erkenner, ganze Aufnahme, Sprechertrennung.
- Nach „■ Aufnahme beenden" startet „genau" von selbst (`nach_aufnahme`),
  kein Knopf mehr nötig. Der Knopf „🎧 Genau transkribieren" bleibt für alte
  Aufnahmen bzw. nach Abbruch.
- Warteschlange (`Sprache.warten`): einer nach dem anderen; nichts rechnen,
  während eine Aufnahme läuft (Laptop soll beim Spielen flüssig bleiben);
  fehlt das Genauer-Modell, erst laden, dann rechnen (Download kaputt → ohne).
  Unterbrochene Aufnahme (Seite neu geladen, „Weiter aufnehmen") kommt nach dem
  Ende der neuen dran. Anzeige „⏳ Transkript folgt". ✕ leert auch die Schlange.
- Genauer-Modell (Canary) wird beim Serverstart ohne Klick nachgeladen, wenn
  es fehlt (`genauer_nachholen`); ohne Internet bleibt „⬇ Genauer".
- Live standardmäßig **aus** (Häkchen bleibt, wer es angemacht hat, behält es).
- Warteschlange lebt nur im Speicher: Server neu gestartet → alte Aufnahme
  per Knopf.

## 1.5.29 (31.10.2026): Fix nach erstem echten Test

Kalle testete 1.5.28 mit einem normalen Gespräch: Transkript voller „T S F",
teils Englisch, 34 Sprecher. Konsole: sherpa-onnx meldet bei Canary „first
generated token is <|endoftext|> for audio that contains signal. Using the
best non-eos token instead" (sherpa-onnx #3919) – Canary wird gezwungen, auch
bei Rascheln/Klicken etwas auszugeben. Nachgestellt: Klicks → „T S F",
Rauschen → „1000000…". Parakeet bleibt dabei stumm.
- Canary zählt nur, wo Parakeet auch Sprache hört; ist Canarys Text nach dem
  Aufräumen leer, nur Parakeet. Mehr als 2 Wörter am Stück nur bei Canary →
  erfunden, raus.
- `text_sauber`: Buchstabenketten („T S F T T"), Ziffernketten, 4×
  wiederholte Wörter weg; **Englisch**: 2+ englische Wörter am Stück raus,
  einzelnes nur, wenn es allein steht („okay", „Joker" bleiben).
- Sprecher: Wer insgesamt < 5 s bzw. < 2 % redet, geht an den zeitlich
  nächsten (genau). Live höchstens 8 Stimmen, wenn die Zahl unbekannt ist.
- Test mit Tisch-Datei + 4-s-Geraschel nach jedem Satz: kein Müll, 4 Sprecher.
  Tisch-Werte unverändert (15,3 %).
- Kalles echte Aufnahme (7:46, Headset-Mikro + schreiendes Baby) nachgerechnet:
  Pegel ok, Headset überträgt nur bis 8 kHz, Leute weit weg. Parakeet hört dort
  fast nichts (und rät Englisch), Canary hört echte Sätze. Erster Fix war zu
  scharf und warf auch die weg → Canary-Text ohne Parakeet bleibt, wenn er nach
  dem Aufräumen ≥ 2 echte Wörter hat (`_sprachlich`); Buchstaben-/Ziffernmüll
  fliegt weiter raus.
- Kurze Zeilen (≤ 4 Wörter) mit Englisch und ohne kleines deutsches Wort fliegen
  raus („It's fun.", „The wrong closed"); das große Wörterbuch taugt dafür
  nicht (kennt „fun", „clean"). Doppelte Satzzeichen „??" → „?".
- Ergebnis echte Aufnahme: kein „T S F", 7 statt 34 Sprecher, 26 Zeilen meist
  Deutsch. Reste: „Blue, clean, chop.", „Ha ha ha". Größter Hebel bleibt das
  Mikro (Handy/Konferenzmikro in die Tischmitte statt Headset).

## 1.5.28 (31.10.2026): Genau mit zwei Erkennern

Kalle: „soll wirklich top sein", darf bis 4 GB groß sein. Modelle verglichen
(Tisch-Simulation aus 1.5.27, ideal geschnitten): Parakeet 27,7 %, **Canary
180M flash** (sherpa-onnx, `src_lang=de`, 200 MB) 18,6 %, Whisper large-v3
(das Modell hinter noScribe, 1,8 GB) 9× langsamer als Echtzeit → 36 h pro
Abend, raus. Canary 1B gibt es in sherpa-onnx (noch) nicht.

- Canary allein in der Kette: weniger Fehler, aber es **verschluckt das erste
  Wort nach einem Sprecherwechsel** – meist den Namen („[Korgo] stellt sich
  …"). Nach Sprechern zerschneiden half nicht.
- Darum `verschmelzen()`: beide hören jedes VAD-Stück. Canarys Text wird per
  Levenshtein an Parakeets Wörter (mit Zeiten) ausgerichtet: ersetzt → Canary
  (mit Parakeets Zeit), nur Parakeet → einfügen, nur Canary → behalten.
  Wird Parakeets Wort zu einem Namen, Canarys nicht → Parakeet.
- Ergebnis ganze Kette mit Namen: **Tisch 21,5 % → 15,3 %** (Namen 10 → 11/20),
  **sauber 14,1 % → 10,2 %** (11 → 13/20). Rechenzeit etwa doppelt
  (Container 0,45 → 0,78 × Tonlänge) – ThinkPad grob so lang wie der Abend.
- Live bleibt Parakeet allein (Canary hat keine Wort-Zeiten, live zählt Tempo).
- Canary ist **kein Pflichtmodell** (`PFLICHT`): Wer schon eingerichtet hat,
  behält live; im Panel erscheint „⬇ Genauer (200 MB)". Ohne Canary läuft
  genau wie in 1.5.27.

## 1.5.27 (31.10.2026): Mitschrift besser

Kalle: „Will dass es echt richtig gut ist." Gemessen an einem nachgebauten
Tisch: 4 Piper-Stimmen (SL nah, Spielerin am Tischende bei 12 % Pegel), Hall
je nach Abstand, 50-Hz-Brummen, Rauschen. Wortfehler genau-Durchgang:

| Stand | Wortfehler | Namen richtig |
|---|---|---|
| vorher (1.5.26) | 39 % | 3/20 |
| + Hochpass 100 Hz | 34 % | 3/20 |
| + nichts verschlucken (VAD statt Sprechertrennung) | 25 % | 3/20 |
| + Namenskorrektur | **21,5 %** | **10/20** |

- **Hochpass** (`Hochpass` in sprache.py, ffmpeg über PyAV, live und danach).
  Getestet und **verworfen**: Rauschunterdrückung (afftdn: 80 % Fehler!) und
  Lautstärke angleichen (speechnorm/dynaudnorm: schlechter). Nicht wieder
  einbauen ohne neue Messung. Browser-AGC bleibt an.
- **Nichts verschlucken:** Die Sprechertrennung (pyannote) übersah am Tisch
  22 % der Sprache, und nur ihre Abschnitte wurden erkannt. Jetzt sucht die
  Silero-VAD die Sprache (100 %), Parakeet erkennt je VAD-Stück, die
  Sprechertrennung verteilt nur noch die Wörter (wie live). Achtung: VAD
  bekommt genau 512 Samples je Aufruf – mit großen Brocken verschluckte sie
  den Anfang und hielt die Höchstlänge nicht ein.
- **Namenskorrektur** (`server/namen.py`): Namen aus App (Kampf, Figuren,
  Gegner-/Verbündeten-Vorlagen, Spieler, Kampfmarken der Aufnahme) + Liste
  „🏷 Namen" im Aufnahme-Panel. Kölner Phonetik + Levenshtein, gleicher
  erster Laut, nur großgeschriebene Wörter. Schutz: deutsches Wörterbuch
  (`server/woerter-de.txt.gz`, 59 000 häufigste Wörter aus wordfreq,
  CC BY-SA 4.0, 250 KB, steht in beiden .spec) – echte Wörter werden nie
  ersetzt, auch gebeugt nicht. Ohne Schutz: 26 Fehlalarme in 29 000 häufigen
  Wörtern („Mir"→„Mira", „Kreuzer"→„Krauzern"), mit: 0. Liste geht auch in
  den Prompt.
- **Englischer Unsinn** („How do you", „I love it"): Parakeet wählt die
  Sprache selbst und rutscht bei Rauschen ins Englische → Zeilen mit ≥ 60 %
  englischen Wörtern fliegen raus.
- **Sprecher:** „Leute: automatisch" nimmt die Zahl aus der App (verschiedene
  Spieler + SL; genau aus der Aufnahme, live als Obergrenze). **👥 Wer ist
  wer?** je Aufnahme: Sprecher mit ihren längsten Sätzen, Auswahl SL/Figuren
  oder frei → Prompt nennt „Korgo (Tim):" statt „S01:". Live: Sprecher in der
  Mitschrift antippen. Live und genau haben eigene Zuordnungen (andere
  Nummerierung), gespeichert in der Aufnahme-.json unter `sprecher`.
- `dialog()` kann jetzt eigenes Formular (`inhalt`/`lesen`), Enter im
  Textfeld = neue Zeile.
- Echt durchgespielt: Chromium mit Fake-Mikro (Tisch-Datei) → live, genau,
  Wer-ist-wer, Prompt. Sprechertrennung legt zwei Frauenstimmen weiter gern
  zusammen – dafür ist „Wer ist wer?" da. Echte Tischaufnahme bleibt der
  wichtigste Test.

## 1.5.27 (31.10.2026): Protokolle für Spieler (📜)

Kalle: „Mitspieler können das Protokoll lesen … eigenes Protokoll-Zeichen wie
die Einstellungen, zum Aufklappen". Gewählt: Variante A (📜 neben ⚙).
- **SL:** Panel „📜 Protokolle" (startet eingeklappt). „＋ Protokoll einfügen"
  → Titel + Text (was Claude aus dem „📝 Prompt" geschrieben hat), „📋 Aus
  Zwischenablage". Speichern = nur SL; „Freigeben"/„Zurückziehen" je Abend;
  „Ansehen" zeigt es so wie am Handy.
- **Handy:** 📜 erscheint neben dem ⚙ erst, wenn etwas freigegeben ist. Kleiner
  Punkt (fest, kein Pulsieren) bei neu Freigegebenem. Lesefenster mit allen
  Abenden, neuester oben aufgeklappt, Serifenschrift; Markdown von Claude
  (Überschriften, **fett**, Listen, Zitat) wird sicher umgesetzt (erst alles
  escapen).
- **Daten:** `data/protokolle.json` (dauerhaft wie Bibliotheken, in der
  Sicherung). Kein Undo-Ziel und zählt NICHT als „erste Aktion" – sonst kostete
  das Freigeben vor „Fortsetzen?" den gespeicherten Kampf.
- Im Zustand nur Titel/Stand; Text per `GET /api/protokoll/<id>` – Handys
  bekommen nur Freigegebenes (404 sonst), der Laptop alles.
- Code: `web/static/protokoll.js` (eigener Klick-Handler „prot-…"),
  `Game.protokoll_*` in `server/game.py`, Tests `tests/test_protokoll.py`.

## 1.5.26 (30.10.2026): Transkribierer in der App

Kalle: „eigentlich will ich den Transkribierer mit drin haben – auch wenn ich
aktualisiere". Der Extra-Download (1.5.25) ist damit wieder raus, der Ordner
`transkribierer/` gelöscht; alles steckt in `server/sprache.py`.
- **Modelle in `data/modelle`** (Aktualisieren behält `data`). Einmalig ca.
  540 MB per „⬇ Mitschrift einrichten" im Aufnahme-Panel, mit Balken.
- **Live ohne zweites Programm:** der Server liest die wachsende Aufnahme-Datei
  mit (`Mitlesen`, wie `tail -f`, PyAV dekodiert webm im Strom). Browser schickt
  dafür alle 3 s ein Stück (vorher 10 s). Kein zweiter Mikro-Zugriff,
  `sounddevice` entfällt. Startet automatisch mit jeder Aufnahme, wenn „Live
  mitschreiben" an ist (Standard; Einstellung in `aufnahmen/einstellungen.json`,
  dort auch „Leute am Tisch").
- **Genau transkribieren** pro Aufnahme im Hintergrund-Thread, Fortschritt im
  Panel (nur Balken/Text werden nachgeführt, kein render() alle 2,5 s). Jetzt
  auch mit **Parakeet** statt Whisper: 3 min Test-Ton in 67 s inkl. Laden
  (Faktor ~0,35; Whisper vorher ~0,8). Whisper-Modelle braucht es nicht mehr.
- sherpa-onnx gibt beim Rechnen das GIL frei (gemessen: Hauptthread hing max.
  0,04 s) → in Threads im Server-Prozess, die Handys merken nichts.
- Ende zu Ende getestet: Chromium mit `--use-file-for-fake-audio-capture`
  (Sprach-Datei als Mikro) → Live-Zeilen mit richtigen Zeiten und Sprechern →
  „Genau" → „📝 Prompt".
- Paket: `requirements.txt` + Specs um `sherpa_onnx`, `av`, `numpy`. App-Zip
  wächst von ~36 auf ~90 MB. Fremde Transkripte (noScribe) einlesen nur noch,
  wenn die Spracherkennung fehlt (Entwickler-.venv).
- Prompt: `POST /api/aufnahme/prompt-aus/{name}?quelle=genau|live`. Ein
  Live-Prompt legt kein `…-transkript.txt` mehr an (sonst galt es als genau).
- Noch ungetestet: Windows-Build (PyInstaller sammelt av/sherpa wie beim
  Transkribierer 1.5.25) und echter Tisch.

## 1.5.25 (30.10.2026): Live-Mitschrift

Kalle: „noch viel geiler, wenn das Gesprochene mehr oder weniger live
transkribiert wird". Der Transkribierer hat dafür einen Live-Modus
(`transkribierer/live.py`, Menü beim Doppelklick: 1 = live, 2 = Datei).
- Hört selbst am Mikro mit (`sounddevice`, parallel zur Browser-Aufnahme –
  Windows teilt das Mikro). Schickt jede Zeile per `POST /api/aufnahme/live` an
  die App (sucht sie auf den Ports aus `PORT_CANDIDATES`, nur localhost).
  Läuft keine Aufnahme → 409, Text nur in `transkribierer/live/…`.
- Server hängt Zeilen an `<aufnahme>-live.txt` (Zeit ab Aufnahmebeginn aus der
  Wanduhr des Transkribierers) und hält die letzten 60 für die Anzeige.
  SL-Panel zeigt während der Aufnahme die letzten 4 Zeilen klein und grau
  (alle 3 s abgefragt). Liste: „📝 Live-Text → Prompt" (sofort, ohne Durchgang).
- Pipeline je Sprechpause: Silero-VAD (≤ 12 s Stücke) → pyannote-Segmentierung
  im Stück (Sprecherwechsel ohne Pause; VAD allein klebte im Test Sprecher
  zusammen) → TitaNet-Abdruck, online gegen Mittelwerte je Sprecher
  (Ähnlichkeit ≥ 0,5; Test: gleiche Person 0,57–0,91, verschiedene ≤ 0,29) →
  **Parakeet TDT 0.6B v3** (int8, ~650 MB, Deutsch) mit Wort-Zeitstempeln: ein
  Aufruf je Stück, Wörter gehen an den, der gerade redet.
- Warum nicht Whisper live: rechnet jedes Stück auf 30 s aufgefüllt, je
  Sprecher ein Aufruf → im Test ~so langsam wie der Ton. Parakeet: Faktor
  ~0,15 (3 Threads), Text ~2 s nach Ende des Stücks, Qualität gleich gut.
  → Kandidat, auch den Durchgang danach (Stufe 2) schneller zu machen.
- Rechner zu langsam → älteste wartende Stücke werden übersprungen (live
  bleibt live), Hinweis in der Konsole; die Aufnahme ist ja vollständig.
- Test ohne Mikro: `python transkribieren.py --live-test DATEI --app http://127.0.0.1:PORT`.
- Echte Mikro-Nutzung unter Windows und Tischaufnahme noch ungetestet.

## 1.5.25 (30.10.2026): Transkribierer (Stufe 2, eigenes Werkzeug)

Kalle: Transkription als **Extra-Download, unabhängig von der App**, später
verschmelzbar; Ziel ein normaler 500-€-ThinkPad ohne NVIDIA. Ordner
`transkribierer/` mit eigener `requirements.txt`/.venv und eigener Spec
(`Transkribierer.spec`, Ordner-Variante, ~240 MB ohne Modelle).
- **Alles über sherpa-onnx (ONNX, CPU)**, kein PyTorch: Sprechertrennung
  (pyannote-Segmentierung 3.0 als ONNX + Stimmabdruck) und Whisper „turbo" int8.
  pyannote direkt bräuchte ein Hugging-Face-Konto mit Lizenz-Klick – die
  ONNX-Fassungen liegen frei auf GitHub (k2-fsa/sherpa-onnx Releases). Modelle
  (~1,1 GB) lädt das Programm beim ersten Start nach `modelle/` daneben.
- Ton lesen per PyAV (bringt ffmpeg mit) – die App speichert webm/Opus.
- Ablauf: erst Sprecher trennen, dann jeden Beitrag (≤ 28 s Stücke) einzeln
  durch Whisper. Ausgabe wie noScribe: `[hh:mm:ss] S00: …`, S00 = wer am meisten
  redet (meist SL). Passt direkt in „📝 Transkript → Prompt".
- Getestet mit erzeugtem deutschem Dialog (3 Piper-Stimmen, 2 männlich):
  - Stimmabdruck **TitaNet** trennte als einziges alle 3 richtig (WeSpeaker und
    3D-Speaker legten die Männer zusammen). Mit Personenzahl exakt, automatisch
    (Schwelle 0,7) eine Stimme zu viel.
  - Whisper verschluckte ohne Stille am Ende das letzte Wort jedes Beitrags →
    0,2 s Stille vorne, 1 s hinten.
  - Whisper „small" kaum schneller als „turbo", aber schlechter → nur turbo.
  - Tempo: Faktor 0,7–0,9 auf 4 Kernen (Container). ThinkPad grob 3–5 h für 4 h Ton.
- Echte Tischaufnahme (ein Mikro, Durcheinanderreden) noch ungetestet.
- Release: eigenes Zip `Transkribierer.zip` am GitHub-Release (Build am
  Windows-PC, Anleitung im Spec-Kopf). Danach in der App den noScribe-Knopf
  auf den Transkribierer umstellen.

## 1.5.24 (30.10.2026): Treffer-Meldung am Handy, alle Spieler heilen

- **Treffer-Meldung:** Trägt der SL einen Treffer gegen eine Spieler-Figur ein
  (`apply_hit`, auch über einen gemeldeten Spieler-Angriff), bekommt der
  Getroffene am Handy eine Meldung: Zeile 1 „🩸 Wolkenhai trifft dich – 1 Wunde"
  (bzw. angeschlagen / außer Gefecht), Zeile 2 Stand + Abzug auf Proben. Der
  Angreifer ist der Aktive (verdeckte Gegner nur mit Tarnnamen). Rote Kante,
  kurzes rotes Glimmen am Bildrand (nur opacity animiert), antippen schließt.
  Vorher erfuhr der Spieler es gar nicht (Kalle beim Testen).
- **Heilung** (`apply_heal`) meldet sich genauso, grüne Kante.
- **Alle Spieler heilen** (`heal_players`): Knopf im Kampf-Panel des SL,
  sichtbar nur wenn kein Gegner mehr steht und ein Spieler verletzt ist, dazu
  oben in der 🩹-Heilauswahl. Ganz heil (wach, 0 Wunden, nicht angeschlagen),
  auch pausierte; Verbündete/Gegner bleiben. Rückgängig mit ↶.
- Nachrichten haben dafür optional `art` („getroffen"/„geheilt"); Spieler gegen
  Spieler: der Getroffene bekommt nicht zusätzlich die „X trifft Y"-Meldung.

## 1.5.23 (30.10.2026): Spielabend aufnehmen → Protokoll-Prompt

Kalle: ganzen Abend aufnehmen, daraus 1–2 Seiten Story-Protokoll, Sprecher ohne
Ansagen, Kämpfe nur kurz. Vorgaben: Software gratis, lokal; nichts mit Handys
(gehen aus, Akku); höchstens ein Tischmikro kaufen. Recherche dazu im Projekt-
Ordner (`recherche/spielabend-protokoll.md`). Gebaut „Stufe 1":
- **Aufnahme im SL-Browser** (`web/static/aufnahme.js`, MediaRecorder, Opus
  48 kbit/s ≈ 90 MB für 4 h). Über `localhost` braucht der Browser kein HTTPS
  fürs Mikro. Alle 10 s ein Stück an `/api/aufnahme/stueck`, der Server hängt
  an `data/aufnahmen/<datum_zeit>.webm` an – Absturz kostet höchstens Sekunden.
  Stücke strikt nacheinander senden (Reihenfolge = gültige Datei). Bildschirm-
  Wachhalten (Wake Lock), Warnung beim Tab-Schließen, Mikro abgezogen → Ende.
  Server neu gestartet (409) → Browser fängt eine neue Datei an.
- **Kampfzeiten mitschreiben** (`server/aufnahme.py`, aus `broadcast_state`):
  Kampf = Runde > 0 UND noch ein Gegner steht. Nur auf Abräumen zu warten
  reichte nicht – sonst wäre nach dem letzten Treffer alles „Kampf". Gemerkt
  werden Beginn/Ende, Gegner („3× Ork"), Rundenzahl, Figur → Spielername.
  Bewusst KEIN Kampfverlauf (Kampf-Protokoll ist abgelehnt).
- **📌 Merken** (Kopfleiste und Panel): Zeitmarke ohne Nachfrage, kommt im
  Prompt als „besonders erwähnen".
- **Transkript → Prompt:** noScribe (github.com/kaixxx/noScribe, NICHT
  noscribe.ai – das ist ein gekaperter Bezahldienst) macht aus dem Ton ein
  HTML/TXT-Transkript. Das wählt der SL im Panel, der Server entfernt das HTML
  und baut den Prompt (Stil, Namen, Kampfzeiten, Marken, Transkript), speichert
  `…-transkript.txt`/`…-prompt.txt` daneben. Dialog: kopieren + claude.ai öffnen
  oder als Datei.
- Panel „🎙 Aufnahme & Protokoll" startet zugeklappt (Vorbereitungs-Panel).
- **Pegelbalken** während der Aufnahme + leiser Hinweis nach 90 s Stille (sonst
  merkt man erst nach dem Abend, dass das Laptop-Mikro oder ein stummes Headset
  lief). Breite per `transform`, nicht `width`. Mikro-Auswahl erscheint schon
  vor dem Start, sobald der Browser das Mikro einmal erlaubt hat.
  Kalle: nicht nerven, nur informieren, eher im Hintergrund → Kopfleiste als
  neutrale Pille mit Mini-Pegel; bei Stille wird nur der Punkt grau („kein Ton?"),
  im Panel eine graue Zeile. Keine Warnfarbe.
- Knopf „⬇ noScribe herunterladen" → noscribe.de (offizielle Seite, neueste
  Version; die GitHub-Releases haben keinen Windows-Installer).
- Offen: Stufe 2 = Transkription direkt in der App (faster-whisper + pyannote,
  mehrere GB) – erst, wenn noScribe nervt. Tondatei hat keine Längenangabe im
  Kopf (MediaRecorder); ffmpeg/noScribe stört das nicht, manche Player zeigen
  keine Gesamtdauer.

## 1.5.22 (29.10.2026): Offline-Hinweis entschlackt

Kalle: Handy-Ansicht soll clean und hochwertig wirken, der Offline-Hinweis war
ab 25 s eine Textwand (Rot-Titel, Warnkasten, Absätze, iPhone/Android-Pfade,
Adresse). Varianten auf `_lab_offline.html`, Kalle wählte **B**:
- Erste 25 s: Ring + „Verbindung kurz weg / Verbinde neu …" + ein Satz + Knopf.
- Ab 25 s (oder sofort bei erkanntem Mobilfunk) von selbst zwei Prüfpunkte:
  ① Mobile Daten aus ② Handy-IP beginnt mit … (Mobilfunk erkannt → Punkt 1
  betont, Titel „Handy ist auf Mobilfunk").
- Kein Rot, kein Warnkasten, keine Sekunden/Versuchszahl, keine Adresse mehr.
- innerHTML nur bei echter Änderung neu setzen – sonst springt der Ring bei
  jedem Verbindungsversuch zurück.
- Nicht gewählt: A (Tipps erst auf „Hilfe"), C (erst nur Leiste oben).

## 1.5.21 (29.10.2026): Hinweis Adressbereich

Kalle: Info für Spieler, wenn ihre IP nicht im Adressbereich des SL-Laptops liegt.
Erkennen kann die App das am Handy nicht (falsches Netz = Seite lädt gar nicht,
eigene IP liest der Browser nicht aus). Darum nennt sie den Bereich überall dort,
wo Spieler oder SL nachsehen:
- `adressBereich(ip)` in app.js: erste drei Zahlen („192.168.178."), /24 angenommen.
- SL „Beitritt": Zeile unter der Adresse, wie man am Handy die IP findet (hinter ⓘ).
- Einladungstext + QR-Bild: „Geht nicht? Handy-IP muss mit … anfangen".
- Handy-Offline-Hinweis (ab 25 s): „Richtiges WLAN?" mit Bereich + Weg zur IP.
- START-HIER.txt Punkt 1: Schnelltest (Fritzbox-Gast = 192.168.179.x).

## 1.5.20 (25.10.2026): Karten am Handy flüssiger

Kalle: Karten am Handy wirken „ganz leicht laggy". Gemessen (Chromium, Handy-
Größe, CPU 4× gedrosselt, Leerlauf 3 s):
- **Ursache:** pulsierende `box-shadow`-Animationen. Ein animierter Schatten
  ist nicht komponiert – der Browser malt das Element samt Inhalt in JEDEM
  Frame neu. Schlimmster Fall das Einladungs-Glimmen der verdeckten Großkarte
  (`tapInvite`): ~2,3 s Mal-Arbeit in 3 s. Dazu `jokerRow` an der Zonen-Scheibe
  dessen, der dran ist (läuft praktisch den ganzen Kampf) und an der Joker-Zeile,
  `jokerGlow` auf der Joker-Karte, `awaitPulse`/`awaitBig` auf Rückseiten.
- **Fix:** Schein fest gemalt auf eigener Ebene (`.flip-back::after`,
  `.flip-inner::before`, `.combatant.joker-holder::after`,
  `.zone-token.active::before`), animiert wird nur `opacity` (Keyframe
  `glimmen`). Danach Leerlauf ≈ 0 ms Malen. Optik praktisch gleich.
- TV-Kacheln unverändert (`overflow: hidden` schneidet den Schein ab, TV wird
  nicht verbessert).
- Bleibt: liegt ein Joker auf dem Tisch, laufen seine SVG-(SMIL-)Animationen
  weiter und kosten am Handy etwas – gewollte Show.
- Regel für später: **kein animierter `box-shadow`** auf Karten/Zeilen;
  Leuchten = fester Schatten auf Pseudo-Ebene + `opacity`-Animation.

## 1.5.19 (25.10.2026): Handy aufgeräumt, Runde 2

- Kalle wählte aus neuen Aufräum-Ideen (Handy 1–5, SL 7):
  - **Ein Dran-Hinweis:** nur noch die Leiste oben; kommt man als Nächstes,
    steht dort hervorgehoben „⏳ Gleich bist du dran". Kasten „Gleich bist du
    dran" und Zeile „Warte auf Freigabe" unter der Karte sind weg (bleibt nur
    die Uhr, wenn man dran ist).
  - **Eigene Zeile in der Reihenfolge** ohne „Du", „WC", Bennies und Wunden
    (steht alles im Kopf), `schlank` in `combatantRow`.
  - **Reihenfolge am Handy einzeilig** (CSS `body.player .order …`).
  - **Leerer Bogen = eine Zeile** „📜 Charakterbogen ausfüllen ✎".
  - **Bereiche selbst sortieren:** ⚙ → „Reihenfolge der Bereiche" mit ▲▼,
    gemerkt pro Handy (`localStorage.handyBereiche`). Standard: Reihenfolge,
    Zonen, Bogen, Nachrichten. Ziehen wie beim SL geht am Handy nicht (HTML5-
    Drag kennt keinen Touch), darum Pfeile.
  - **⚙ am Handy:** Ton/Vibration, Kartenrückseite und „Spiel verlassen"
    (`spielerMenueHtml`, render() füllt `#spieler-menue`). Das Menü schließt bei
    Klicks darin nicht mehr (Ziel nach Neuzeichnen nicht mehr im Dokument).
  - **SL: Nachricht/Bild/Bennies** startet zugeklappt, Pool im Titel; einmalig
    zugeklappt auch bei gemerktem Zustand (`collapsed._nachrichtZu`).

## 1.5.18 (23.10.2026): Netzwerk-Hilfe in EINEM Skript

- Kalle: vier Skripte (Firewall/WLAN je hin und zurück) sind zu viel. Jetzt
  nur noch `Netzwerk-einrichten.bat` (Firewall + WLAN) und
  `Netzwerk-rueckgaengig.bat`; die ps1 hat dafür die Aktionen `Einrichten`
  und `Zurueck` (jeder Teil einzeln abgesichert). Die Einzel-Aktionen bleiben
  für den Knopf in der App (nur Firewall) und `werkzeuge/netzwerk-test.ps1`.
- Die alten vier .bat im Ordner Netzwerk-Hilfe verschwinden beim Update von
  selbst (der Updater ersetzt Ordner komplett). Die alten .bat im Hauptordner
  und die `*.neu`-Reste räumt die App beim ersten Start nach dem Update weg
  (`updater_nachziehen`) – vorher liegen sie noch da, das ist normal.

## 1.5.17 (23.10.2026): Netzwerk-Hilfe mit Rückgängig

- Anlass: Kalle fragte, ob die Skripte wirklich helfen – die App läuft oft auf
  dem Laptop eines Kumpels, dessen Einstellungen danach wieder stimmen müssen.
- **Befund:** `WLAN-Stromsparen-aus.bat` war kaputt (PowerShell-Befehl ohne
  Anführungszeichen → Syntaxfehler, tat nie etwas). `Firewall-freigeben.bat`
  half nicht, wenn Windows die App still sperrt: Nach „Abbrechen" im Fenster
  „Zugriff zulassen?" legt Windows Blockier-Regeln für die .exe an (am Jonsbo
  zwei, Profil Öffentlich), und Blockieren schlägt Freigeben.
- **Neu:** Ordner `paket/Netzwerk-Hilfe/` mit vier .bat (holen sich die
  Adminrechte selbst, Doppelklick reicht) und `netzwerk-hilfe.ps1`, das die
  Arbeit macht:
  - Firewall: Port-Regel + Programm-Regel für die .exe (dann fragt Windows
    nicht mehr und kann keine neue Sperre anlegen) – nur wenn noch keine
    passende Regel da ist; vorhandene bleiben samt ID stehen, die Sicherung
    merkt sich die IDs der neu angelegten. Blockier-Regeln der App
    **ausschalten** (nicht löschen), „alle eingehenden blockieren" aufheben.
    Warnt bei Fremd-Firewall und Firmen-Richtlinie.
  - WLAN: Haken „Computer kann das Gerät ausschalten" weg (Ausweg über
    Registry `PnPCapabilities=24`, wenn das Cmdlet scheitert – am Jonsbo bei
    „WLAN 2") und Energieplan → Drahtlosadapter → Energiesparmodus auf
    Höchstleistung (Netz + Akku).
  - **Rückgängig:** Vorher-Zustand liegt in `%ProgramData%\Sundered Skies
    Initiative\*.json` (nicht im App-Ordner – sonst weg beim frischen
    Entpacken). Mehrfaches Freigeben überschreibt die erste Sicherung nicht.
    `…-rueckgaengig.bat` stellt exakt her und löscht die Sicherung.
  - Mit nachgebauten Windows-Befehlen unter pwsh (Linux) durchgespielt:
    Hin und zurück ergibt genau den Ausgangszustand. **Am Jonsbo echt
    getestet (23.10.2026)** mit `werkzeuge/netzwerk-test.ps1` (in Admin-
    PowerShell): 2 Blockier-Regeln aus und wieder an, .exe-Regel angelegt und
    entfernt, WLAN über Registry-Ausweg, Ergebnis „GLEICH".
- Der Knopf „Firewall freigeben" in der App nutzt jetzt dasselbe Skript
  (fällt auf netsh zurück, wenn es fehlt).
- **App hält den Laptop wach**, solange sie läuft (`winnet.wach_halten`,
  `SetThreadExecutionState`) – ändert keine Einstellung. Deckel zu = schläft.
- Alte Skripte im Hauptordner räumt der Updater weg (`AUSGEMUSTERT`).
- Test `tests/test_netzwerk_hilfe.py`: Ports/Regelname wie in der App, nur
  ASCII, CRLF, jede .bat ruft eine gültige Aktion.

## 1.5.17 (23.10.2026): SL-Treffer in einem Tipp

Kalle: „Drücke meistens Treffer, wähle den Spieler – dann kommt halt
angeschlagen, nicht wie viele Treffer." Die Stärke stand oben in der Zielwahl,
vorgewählt „Erfolg"; wer gleich das Ziel antippte, bekam nur 😵.
Vorschläge A/B/C in `web/static/_lab_treffer.html`, Kalle wählte **B**:
- 🎯 Treffer: eine Zeile pro Ziel mit 😵 / +1 / +2 / +3 daneben, ein Tipp
  (`trefferWahlHtml`, `trefferAuf(id, shift, stufe)`). War das Ziel schon
  angeschlagen, heißt der erste Knopf „1 🩸" (SWADE). Shift lässt offen.
  Schadensfeld (Kampfhilfe) jetzt über 🧮 pro Zeile. Board-Tipp nimmt weiter
  die per Taste 0–3 vorgewählte Stärke.
- 🩹 Heilung: dieselbe Liste (`App.trefferWahl = "heil"`), auch Ausgeschaltete
  und der Aktive; Knopf sagt, was passiert (wach / −1 🩸 / 😵 weg). `heilAuf`.
- Leiste: vorn nur Treffer + Heilung, 😵 ☠ 🔄 ⚙ hinter ⋯ (`App.leisteMehr`).
  „💥 selbst getroffen" ist aus der Leiste raus (Taste T geht weiter).
- Nicht gewählt: A (Ziel, dann großes „wie schlimm?"), C (Stärke klappt am Chip auf).

## Unveröffentlicht (nach 1.5.15, 22.10.2026): Handy-Design 1B, 2B, 3B, 4B

- Kalle hat aus zehn Design-Vorschlägen gewählt; Varianten lagen in
  `web/static/_lab_design.html` (bleibt als Musterseite). Gebaut, nur Handy:
  - **Zustand unter dem Namen** (`kopfZustand` in tisch.js, ersetzt
    `bigStatusDisplay`): „😵 Angeschlagen ●○○ −1" als schmale Zeile statt zwei
    großer farbiger Kästen unter der Karte.
  - **Angeschlagen ohne Erklär-Kasten:** die Frage „Willenskraft oder
    Konstitution geschafft?" steht als Zeile über den Daumen-Knöpfen
    („✓ Geschafft" / „🪙 Benny"), `daumenKnopf` → `.mit-frage`.
  - **Goldrand um den Bildschirm**, solange man dran ist (`.dran-rahmen`, fest,
    keine Animation, z-index über Daumen-Leiste und Zielwahl, unter Nachrichten).
  - **Bennies als Münzen** neben dem Zustand (`muenzenKopf`); Antippen →
    Rückfrage → Anfrage „🪙 Benny ausgeben" an den SL (wie über „Anfragen").
    Ohne Anfragen nur Anzeige. Erst rechts neben „Runde" probiert: da brach der
    Name buchstabenweise um.
- Nicht gewählt: Zielwahl-Kacheln, leere Zonen einklappen, weniger Chips,
  aktive Zeile fetter, Toast an die Leiste, Gegner in Zonen stapeln.

## Unveröffentlicht (nach 1.5.14, 15.10.2026): Treffer/KO für alle

Kalle: „Wenn ein Spieler jemanden ausschaltet oder trifft, kriegen die anderen
keine Nachricht." War nie drin (seit 1.1 ging die Meldung nur an den Angreifer).
`_do_resolve_attack` schickt jetzt bei Treffer/KO zusätzlich eine kurze
Meldung („☠ Tessa schaltet Ork aus") an alle übrigen Spieler – Ziel ist die
Liste der anderen Spieler-IDs, der Angreifer bekommt nicht doppelt. Daneben /
„steckt es weg" bleibt beim Angreifer. Am Handy als Kampf-Toast, nicht im
SL-Nachrichtenfeld. Test: `test_treffer_und_ko_sehen_auch_die_anderen`.

## 1.5.14 (15.10.2026): SL-Nachrichten + Flüstern

Kalle: „Nachrichten vom SL sehen aus wie ein Kampf-Log … und wenn der SL einem
einzelnen Spieler was schickt, sollen die anderen nichts mitbekommen."

- Handy-Feld „Nachrichten vom Spielleiter" zeigt nur noch, was der SL schreibt.
  Angriffsergebnisse (`sender: "kampf"`) und Mimis Miau bleiben reine Toasts.
- **Flüstern serverseitig:** `Game.nachrichten_fuer(player_id)` – jedes Handy
  bekommt nur „an alle" + die an sich selbst. `broadcast_state` baut dafür pro
  Handy eine flache Kopie der Spieler-Fassung mit eigener Nachrichtenliste
  (Rest geteilt). TV und noch nicht beigetretene Handys sehen nur „an alle".
  Vorher ging alles an alle Handys und wurde nur im Browser ausgeblendet.
- Optik: Geflüstertes violett umrandet („🤫 Nur an dich" / „🤫 Der Spielleiter
  flüstert dir zu"), beim SL „🤫 nur an Tessa" im Verlauf, Empfänger-Liste mit 🤫.
- **Flüstern an mehrere** (Kalle: „Kann man auch an 2 flüstern?"): Empfänger
  „🤫 Mehrere flüstern …" zeigt Antipp-Knöpfe je Spieler. `target` ist dann eine
  Liste von Spieler-IDs (`_nachricht_an` in game.py); Bennies gehen nur an die
  Gewählten. Am Handy: „🤫 Nur an dich und Korgo". Die Empfänger-Wahl beim SL
  merkt sich jetzt `App.msgZiel` – sprang vorher bei jedem Update auf „Alle".
- Tests: `test_gefluestertes_nur_beim_empfaenger`, `test_fluestern_an_mehrere`,
  `test_broadcast_fluestern_nur_an_ziel_handy`.

## Unveröffentlicht (nach 1.5.12, 15.10.2026): Bild-Upload vom Handy

Kalle: „Bild hochladen vom Handy – es passiert einfach nichts." Ursache: die
`<input type=file>` stehen in der Ansicht, die `render()` bei jedem
Server-Update neu baut. Solange am Handy Galerie/Kamera offen ist, liegt die
Seite im Hintergrund; kommt in der Zeit ein Update (anderer Spieler, Leitung
kurz weg), ist das angetippte Feld schon ersetzt und sein `change` erreicht den
Handler an `document` nicht mehr – kein Upload, keine Meldung. Nachgestellt mit
Playwright (Handy-Ansicht, zweiter Spieler tritt bei, während die Auswahl offen ist).

- Fix (`ereignisse.js`, „Dateiauswahl über EIN festes Feld"): ein Klick auf ein
  Datei-Feld öffnet stattdessen ein festes, unsichtbares Feld direkt an
  `<body>`, das `data-act`/`data-id`/... übernimmt. Gilt für alle Upload-Stellen
  (Spieler: Charakterbild, Kartenrückseite; SL: Nachrichtenbild, Vorlagen,
  Rückseite, Sicherung laden). Dasselbe Bild zweimal wählen geht weiterhin.
- Neue Datei-Felder brauchen nichts Besonderes: `data-act` setzen, im
  change-Handler behandeln – fertig.

## 1.5.12 (15.10.2026): Spieltest Optik Handy + SL

Kalle: „wie es für Spieler und SL aussieht, erst Vorschläge". Kampf mit SL,
4 Handys und TV durchgespielt, 11 Vorschläge, Kalle wählte (TV vorerst egal):

- **Karte aufdecken bei getrenntem Handy** (`Game._offline_aufdecken`): ist
  eine Spielerfigur dran, deren Handy nicht verbunden ist (oder die gar keins
  hat), deckt der Server ihre Karte auf - beim Drankommen und wenn das Handy
  während des Zugs wegbricht. Sonst blieb sie den ganzen Zug und danach
  verdeckt. Mit Handy deckt der Spieler weiter selbst auf (Kalle: „nur wenn
  Spieler disconnect"). Tests in test_game.py.
- **„Du bist dran!" nur noch einmal**: der große Balken unter dem Namen ist
  weg, die mitlaufende Leiste oben wird dafür golden. Vor der Freigabe stand am
  eigenen Handy „Vela ist dran" - jetzt „Du bist dran, sobald der Spielleiter
  freigibt".
- **Zielwahl am Handy** mit Bild und ausgeschriebenem Zustand („angeschlagen",
  „1 Wunde", sonst „unverletzt"); verdeckte Gegner bleiben unscharf.
- **Kampfzonen am Handy kompakter** (unter 520 px): schmale Beschriftung,
  kleinere Figuren, zwei pro Zeile statt einer - Board etwa halb so hoch.
- **Lange Namen**: Beitritts-Kacheln trennten „Windreiteri|n" (jetzt kleineres
  Bild, ganze Wörter); im Handy-Kopf bleiben Runde und „Verlassen" rechts, der
  Name bricht selbst um.
- **Erholen-Knöpfe gleich groß** („Erholt" und „Benny ausgeben").
- **SL-Hinweis** (`toast`) erscheint über der unteren Leiste statt auf ihr.

## 1.5.11 (14.10.2026): Stabilitätstest Runde 2

Kalle: „weiter testen, Stabilität und Bugs". Diesmal Verbindungen, viele Handys,
Speichern/Laden, Zufalls-Aktionen (Fuzzing aller SL-Aktionen: Deck und
Spielstand bleiben sauber). Behoben:

- **Ein hängendes Handy fror den ganzen Tisch ein** (`Hub.broadcast_state`):
  Spielstand ging nacheinander und ohne Frist raus. Nimmt ein Handy nichts mehr
  an (WLAN weg, Leitung noch nicht tot), läuft der Sendepuffer voll und JEDES
  Senden hing daran – im Test über 2 Minuten Stillstand, SL und andere Handys
  flogen raus. Jetzt an alle gleichzeitig mit 3 s Frist (`SENDE_FRIST`); wer
  nicht annimmt, wird aufgegeben und verbindet sich selbst neu.
- **Handy zeigte „Getrennt", obwohl verbunden** (verbindung.js, tv.js): nach dem
  Aufwachen kappt der Heartbeat die alte Leitung, Fokus baut sofort eine neue.
  Das späte `onclose` der alten stellte die NEUE auf getrennt: Hinweis blieb
  stehen, Heartbeat aus, beim SL „offline". Handler prüfen jetzt, ob sie noch
  die aktuelle Leitung sind (`leitungVerloren`); der Heartbeat wartet nicht mehr
  auf `onclose`.
- **Server: Spieler „offline" nach Neuverbinden**: das Ende der alten Leitung
  setzte den Spieler offline, obwohl die neue schon lief; die Stille-Wache ließ
  den Status alle 5 s kippen. Jetzt zählt pro Spieler die frischeste Leitung.
- **Strom/Akku weg beim Speichern → alle Charaktere weg**: roster.json voller
  Nullbytes, App startete leer, erste Änderung überschrieb auch die .bak.
  Jetzt `fsync` vor dem Tausch, Laden fällt auf die .bak zurück
  (`_lade_liste`, kaputte Datei bleibt als `.kaputt`), und nur eine lesbare
  Datei wird zur .bak.
- **Unlesbare session.json**: „Fortsetzen" tat nichts, die Frage blieb stehen,
  Spieleraktionen zählten nicht, gespeichert wurde nichts. Jetzt endet die Frage.
- **Handyfotos zu groß** (aktionen.js `bildFuersHochladen`): 4–20 MB pro Foto,
  über 8 MB lehnte der Server ab, darunter lud jedes Handy am Tisch das Bild in
  voller Größe. Jetzt vor dem Hochladen auf max. 1600 px (JPEG 0,85, PNG bleibt
  PNG wegen Transparenz; GIF und kleine Dateien unverändert). Test: 11,4 MB →
  0,9 MB.
- **Import ohne Charakter-IDs** (von Hand gebaute Sicherung): jeder folgende
  Beitritt scheiterte mit KeyError. `_gepruefte_liste` vergibt fehlende/doppelte IDs.
- Geprüft ohne Befund: lange Sitzung (400 Runden: Speicher, Sitzungsdatei,
  Tempo bleiben gleich), Updater (abgebrochener Download fasst nichts an).
- Tests: tests/test_stabilitaet.py (ohne Fix rot).

## 1.5.11 (14.10.2026): Kein „Gast"/„Nur zuschauen" mehr

- Anlass: Wer am Handy „👁 Nur zuschauen" tippte, wurde trotzdem als Figur
  „Gast" angelegt und stand in Reihenfolge und Zonen (Kalle: „Gast macht ja
  überall mit??").
- Beitritt nur noch mit Charakter: aus der Liste, „Weiter als …" oder „Neuen
  Charakter erstellen". Knopf entfernt (`renderJoin`), `doJoin` sendet ohne
  Charakter nichts, `add_guest_combatant` gelöscht.
- Server lehnt `join` ohne `characterId` ab (`joinError`, `grund:
  "ohne-charakter"`; beim stillen Wiederbeitreten ohne Meldung → Handy zeigt
  die Charakterwahl). Ausnahme `hat_eigene_figur`: Gerät hat schon eine Figur
  im Kampf (Gast aus alter Sitzung) → bekommt sie zurück, keine zweite.
- Zuschauen ohne Figur: TV-Ansicht (unverändert).

## 1.5.10 (14.10.2026): Reihenfolge schneidet nichts mehr ab

- SL-Reihenfolge (v. a. zweispaltig): Abzeichen hinter dem Namen wurden rechts
  abgeschnitten („verdeckt", „Gruppenkarte", Bennies). Jetzt Name oben,
  Abzeichen darunter (die Kartenminiatur macht die Zeile ohnehin so hoch).
  Wird es trotzdem eng, schrumpfen erst Zone und „↓ danach", dann bricht die
  Abzeichen-Zeile um – abgeschnitten wird nichts mehr.
- „Verdeckt" für den SL kein Abzeichen mehr, sondern 🫥 vorn am Namen plus
  gestrichelter Unterstrich (auch an der Gruppenkarten-Zeile, wenn ein
  Mitglied verdeckt ist).

## 1.5.9 (14.10.2026): Spieltest – Zugfolge repariert

Kalle: „testen und szenarien". Kampf im Browser durchgespielt (SL + 4 Handys:
Beitritt, neuer Charakter am Handy, Aufdecken, Angriffe, Abwarten/Eingreifen,
Neuladen, Nachzügler mitten in der Runde, Joker, Bögen, Spickzettel, TV,
Laptop-Neustart mit Fortsetzen/Verwerfen) plus Zufalls-Stresstest (400 Kämpfe,
Deck immer 54 verschiedene Karten). Behoben:

- **Zugfolge** (`_kann_dran_sein`/`_advance_active` in game.py): der Zug ging
  stumpf an den Nächsten in der Liste. Folgen: nach einem **Eingreifen** bekam
  ein schon fertiger Gegner einen zweiten Zug; **K.O.**, **pausierte**,
  abwartende und kartenlose (Nachzügler) Figuren wurden „dran"; am Rundenende
  stand noch ein Pausierter als aktiv da, also teilte die Leertaste nicht aus.
  Jetzt überspringt der Server dieselben Figuren wie die Anzeige „danach: …"
  (`naechsterAkteur` in app.js, dort zusätzlich abwartende/kartenlose).
  „Freigeben" nach dem Rundenende fängt nicht wieder beim Ersten an.
- K.O.-Figuren konnten abwarten (`_do_hold` prüfte `c["out"]`, das gibt es nicht).
- **Neuer Charakter am Handy** kannte seine eigene ID nicht: nach Laptop-Neustart
  + „Verwerfen" kam der Spieler als namensgleicher Gast ohne Bogen zurück. Das
  Handy merkt sich die ID jetzt (spieler.js).
- Bogen-Ansicht: „Korgo gespielt von Korgo" → nur, wenn der Spielername anders ist.
- Tests: `test_nach_eingreifen_…`, `test_zug_ueberspringt_…` u. a. in test_game.py.

## Unveröffentlicht (nach 1.5.7, 05.10.2026): Bögen für alle, Gegner-Spielwerte

- Kalle: SL soll die Charakterbögen sehen, **die Mitspieler auch**. Nur lesen –
  eintragen bleibt Sache des Spielers. Zu öffnen über: Token-Popup („📜
  Charakterbogen"), SL-Rechtsklick („📜 Bogen"), Bibliothek → Charaktere („📜",
  auch außerhalb des Kampfs) und am Handy unter „Mein Charakter" → Mitspieler.
  Blatt `bogenAnsichtHtml()` in bogen.js (`App.bogenAnsicht = {id, quelle}`);
  Lese-Ansicht `bogenLesenHtml()` teilt sich der eigene Bogen.
- **Gegner-Spickzettel**: Feld „📜 Spielwerte" (Freitext, max. 3000 Zeichen) in
  Gegner-/Verbündeten-Vorlagen und im Figur-Editor (`kampfwerteFelder`). Freitext,
  damit man den Werteblock aus dem Regelbuch hineinkopieren kann; „Wort:" am
  Zeilenanfang wird fett, „•/-/*" wird Aufzählung; „Attribute:" wird ein Raster
  aus fünf Kacheln, „Fertigkeiten:" eine Liste Name/Würfel, „Titel:" allein eine
  Überschrift (Kalle: Attribute als Fließtext zu unaufgeräumt). Reist über `_kampfwerte` mit
  (Vorlage → Kampf → vorbereiteter Kampf); vorbereitete Kämpfe holen die
  Spielwerte beim Starten frisch aus der Bibliothek (`vorlage`).
- Gegner-Spielwerte bekommen die Handys NICHT (`_fuer_spieler` streicht sie),
  die von Verbündeten schon.
- Gemerkt, nicht gebaut: **Sprachsteuerung** für den SL (Kalle überlegt noch).

## 1.5.7 (03.10.2026): app.js aufgeteilt, Tests auf GitHub

- **app.js (5 300 Zeilen) in 11 Dateien geschnitten**, Inhalt unverändert –
  nur an den vorhandenen Abschnitts-Überschriften getrennt: `app.js` (Kern) →
  `verbindung.js` → `dialoge.js` → `tisch.js` → `render.js` → `sl.js` →
  `bogen.js` → `spieler.js` → `ereignisse.js` → `aktionen.js` → `start.js`.
  Warum: schneller finden, weniger Git-Konflikte zwischen den PCs.
- Klassische Scripts, gemeinsamer globaler Bereich (kein Build, keine Module –
  sonst müsste jede der ~hunderten Funktionen exportiert werden). Einzige
  Falle: Code, der beim LADEN läuft (nicht in einer Funktion), darf nur auf
  frühere Dateien zugreifen – Funktions-Hoisting gilt nur innerhalb einer Datei.
  Geprüft per Skript (keine Ladezeit-Zugriffe nach vorn) und im Browser:
  SL + Spieler beitreten, Runde, Aufdecken, Treffer, Rechtsklick-Menü, TV –
  keine Fehler in der Konsole.
- `ASSET_VERSION` bleibt in `app.js`. Beim Release `?v=` jetzt in allen
  Script-Tags von `index.html` hochzählen.
- **GitHub Actions** (`.github/workflows/tests.yml`): pytest bei jedem Push.

## 1.5.6 (30.09.2026): Ohne Wahl: Profilbild, sonst Inseln

- Stefan: Die Porträt-Rückseite war gut, wenn der Spieler schon ein
  Charakterbild hat – sonst die Inseln (Variante „D" der Musterseite
  (lokale Vorschau, nicht im Git): eigene Zeichnung + Kompass).
- `rueckseite` jetzt: None = **automatisch** (Charakterbild, falls vorhanden,
  sonst Tisch-Rückseite – wie vor 1.5.5, auch für Gegner), `"standard"` =
  bewusst die Tisch-Rückseite, `"profil"`, `"/uploads/…"`. Die Auswahl am
  Handy markiert, was gerade tatsächlich gilt.
- Unterer Verlauf der Bild-Rückseite 0.75 → 0.6 (genau wie Variante D).

## 1.5.5 (30.09.2026): Spieler wählen ihre Kartenrückseite

- Stefan: Jeder Spieler soll selbst wählen, was hinten auf SEINEN Karten
  ist: die Standard-Rückseite des Tisches (Inseln), sein Profil
  (Charakterbild) oder ein eigenes Bild.
- Am Handy unter dem Ton-Schalter: „🂠 Kartenrückseite: …" – aufgeklappt drei
  kleine Karten zum Antippen. Profil ohne Charakterbild bzw. Eigenes ohne Bild
  öffnen direkt die Bildauswahl.
- Feld `rueckseite` an Figur und Charakter (None / `"profil"` /
  `"/uploads/…"`), gemerkt am Charakter (kommt beim nächsten Abend wieder,
  übersteht Bearbeiten im Roster), Aktion `set_figur_rueckseite` – Spieler
  nur für die eigene Figur, kein Rückgängig-Schritt (reine Optik). Das eigene
  Bild zählt beim Aufräumen als benutzt und kommt mit in die Sicherung.
- **Verhaltensänderung (in 1.5.6 wieder zurückgenommen):** Früher bekam jede Figur mit Charakterbild
  automatisch das Porträt als Rückseite. Jetzt ist Standard überall die
  Tisch-Rückseite; das Porträt nur, wer „Profil" wählt. (Gegner zeigen damit
  auch keine Porträt-Rückseite mehr - verdeckte Gegner verraten sich so nicht.)
- Joker bleibt geheim: alle Karten EINER Figur haben dieselbe Rückseite.
- Testen ohne echten Spielstand: Server mit Umgebungsvariable `SWI_DATA_DIR`
  auf einen leeren Ordner starten (hier lokal als Startkonfiguration
  `sundered-skies-probe8766` in `.claude/launch.json`, nicht im Git).

## 1.5.4 (30.09.2026): Kurzer Handy-Name pnp.local

- Stefan: `pen-and-paper.local` war am Handy zu lang zum Tippen. Der
  mDNS-Name ist jetzt `pnp` (`HOSTNAME` in `server/paths.py`), die Adresse
  also `http://pnp.local:8000/`. Getestet: Windows löst `pnp.local` auf,
  `/api/info` antwortet. Android kann `.local` je nach Version nicht – dort
  bleiben IP-Adresse und QR-Code.
- Nebenbei: der Start-Hinweis im Konsolenfenster nannte immer Port 8000,
  auch wenn die App auf einen Ausweich-Port gewichen war.

## 1.5.3 (30.09.2026): Mimi wackelt Knöpfe nur an

- Stefan: Mimi darf nicht wirklich z. B. neu austeilen. Tat sie nie (kein
  Klick, nichts an den Server – getestet: 0 Klicks, Spiel unverändert), aber
  das „Drücken" (kleiner + Goldrahmen) sah echt aus. Jetzt nur noch ein
  Anwackeln (`miAnwackeln`) und „*stups*"/„hihi" statt „*klick*".

## 1.5.2 (30.09.2026): Mimi als rote Tigerkatze, versorgen, dosierter Schabernack

- **Neues Aussehen** (`catSVG(art)` in mimi.js; mehrere Runden mit Stefan):
  schlanke, helle **Tigerkatze** (gestreift) mit rotem Umhang (glatt, mit
  Goldborte und Spange) – frech, verspielt, clever, cool. Athletischer Körper
  (flacher Rücken, hochgezogene Taille – die Ellipse wirkte „fett"), große
  spitze Ohren, scharfe Mandelaugen mit Schlitzpupille, verschmitztes
  Grinsen, Schnurrhaare nach hinten zur Backe, alle vier Beine gleich geformt
  mit Pfote/Zehen, geringelter Schwanz. Verworfen: runde Kulleraugen
  („drogenabhängig"), Bengal-Rosetten (gezeichnet nicht schön), zerfetzter
  Umhang („Obdachlose"), Stirnstreifen, Strich hinter dem Auge.
- Fellfarbe: nur noch **Rote Tigerkatze** (Stefan wählte sie aus vier
  Varianten; `MIMI_FELLE` bleibt als Palette, weitere ließen sich ergänzen –
  die Auswahl im ⚙-Menü ist wieder raus). Körper danach „ein weeenig runder"
  (Taille weniger hochgezogen). Musterseite `_lab_mimi.html` zeigt den Stand.
- **2D statt Hüpfen in die Tiefe** (Stefan): Mimi lebt auf einer Bodenlinie
  (`BODEN()` = unten), läuft mit Laufbewegung (`laufen`), bleibt immer gleich
  groß (Sprung-Animation ohne Strecken/Stauchen). Nach oben nur, um mit einem
  Menüpunkt/einer Karte zu spielen – `fertig()` springt danach zurück auf den
  Boden. Wollknäuel rollt auf der Bodenlinie ins Bild, Mimi rennt hinterher.
  „Miau" etwas öfter.
- **Versorgen**: Antippen öffnet ein Menü 🍖 Futter · 💧 Trinken · 🧶 Spielen
  · ✋ Streicheln (schließt nach 6 s oder bei Klick daneben). Wünsche zeigt sie
  nur leise („miau?"), im Menü leuchtet der Wunsch. Versorgt ist sie eine
  Weile zufrieden (`ruhigBis`: 1–3 min) – dann keine Streiche.
- **Schabernack, der kurz etwas verstellt** (nur Optik, dreht sich selbst
  zurück, nichts wird geklickt/gespeichert/gesendet): Knopf „drücken",
  Design kurz umschalten (zurück auf `localStorage.skin`), Licht aus mit
  leuchtenden Augen, zwei Zeilen vertauschen, Pfotenspur; dazu Wollknäuel.
  Dosierung nach Stefans Rückmeldung: Pausen 6–13 s, verstellende Streiche
  mit 36 % Chance und mindestens 50 s Abstand, nie bei Eingaben/Dialogen/
  eigenem Zug (`beschaeftigt()`); am Handy ohne Umfärben/Bildschirm-Dreher
  („Licht aus" ist am Handy okay).
  Beim Ausschalten wird alles Verstellte sofort zurückgesetzt (`spaeterZurueck`).
- Läuft auch am Handy (⚙ → 🐈, pro Gerät).
- `window.mimiStreich(name)` löst Streiche/Versorgen gezielt aus (Ausprobieren).
- Behoben am Rand: `/api/info` und `/qr.png` nehmen den Port der Anfrage
  (`_port_von`) – ein direkt mit uvicorn gestarteter Server (Testserver 8765)
  zeigte sonst :8000 im QR-Code. Mit `server.run` war es schon richtig.

## 1.5.1 (30.09.2026): Ladebalken beim Aktualisieren

- `Aktualisieren.exe` zeigt beim Download einen Balken, der sich in derselben
  Zeile füllt (`fortschritt_balken`, `
`, höchstens ~12×/s neu gezeichnet):
  `[██████████░░░░░░░░░░]  52 %   13,4 / 25,9 MB` – statt zehn Zeilen „… 10 %".
  Ohne echtes Konsolenfenster (umgeleitet/Tests) nur jede 10 % eine Zeile mit
  `#`/`-` (cp1252 kennt █/░ nicht); `stdout` zusätzlich mit `errors="replace"`.
- Der neue Updater kommt beim nächsten Update als `*.neu` und wird beim
  nächsten App-Start eingesetzt – den Balken sieht man also ab dem Update
  NACH 1.5.1.

## 1.5 (30.09.2026): Kämpfe vorbereiten

- Bibliothek-Reiter „Begegnungen" heißt jetzt **„Kämpfe"** (Schlüssel bleibt
  `encounters`). „➕ Kampf vorbereiten" öffnet einen Baukasten im Reiter –
  der laufende Kampf bleibt unberührt (`App.kampfEntwurf`, übersteht
  Neuzeichnen; `.kampf-bau` im Tipp-Schutz):
  - **Charaktere** aus der Charakterliste mit Häkchen + **Startzone** (neu
    angelegt: alle dabei – wer fehlt, wird im Spiel per Rechtsklick entfernt).
  - **Gegner/Verbündete** aus den Bibliotheken: Anzahl −/+, Zone, „verdeckt".
    Gleiche Figuren werden zu „Skree ×4" zusammengefasst (`vorlage`).
  - **Notiz (nur SL)** – erscheint beim Starten als Einblendung.
- Liste: ▶ Starten · + dazu (Verstärkung ohne Austeilen) · ✎ · ⎘ Kopie · ✕.
  „💾 Laufenden Kampf merken" speichert jetzt auch die Charaktere mit Zone.
- **Schnellstart**: Ist kein Gegner im Kampf (Sitzungsbeginn, nach „Kampf
  abräumen"), steht über dem Austeilen-Knopf „Vorbereitet: [Kampf ▾] ▶".
- Server: `encounter_upsert` (bereinigt alles vom Browser, verwirft unbekannte
  Charaktere, Verbündete nie verdeckt), `encounter_copy`; `add_encounter` /
  `start_encounter` setzen Charaktere an ihre Startzone – anwesende rücken
  dorthin, fehlende kommen aus der Liste (ohne Spieler); tritt der Spieler
  später bei, übernimmt er die Figur. Test:
  `test_kampf_vorbereiten_mit_charakteren_und_starten`.

## 1.4.8 (30.09.2026): Eigene Illustration als Standard-Rückseite

- Neue Standard-Rückseite `web/static/rueckseite.svg`: eigene, prozedural
  gezeichnete Illustration (gespaltene Tempelinsel im Gegenlicht, Lichtkranz,
  Trümmer, Tafelberge mit Spiegelung) – kein fremdes Bild, darf also ins
  öffentliche Repo. Erzeugt von `werkzeuge/rueckseite_zeichnen.py` (fester
  Zufallssamen, Kanten fraktal); zum Nachbessern dort ändern und neu erzeugen.
  Darstellung wie Variante „B" (Bronzerahmen, unten Kompass).
- ⚙ beim SL: „🖼 Bild wählen / Standard / Grün". `rueckseiteBild`: None =
  Standard-Illustration, "gruen" = schlichte grüne Rückseite, sonst ein
  hochgeladenes Bild (bleibt nur lokal in data/uploads).
- Stefans Vorlagenbild (fremde Kunst) ist bewusst NICHT im Repo; wer es
  nutzen will, lädt es über „Bild wählen" lokal hoch.

## 1.4.7 (30.09.2026): TV passt immer auf einen Bildschirm

- Stefan: Am TV/Beamer wird NIE gescrollt – alles muss auf eine Bildschirmseite,
  je nach Auflösung und Größe anders.
- `tv.html` hat `body.tv-modus` (100vh, overflow hidden). Aufbau quer: oben
  Runde/Timer, links „Am Zug" (große Karte) + Reihenfolge, rechts das
  Zonen-Board als eigene Spalte über die ganze Höhe (in einer flachen Reihe
  wurde es bei vielen Figuren briefmarkenklein). Hochkant: untereinander.
- `einpassen()` in tv.js (nach jedem render und bei resize): misst das
  Seitenverhältnis einer Kachel, wählt die Bühnenhöhe so groß wie möglich,
  solange die Kacheln lesbar bleiben (≥ min(150 px, Breite/9)), und die
  Spaltenzahl mit den größten Kacheln (`--kachel-b`, `--spalten`); skaliert
  das Zonen-Board (transform) in seine Spalte (höchstens ~34 % der Breite).
- Nachgemessen mit 25 Figuren: 1024×768, 1280×720, 1920×1080, 3840×2160 und
  hochkant 1080×1920 – nichts ragt heraus, nichts scrollt.
- Gegnernamen auf den Kacheln in `--foe-name` (vorher festes Hellrosa, auf
  Pergament kaum lesbar).

## 1.4.6 (30.09.2026): Eigenes Bild als Kartenrückseite

- ⚙-Menü beim SL (nur Laptop, `.nur-sl`): „Kartenrückseite (für alle) – 🖼 Bild
  wählen / Standard". Das Bild wird hochgeladen und liegt nur in
  `data/uploads` (Einstellung `rueckseiteBild` in settings.json) – kommt also
  nie ins öffentliche Repo oder Paket. Stefans Vorlage ist fremde Kunst mit
  ungeklärten Rechten, darum so statt fest eingebaut.
- Gestaltung „B" (Stefans Wahl aus `_lab_rueckseite.html`, nur lokal):
  `rueckseiteMitBild` in cards.js – Bild farbig im Bronzerahmen, unten
  abgedunkelt mit kleinem Kompass. Gilt für alle Karten ohne Charakterbild
  (Karten mit Charakterbild behalten ihr Porträt), Handys und TV gleich.
- Das Bild zählt beim „Alte Bilder aufräumen" als benutzt. Test in test_game.py.
- Offen: Vorlage hat nur 236×363 px (auf Handy/TV unscharf); besser ein
  größeres, eigenes Bild (Prompt-Vorschlag im Verlauf 30.09.).

## 1.4.5 (30.09.2026): Eigene Rückfragen statt Browser-Dialoge

- Anlass: Beim Entfernen bot der Browser „Weitere Dialoge von localhost:8000
  verbieten" an. Wer das anklickt, bekommt auf jedes `confirm()` sofort still
  „Abbrechen" – Entfernen, Abräumen, Zurücksetzen, Löschen taten nichts mehr.
- Alle `confirm()`/`alert()`/`prompt()` in `app.js` ersetzt durch eigene
  Dialoge (`dialog`, `frage`, `hinweis`, `eingabe`; hängen an `<body>`, nicht
  an `#app`). Enter = Standardknopf, Esc / Klick daneben = Abbrechen; solange
  einer offen ist, bekommt die SL-Tastatur nichts (Leertaste gab sonst frei).
  Löschen/Entfernen mit rotem Knopf. „Begegnung starten" hat jetzt drei klare
  Knöpfe (Abbrechen / Dazustellen / Alte entfernen & frisch starten) statt
  „OK = … / Abbrechen = dazustellen".
- Regel ab jetzt: im Frontend kein `confirm`/`alert`/`prompt` mehr.

## 1.4.4 (30.09.2026): Offene Tabs laden sich nach einem Update selbst neu

- Anlass: Nach dem Update auf 1.4.3 kam „Probe Schnell" trotzdem wieder – ein
  seit Stunden offener Browser-Tab auf dem Laptop lief noch mit dem Seiten-Code
  von 1.4.2 und verband sich mit alter Logik neu.
- Der Server schickt im `hello` seine Version; weicht sie vom geladenen Code ab,
  lädt sich die Seite einmal neu (`veraltetNeuLaden`, Beamer in `tv.js`
  genauso). Schutz gegen Endlosschleife: `sessionStorage.neuGeladenFuer` –
  hängt der Cache trotzdem, bleibt der bekannte „Alte Seite im Cache"-Hinweis.
- Greift erst für Tabs, die schon 1.4.4-Code haben: Tabs von vor 1.4.4 einmal
  von Hand schließen/neu laden.
- **Behoben: „☰ Mehr" war unsichtbar.** Die Kopfleiste verlängerte ihren
  Hintergrund per `box-shadow` + `clip-path` bis an den Fensterrand – der
  `clip-path` schnitt aber auch das aufgeklappte Menü unter der Leiste ab. Jetzt
  per `.sl-kopf::before` (seit 1.0 so, fiel erst jetzt auf).

## 1.4.3 (30.09.2026): Kein stilles Wiederbeitreten fremder Geräte

- Anlass: Im frisch entpackten 1.4.2 (leerer `data`) stand beim ersten Start
  „Probe Schnell" als Gast im Kampf – ein Browser auf dem Laptop hatte ID und
  Namen aus einem alten Test gemerkt und meldete sich beim Verbinden still an.
- Das automatische Wiederbeitreten schickt jetzt `auto: true`; der Server nimmt
  es nur von Geräten an, die er kennt (laufende Sitzung oder gespeicherte, die
  auf „Fortsetzen" wartet – `Game.spieler_bekannt`). Sonst `joinError` mit
  `grund: "unbekannt"`: das Handy vergisst die alte ID und zeigt die normale
  Beitrittsseite. Von Hand beitreten geht wie immer. Test in `test_ws.py`.
- Das Paket selbst war sauber (kein `data`, keine Charaktere) – geprüft.

## 1.4.2 (30.09.2026): Aktualisieren als .exe

- **`Aktualisieren.exe`** statt `.bat` (Stefan: einfacher für Anwender). Quelle
  `aktualisieren.py` (nur Standardbibliothek), gebaut mit `Aktualisieren.spec`
  als Ordnerversion mit eigenem Unterordner `_aktualisieren` (Einzeldatei-.exe
  würde aus %TEMP% starten → auf Firmen-Laptops blockiert).
- Sich selbst kann der laufende Updater nicht überschreiben: neue
  Updater-Dateien kommen als `*.neu` daneben, die App setzt sie beim nächsten
  Start ein (`updater_nachziehen` in `server/run.py`) und räumt die alte
  `Aktualisieren.bat`/`.ps1` weg.
- Erkennt die laufende App an der gesperrten `_internal\python3*.dll` und
  beendet sie auf Nachfrage (`taskkill`). Tests: `tests/test_aktualisieren.py`.

## 1.4.1 (30.09.2026): Repo öffentlich, Aktualisieren.bat, Fanprojekt-Hinweise

- **Repo ist öffentlich** (Stefan, 30.09.). `main` geschützt: kein Force-Push,
  kein Löschen; andere nur per Fork + Pull Request mit Freigabe durch Stefan
  (Admins dürfen weiter direkt pushen). Commit-Mail bleibt sichtbar (bewusst).
- **`Aktualisieren.bat` + `Aktualisieren.ps1`** im Paket: holt das neueste
  Release, vergleicht mit der Versionszeile in `START-HIER.txt`, beendet auf
  Nachfrage die laufende App, tauscht alles außer `data`. Man bleibt für immer
  im selben Ordner. Braucht das öffentliche Repo (keine Anmeldung).
- **Fanprojekt-Hinweise**: README (mit Satz aus der Savage-Worlds-Fan-License),
  START-HIER.txt, in der App unter der Versionszeile und auf der Beitrittsseite.
- Versionen dürfen jetzt dreistellig sein (1.4.1); `[version]` im Updater
  vergleicht das richtig.

## 1.4 (30.09.2026): TV deckt nicht mehr vor, Stufen-Schild auf Listen-Minis

- **TV-Ansicht deckt nicht mehr vor:** Spielerkarten liegen dort verdeckt, bis
  der Spieler am Handy aufdeckt (Gegner wie gehabt sofort offen); Karten-Spur
  und ★ JOKER erst dann. Der Joker-Moment am TV feuert beim AUFDECKEN eines
  Jokers, nicht mehr beim Austeilen (`tv.js`: `offen(c)`, `TV.jokerGesehen`).
  Vorher verriet der TV die Karte vor dem eigenen Aufdeck-Moment und hebelte
  die Reihenfolge-Sperre der Handys aus.
- **Stufen-Schild** (GLUT/ASCHE/…) auf den Mini-Karten der Liste ausgeblendet
  (`.combatant .mini .stufen-schild`) – dort war es ~1,7 px hoch. Große Karten
  und TV unverändert.
- Joker im Handy-Format (375 px) nachgemessen: kein Stil macht die Seite
  breiter; Riss ragt am weitesten (±45 px), wird am Rand sauber abgeschnitten.

## 1.3 (28.09.2026): Zielwahl nach Standort, Fernkampf-Regel, Fehler aus dem Großtest

- **Zielwahl am Handy** (`angriffWahlHtml`): eigenes Vollbild-Blatt
  (`.angriff-blatt`) statt Liste über den Zonen – vorher hakte das Scrollen bei
  vielen Gegnern und überlagerte die Zonen. Gegner gruppiert danach, wo sie
  STEHEN (nah → fern), eigene Seite abgetrennt und zugeklappt. Scroll-Stand
  übersteht Server-Updates (`data-scroll-merk`, `blattScrollt`).
- **Stefans Fernkampf-Regel** (`fernkampfAbzug`, `angriffsArt`): Nahkampf nur,
  wenn beide in der Mitte. Fernkampf: stehen beide höchstens im Fernbereich
  (egal welche Seite) ±0 – der Fernbereich ist der Platz der Fernkämpfer; einer
  im Weitbereich −2, beide −4, außer Reichweite ✗. Schuss ins Getümmel: ⚠.
- **Großtest** (Zufalls-Stresstest + Szenarien im Browser) – behoben:
  - Gruppenkarte: Entfernen einer Kopie legte die Karte doppelt ab (55 Karten).
  - Stapel blieb nach der „zweites Deck"-Notlösung doppelt → `_deal` heilt ihn.
  - Handys bekamen Begegnungen und Verbündeten-Bibliothek mit (Leck).
  - Begegnung „ersetzen" ließ Gruppen-Zuordnungen hängen; gespeicherte
    Begegnungen vergaßen „verdeckt".
  - Rechtsklick auf Gruppenzeile traf nur die erste Figur (klappt jetzt auf);
    Rechtsklick auf Board-Token öffnete zusätzlich das Info-Fenster; „Treffer" →
    Ziel auf dem Board anklicken ging mit echter Maus nie.
  - Undo über einen Wiederbeitritt holte den alten Verbindungsstatus zurück →
    Spieler sah den eigenen Charakter als „wird gespielt". `_restore` behält
    jetzt, wer gerade verbunden ist; ebenso `resume_session` („Fortsetzen").

## 1.2 (28.09.2026): Handy-Daumen-Knopf, Beitritt in einem Tippen, SL-Rechtsklick

- **Beitritt in einem Tippen** (`renderJoin`, `doJoin(characterId, neu)`):
  „Weiter als Tessa" groß (gemerkt in `localStorage.letzterCharakter`, übersteht
  „Verlassen"), sonst Kacheln je Charakter (antippen = drin), „➕ Neuer
  Charakter", „👁 Nur zuschauen". Spielername optional (`spielerName`).
  Anlass: Neuer Charakter ging „manchmal" nicht – Server-Update während des
  Tippens baute die Seite neu, Auswahl und Name waren weg; bzw. Name im falschen
  der zwei Felder → alert, nichts gesendet. Jetzt `App.joinEntwurf` +
  `.join-form` in `tipptImBogen`.
- **Daumen-Knopf** am Handy (`daumenKnopf`): EIN großer Knopf unten, je nach
  Lage Eingreifen → Erholen → Angreifen/Zug bestätigen → Karte aufdecken; Zug
  beenden/Abwarten/Benny klein daneben. Während ein Angriff beim SL liegt, kein
  „Zug beenden".
- **SL: Rechtsklick auf Figur** (Zeile oder Token): Menü mit Treffer
  Erfolg/+1/+2/+3, Heilen, Angeschlagen, K.O., Zustände, Bennies, Aktiv setzen,
  Abwarten, Neu ziehen, Bearbeiten, Verdecken, Pausieren, Entfernen
  (`kontextMenueHtml`). Shift+Rechtsklick = Browser-Menü. Esc/Scrollen schließt.
- **iPhone:** Ton wird bei jeder Berührung freigeschaltet (`tonWecken`) – vorher
  entstand der AudioContext ohne Geste und blieb stumm. Vibration kann iOS im
  Browser nicht → stattdessen blitzt der Bildschirmrand golden (`dranBlitz`,
  für alle). „▶ Test"-Knopf neben dem Glocken-Häkchen. Lautlos-Schalter am
  iPhone schaltet Web-Töne weiterhin stumm.
- **Ausgeschaltete Gegner** bekommen beim Austeilen keine Karte mehr, sondern
  verschwinden aus dem Kampf (`_deal` ruft `_do_clear_defeated`). Bis dahin
  bleiben sie sichtbar (Fehlklick heilen / ↶). Verbündete und Spieler bleiben.
  Der Knopf „🧹 … entfernen" räumt weiterhin sofort ab.
- **Angriffs-Fenster (SL):** Parade und Robustheit des Ziels groß als zwei
  Kästen (Robustheit mit „davon X Panzer"), nur wenn eingetragen – vorher nur
  ein kleines „P 6 · R 8(2)".
- **Erholen gilt sofort** (Probe geschafft oder Benny, `_do_request`): keine
  Anfrage mehr, der SL bekommt nur eine Einblendung (`effekt_meldungen` mit
  `icon`). Andere Anfragen laufen weiter über den SL.
- **Daumen-Knopf gegen Doppeltipp:** nach „Erholt" sofort „✓ Erholung gemeldet
  ⏳" (`App.erholGetippt`); wechselt der Knopf, zählt ein Tipp in den ersten
  0,7 s nicht (`App._daumenSeit`). Anlass: Knopf blieb kurz gleich, dann stand
  an derselben Stelle „Angreifen" – zweiter Tipp griff ungewollt an.
- **Zielwahl als Blatt über dem Daumen-Knopf** (`.dl-blatt`) statt oben in der
  Karte – das Hinscrollen klappte am Handy nicht.
- **Beitritt:** Charaktere, die gerade ein anderes verbundenes Gerät spielt,
  sind ausgegraut „wird gespielt" (`charakterBelegt`); „Weiter als …" nur, wenn
  frei. „➕ Neuer Charakter" auch direkt unter „Weiter als …". Nach Ablehnung
  durch den Server zeigt die Seite die Liste.
- **SL-Zeile:** Wird es eng, kürzen sich Zone und „↓ danach" – WC, Talente und
  Bennies wurden vorher hinten abgeschnitten. Zeilenhöhe unverändert.
- **Charakter erstellen gut sichtbar:** eigener großer grüner Knopf „＋ Neuen
  Charakter erstellen" unter einer „oder"-Linie (in „Weiter als …" und in der
  Liste); die Erstell-Seite heißt „➕ Neuen Charakter erstellen", Knopf
  „Charakter erstellen & beitreten" (vorher nur „Beitreten" – las sich beim
  ersten Start, als fehle etwas).
- **Zug-Uhr hält an**, sobald der Spieler „⚔ Angreifen" tippt (Aktion
  `timer_halt`, kein Undo-Schritt), einen Angriff meldet oder sich erholt
  (`_timer_anhalten`) – er muss ja würfeln. Handy zeigt „⏸ Uhr angehalten",
  SL-Leiste „⏸". Der Zug endet mit „Zug beenden", über den SL oder nach dem
  Angriff. 6 s bleiben Standard (Stefan).
- **Eigener Haken „⚔ Spieler greifen am Handy selbst an"** unter Optionale
  Kampfhilfen (`spielerAngriff`, Standard an) – unabhängig von „Spieler dürfen
  anfragen". Stefan probiert aus, ob er es behält. Erholen ist keine Anfrage
  mehr und geht immer.
- Noch auf echtem iPhone prüfen: Ton nach Sperrbildschirm, Blitz, Daumen-Leiste
  über der Safari-Leiste.

- **Korrektur (Durchsicht 28.09.): Gruppenkarte doppelt im Deck.** Mitglieder
  einer Gruppenkarte tragen nur eine Kopie – Entfernen, Pausieren, „Ausgeschaltete
  entfernen" (jetzt auch automatisch beim Austeilen) und Begegnung ersetzen legten
  auch die Kopie ab, dann lag die Karte zweimal im Deck (55 Karten). Jetzt alles
  über `_karte_ablegen`. Test: `test_gruppenkarte_kopie_entfernen_verdoppelt_keine_karte`.
- **Korrektur: Rechtsklick auf „Ork ×10"** (Gruppenkarten-Zeile) öffnete das Menü
  nur für den ersten Ork – ein „+1"/„Entfernen" traf still nur ihn. Jetzt klappt
  der Rechtsklick die Gruppe auf („Rechtsklick auf den gewünschten Ork").

## 1.1 (25.09.2026): Spieler greifen selbst an

- **Handy „⚔ Angreifen"** statt „Zug bestätigen" (der bleibt klein als
  „Zug beenden"): Spieler wählt nur das ZIEL – Würfe/Schaden sagt er am Tisch an
  (Stefan). Zielwahl nach **Reichweite** von nah nach fern (`reichweite()` = die
  WEITERE der beiden Zonen, Stefans Logik), mit 😵/Wunden und Standort, verdeckte
  Gegner mit Tarnnamen. Ohne Anfragen-System (abgeschaltet) wie früher.
- **SL-Popup** (`angriffPopupHtml`): Daneben · Kein Schaden · Erfolg · +1/+2/+3,
  Häkchen „Zug danach beenden", „Später" (bleibt unter Anfragen, „⚔ Entscheiden").
  Mit Kampfhilfe „Schaden eintippen" ein Feld „Angesagter Schaden" + Vorschlag.
- Server `resolve_attack`: trägt ein, schickt dem Angreifer NUR das Ergebnis als
  Nachricht `sender: "kampf"` (Tarnname bei verdeckten Gegnern), beendet auf Wunsch
  den Zug. Handy zeigt das als großen Toast (`showKampfToast`), nicht blockierend;
  im SL-Verlauf ausgeblendet.
- Kampfhilfe „Spieler geben Schaden an" wieder entfernt (Stefan: nur Ziel melden).
- Versionen: nach 1.9 kommt 1.10, 1.11 … (kein Sprung auf 2.0).
- Gemerkt, nicht gebaut: **Arena** (Zonen als Ringe) – Vorschau `_lab_ideen.html`.

## 1.0 (25.09.2026): erstes „richtiges" Release – SL-Pult

Ab hier Versionsnummern 1.0, 1.1, … (bis v101 fortlaufend gezählt; Tags `v1.0` usw.).

**SL-Optik „Pult"** (nur Laptop, `body.sl-ansicht`; Handys unverändert)
- Feste Kopfleiste (sticky, über die volle Breite, `.sl-kopf`) statt großer
  Titelzeile; darin „Verbunden", ⚙ und das Menü **☰ Mehr** (TV-Modus, Sicherung
  exportieren/importieren, Bilder aufräumen, Version, ⌨ Tastenkürzel).
- Flache Panels mit farbigen Kapitälchen-Köpfen, Reihenfolge als durchgehende
  Liste, Zonen nach Seite getönt, leere Zonen nur ein Strich.
- Erklärtexte (Klasse `hilfe`) hinter einem **ⓘ** im Panel-Kopf (`App.hilfeOffen`).
- Kampf-Knöpfe in EINER Zeile (↶ ⟲ 🧹 als Symbole).
- **Ruhig beim Durchklicken:** alle Zeilen gleich hoch (nichts bricht um,
  Abzeichen werden abgeschnitten, Zustände nie), aktive Zeile nur Farbe – keine
  andere Größe; zweispaltig **spaltenweise** (`.order-raster`, `--zeilen`), damit
  beim Ausblenden Erledigter nicht jede Figur die Spalte wechselt; Auto-Scroll zur
  aktiven Zeile nur, wenn sie nicht sichtbar ist. Untere Leiste immer einzeilig
  (71 px), fester Platz für 😵/Wunden, „(NSC)" raus (Gegnername rot).
- **Zustands-Spalte** je Zeile: 😵, Wunden als Punkte ●○ (Grenze wie `max_wounds`),
  ☠ raus. 💥/🩹 nicht mehr in jeder Zeile (im ⋯-Feld und in der Leiste).
- Talente in der SL-Zeile nur als „✦ 3" (Tooltip), Spielername hinter dem Namen.

**Verschlankt, ohne Funktion zu verlieren**
- Charakterliste, Gegner, Verbündete, Begegnungen → EIN Panel „Bibliothek" mit
  Reitern (`BIB_REITER`, gemerkt in `localStorage.bibReiter`).
- Gruppen-Panel weg: Gruppenfelder direkt unter dem Zonen-Board (Drag&Drop,
  „+ Neue Gruppe" als Ablage), Klick öffnet Umbenennen/Bewegen/Auflösen
  (`gruppenMenueHtml`). Pausierte Figuren lassen sich dort nicht mehr gruppieren.
- „Damit die Verbindung hält" als zugeklappte Checkliste im Beitritts-Panel
  (`details[data-merk]`, offen/zu in `App.offeneUnter`).
- Nachricht/Bild/Bennies in drei flachen Zeilen, Verlauf zugeklappt.

**Panels verschieben:** beim Ziehen klappen alle auf ihre Überschrift zusammen
(`panel-kompakt`), Rand-Scrollen beim Ziehen (auch Figuren) – Touchpad kann beim
Halten nicht scrollen.

**Treffer**
- **🎯 Treffer** in der Leiste (Taste Z): Ziel antippen – in der Auswahl oder
  direkt im Board (`body.ziel-modus`). Stärke Erfolg / +1…+3 Steigerungen (Tasten
  0–3); Server `apply_hit` mit `steigerungen` (angeschlagen + je eine Wunde).
- Angriffs-Meldung der Spieler: „💥 Treffer…" öffnet die Auswahl, Ziel golden.
- **Kampfwerte** Parade/Robustheit/Panzer in Gegner-/Verbündeten-Vorlagen,
  Begegnungen und pro Figur (`_kampfwerte`); Spieler aus dem Charakterbogen.
- **Erholen** in der Leiste (✓ erholt / 🪙). Bennies nur für Wild Cards;
  **Gegner-Wild-Cards zahlen aus dem SL-Pool** (`_do_recover`). Probe am Tisch:
  Willenskraft oder Konstitution (Stefan).
- Handy: angeschlagen und dran → deutlicher Hinweis mit Knöpfen (schon vor der
  Freigabe).

**Optionale Kampfhilfen** (⚙ Kampf-Einstellungen, Standard aus, `set_kampfhilfe`)
- `schadenRechnen`: Schadensfeld in der Treffer-Auswahl, Steigerungen aus der
  Robustheit (darunter kein Schaden, je volle 4 darüber eine Steigerung).
- `spielerSchaden`: Spieler geben beim Angriff den Schadenswurf an (Prompt).
- `gruppenKarte`: gleiche Statisten (Seite + `_grundname`) teilen EINE Karte
  (`karteGeteilt` = Kopie, kommt nicht auf den Ablagestapel); gemeinsamer Zug
  (`_zug_fertig`), in der SL-Liste eine aufklappbare Zeile „Ork ×11"
  (`gruppenZeile`). Neu ziehen löst eine Figur aus der Gruppe.

**Sonst**
- Taste **?**: Übersicht aller Tastenkürzel.
- Formulare: „Wild Card"-Häkchen wieder neben dem Text (`label.field.row`).
- Tests: `ENCOUNTERS_FILE` wird im Test-Fixture jetzt auch umgeleitet (gespeicherte
  Begegnungen leckten in den nächsten Test).

## v101 (25.09.2026): WLAN des Laptops sichtbar

- Anlass: Bei einem Gastgeber kamen iPhones „manchmal" nicht rein (Seite lud gar
  nicht, nichts im Log), zu Hause nie. Befund vor Ort: zwei WLANs aus demselben
  Zugangspunkt – der Laptop hing in „Bengals!" (nur 2,4 GHz, Kanal 5, Wi-Fi 4,
  72 MBit/s), die Handys je nach Empfang im Hauptnetz „Regelanto!" (5 GHz). Nach
  dem Wechsel des Laptops ins Hauptnetz: Wi-Fi 5, ~390 MBit/s, Router-Ping 3 statt
  12 ms. Lösung am Tisch: alle ins selbe (5-GHz-)Netz; ob es das war, zeigt der
  nächste Abend dort.
- `winnet.wlan_info()` liest `netsh wlan show interfaces` (15 s gepuffert):
  Netz, Band, Kanal, Wi-Fi-Standard (4/5/6/6E/7), Raten, Signal. Die Ausgabe ist
  übersetzt („Bereich"/„Band", „Kanal"/„Channel" …) und kommt in der ANSI-
  Codepage (`mbcs`), nicht in der OEM-Konsolen-Codepage. Reiner Parser
  `wlan_aus_netsh()`, Tests in `tests/test_wlan.py` (echte deutsche Ausgabe).
- `/api/info` liefert `wlan`; die SL-Ansicht zeigt es unter der Adresse
  (`wlanHtml`), 2,4 GHz gelb mit Tipp. Beitrittsseite/QR bewusst unverändert.
- Netz-Wächter (`run.py`) schreibt „WLAN: …" beim Start und bei jedem Wechsel von
  Netz/Band/Standard ins Log (Rate und Signal allein zählen nicht).

## v100 (24.09.2026): Strg-Auswahl, Einstellungen bleiben, QR-Einladung

- **Strg-Auswahl sichtbar**: Strg-Klick markiert Gegner blau (eigene Farbe
  `--auswahl`, im Pergament-Schema war die Akzentfarbe zu schwach) – auch in
  der Reihenfolge. Zieht man eine markierte Figur, wandern alle markierten in
  die Gruppe (`group_assign_many`).
- **Ton + SL-Ansicht bleiben**: `soundEnabled` und `slAnsicht` (Schema,
  Panel-Anordnung, Eingeklapptes, Joker-Stile, Aufdecken) stehen in
  settings.json. localStorage hängt am Port – nach Portwechsel war sonst alles
  weg. `set_sl_ansicht` läuft ohne Undo und ohne das Fortsetzen zu verwerfen.
- **Einladung als QR-Bild**: WhatsApp macht Zahlen-Adressen nicht antippbar
  (und zeigte Emojis als „�"). Darum „🖼 QR-Bild kopieren" (Canvas 640×900 mit
  QR, Adresse, Hinweisen) bzw. „📤 Teilen…" mit Bild. Text ohne Emojis bleibt
  als Plan B. Bewusst kein Umweg über Internet-Dienste – bleibt lokal.
- **QR im ⚙-Menü jedes Handys**: Spieler zeigen den Code selbst weiter, statt
  dass alle den Laptop abfilmen.

## v99 (23.09.2026): Charakterbogen rechnet mit

- **Würfelwerte frei**: Attribute/Fertigkeiten als Eingabefeld statt Auswahl –
  „W6+2", „W8-1", beim Schaden auch „2W6+1". `wuerfel_wert()` in game.py und
  `wuerfelNorm()` in app.js normalisieren gleich; Unsinn wird rot markiert.
- **Ohne „W" tippen**: „6" wird beim Verlassen des Felds zu „W6", „6+2" zu „W6+2".
- **Attribute ausgeschrieben** (Geschicklichkeit (GE) …) als Liste statt fünf
  Kürzel-Kästchen – die Abkürzungen waren nicht eindeutig.
- **Waffen mit Art**: ⚔ Nahkampf / 🏹 Fernkampf, eigene Fertigkeit je Waffe,
  passende Platzhalter (St+W6 bzw. 2W6, Reichweite).
- **Würfel-Tipp je Waffe** (`wuerfelTipp`): „Kämpfen W8+1 + Wild-Würfel W6 gegen
  die Parade · Schaden W6+2+W4" – „St" wird durch den Stärke-Würfel ersetzt.
- **Parade und Robustheit automatisch** (`autoParade`, `autoRobustheit`):
  2 + halbes Kämpfen bzw. 2 + halbe Konstitution + Panzer; Plus zählt nur über
  W12. Nur wenn das Feld leer bleibt – eigener Wert gewinnt immer.
  Im Spickzettel dazu der Block „Deine Werte".

## v98 (23.09.2026): Übersicht für SL und Spieler, Beitritt, Archiv

**SL**
- Leertaste teilt am Rundenende (und vor der ersten Runde) die nächste Runde aus.
- „Neue Runde" nur groß, wenn er dran ist; mitten in der Runde klein. Phasen-Pille
  oben entfällt, solange die Leiste unten dasselbe sagt.
- „↓ danach" an der Zeile des nächsten Akteurs, erledigte Zeilen stärker abgeblendet
  (nur Deckkraft – ein Filter würde beim Umsortieren pro Frame neu rastern).
- Filter **„nur Offene"** in der Reihenfolge ab 9 Figuren (`App.nurOffene`).
- Begegnung **„▶ Starten"** (`start_encounter`): optional alte Gegner ersetzen,
  pausierte Spieler zurückholen, austeilen – in einem Schritt.
- Verlauf: **🔁 nochmal senden** und **📺 auf den TV**, dazu ein **Bild-Archiv**
  aller verschickten Bilder; Verlaufsbilder nur noch als Vorschau.
- Panel-Ziehen: leere Spalte war 0 px hoch und damit kein Ziel mehr – beim Ziehen
  bekommen beide Spalten Mindesthöhe und „Hierher ziehen" (`body.panel-zieht`).
- Fix: `benutzte_bilder()` las beim TV-Bild `url` statt `imageUrl`; ein gerade
  gezeigtes Bild galt als verwaist und wurde aufgeräumt.

**Spieler**
- Beitritt: **„➕ Neuen Charakter anlegen"** (`charakter_anlegen`, Namensdublette
  greift auf den vorhandenen Charakter zurück).
- Lange Listen: nur der Ausschnitt um das Geschehen + eigene Figur, Rest hinter
  „▾ Alle N zeigen"; Zonen-Board startet ab 13 Figuren eingeklappt.
  (Testkampf mit 25 Figuren: Seite von 5600 px auf 2550 px.)
- „Du bist 2. von 25 · noch 1 vor dir", eigene Zeile mit „Du"-Abzeichen,
  mitlaufende Leiste oben „… ist dran" (sticky unter der Verbindungs-Pille).

## v97 (19.09.2026): Sicherung mit Bildern, Rundenzähler

- **Sicherung als Zip** (`server/sicherung.py`): `sicherung.json` + `uploads/<bild>`
  für alle Bilder aus Charakteren, Bibliotheken und Begegnungen. Import nimmt Zip
  und alte JSON; nur Dateinamen im Upload-Muster werden entpackt (kein Pfad-Trick),
  Größen gedeckelt. Tests: `tests/test_sicherung.py`.
- **Rundenzähler** „Runde N" beim SL links in der Leiste und beim Spieler oben
  rechts; pulsiert kurz beim Rundenwechsel (`rundenZaehler`).

## v96 (19.09.2026): Talente selbst wählen, Regel-Spickzettel, Statisten-Regel

- Spieler haken ihre **Initiative-Talente** (Schnell, Kühler Kopf …) und **Glück /
  Großes Glück** im Charakterbogen selbst an (`talents_update`, kein Undo-Eintrag,
  am Roster gespeichert). Kühler + Sehr Kühler Kopf -> nur das stärkere.
- **Regel-Spickzettel** „❔ So geht Angriff & Schaden" im Reiter Kampf
  (`regelTipp`): Treffen gegen Parade / 4, Schaden gegen Robustheit, Joker, Wunden …
  setzt eigene Werte aus dem Bogen ein.
- **Statisten raus bei der 1./2./3. Wunde** stellt der SL in ⚙ ein (`statisten_ko`,
  Standard 3, gespeichert + in der Sicherung). Wild Cards immer bei der 4.

## v95 (19.09.2026): Kampf abräumen, Bennies, Effekte, Charakterbogen

- **🧹 Kampf abräumen** (`clear_all`): Gegner/Verbündete weg, Spieler nur pausiert
  (bleiben verbunden), Gruppen weg, danach wie „Zurücksetzen". Dazu
  **▶️ Alle wieder rein** (`unbench_all`) an „Nicht im Kampf".
- **Bennies** am Roster-Charakter gemerkt (`_bennies_merken` nach jeder Aktion).
  Verteilen: „🪙 +1 Benny" im Panel „Nachricht / Bild / Bennies" (Nachricht mit
  `bennies: 1`). Benny-Panel entfernt; SL-Pool + Auffrischen im Nachrichten-Panel,
  Startwert in ⚙ Kampf-Einstellungen. Bewusst schlank halten (Stefan).
- **Panels selbst anordnen** (nur SL): Überschrift ziehen, auch zwischen den
  Spalten; `PANEL_BAU`/`STANDARD_ANORDNUNG`, localStorage `panelAnordnung`.
  Neue Panels dort eintragen, sonst erscheinen sie nicht.
- **Dauer-Effekte** (`effect_add/remove/adjust`): zählen bei jeder NEUEN Runde
  runter, SL bekommt beim Ablauf einen Hinweis.
- Spieler: **Sekunden-Ring nur bei dem, der dran ist**; Vorwarnung **„Gleich bist du
  dran"** (+ kurze Vibration).
- **Charakterbogen** (Spickzettel, Reiter Kampf/Werte/Talente/Ausrüstung) auf dem
  Handy – nur die Spieler tragen ein (`sheet_update`, kein Undo-Eintrag, gespeichert
  am Charakter). Während des Tippens wird nicht neu aufgebaut. Entwurf:
  `_lab-spickzettel.html`. Offen: SL sieht die Bögen noch nicht.
- **Fix Neustart:** Handys meldeten sich nach einem Server-Neustart sofort wieder
  an und überschrieben dabei die gespeicherte Sitzung; „Fortsetzen?" verschwand.
  Jetzt: `save_session` schweigt solange `resume_available`, Spieler-Aktionen
  zählen bis dahin nicht, Handy behält seine Spieler-ID, Hinweis bleibt sichtbar.
- Paket: nur noch **eine** Datei (Ordnerversion als `SunderedSkies-App.zip`).

## v94 (18.09.2026): Aufdecken ohne Ruckeln, Joker bleibt geheim

- Kein `transition: filter` mehr auf `.card-svg` (war ein animierter Filter bei
  jedem Aufdecken). Aufdeck-Leuchten als feste Ebene `.flip-inner::before`,
  animiert wird nur `opacity`.
- Aufdeck-Sperre reicht bis zum Ende der langsamsten Animation (`revealDauer`).
- `render()` baut nicht neu, wenn das HTML gleich ist; SVG-IDs dafür pro Aufbau
  ab 1 (`Cards.renderStart/renderEnde`), außerhalb ab einer Million.
- Joker verrät sich beim Spieler nicht mehr vor dem Aufdecken: kein „JOKER!"
  beim Austeilen, kein Goldpulsieren/Ausbruch der verdeckten Karte, keine
  Karten-Hinweise darunter. SL und TV bleiben bewusst wie sie sind.

## Änderungen vom 16.09.2026 (Version weiterhin 91)

### Karten-Optik
- Wertigkeits-Stufen nach dem Setting statt nach Metall: **GLUT** (2–5),
  **ASCHE** (6–9), **GLANZ** (10/B/D/K), **LEERE** (A). Schlüssel intern weiter
  `bronze/silver/gold/platin`, damit CSS und App unverändert greifen.
- Haarrisse in den Kartenecken statt Zierblättern, Splitter statt Edelsteine,
  Tinte etwas kühler.

### Talente sichtbar machen
- **Talent-Spur** in der Initiative-Liste und auf dem TV: verworfene Karten
  durchgestrichen, behaltene hervorgehoben (z. B. ~~K♠~~ → **8♥** bei Zögerlich).
  `Cards.trail()` in `cards.js`, genutzt von `app.js` und `tv.js`.
- **Verwerfen-Animation** auf der Spieler-Großkarte in drei Takten: markieren
  (Puls + Schild mit Begründung) → verglühen → neue Karte steigt auf.
  „Schnell" pulsiert kürzer (mehrere Nieten hintereinander). Beim SL gibt es
  die Animation bewusst nicht.

### Initiative-Reihenfolge
- Spieler sehen die Reihenfolge erst, wenn **ihre eigene Karte aufgedeckt** ist
  (vorher Hinweis). Gesperrt bleibt sie auch während der Aufdeck-Animation.

### Joker
- Komplett neu gestaltet; der Joker darf aus der Karte **ausbrechen**
  (`.joker-aussen`, in Listenkarten/TV-Kacheln ausgeblendet, klickdurchlässig).
- **Im Spiel:** ✴️ **Riss** (Favorit – mit Ausbruch alle 4,5 s),
  🔯 **Siegel** (Runenkreis unter der Karte), ✨ **Glyphen** (Runen laden sich
  auf, Karte leuchtet), 🪐 **Orbit** (gekreuzte Runenringe).
- **Auswahl** im ⚙-Menü unter „Joker-Stile": Standard Zufall aus allen, per
  Häkchen einschränkbar, pro Gerät. Der Stil steht je Joker und Runde fest
  (SL, Spieler und TV zeigen denselben).
- **Geparkt** in `web/static/joker-archiv.js` (vom Spiel nicht geladen, nur
  auf der Musterseite): Ritual (Siegel+Riss), Zerrissen, Entladung, Blitz,
  Splitter, Aura. Zurückholen: siehe Kopf der Datei.
- Funktioniert mit dunklen Charakterbildern (Glow leuchtet die Figur an) und
  ohne Bild (schwebende Felsinseln).

### Verbindung: Handys springen auf Mobilfunk
- Anlass: Beim Gastgeber fiel das Internet aus (WLAN blieb) – die Handys flogen
  raus. Ursache: Handys schicken bei „WLAN ohne Internet" alles über Mobilfunk
  und finden den Laptop nicht mehr. Der Server selbst braucht kein Internet.
- **Erkennung** (`aufMobilfunk()` in `app.js`, über `navigator.connection` –
  nur Chrome/Android; iPhone kennt das nicht): Der Verbindungs-Hinweis zeigt
  dann sofort „Dein Handy ist auf Mobilfunk umgesprungen" mit Lösung. Wechselt
  das Netz zurück aufs WLAN, wird sofort neu verbunden. Im Log steht danach
  „wieder verbunden (war auf Mobilfunk)".
- **Vorbeugender Tipp** auf der Beitrittsseite (nur Touch-Geräte):
  Flugmodus an, danach nur WLAN wieder an.
- Getestet mit vorgetäuschtem Netztyp und gestopptem Server; auf einem echten
  Handy mit ausfallendem Internet noch nicht (zu Hause nachstellbar: am Router
  das Internetkabel ziehen, WLAN anlassen).

### Sonstiges
- README um fehlende Funktionen ergänzt; Fehler korrigiert (Statisten vertragen
  **2** Wunden, nicht 1).
- Paketbau (`*.spec`) filtert alle `_lab*`-Dateien aus der .exe.

---

## Gestaltungs-Leitlinien (aus den Joker-Runden)

- **Motiv nie verdecken** – besonders nicht die obere Bildmitte (Gesicht).
- **Muss mit dunklen Bildern funktionieren**, nicht nur mit hellen.
- **Kommt gut an:** Aufleuchten der ganzen Karte; alles, was **unter oder neben**
  der Karte passiert (Runenkreis); Risse / Zerreißen.
- **Kommt nicht an:** Flammen, die aus der Karte schlagen („gerupftes Huhn" –
  verworfen); kleine, schnell flackernde Blitze wirken grisselig; zu
  gleichmäßige Formen lesen sich als Kabel, Sägezahn oder Bleiglas.
- Technisch: Leuchten wird **gemalt** (Verläufe, breite halbtransparente
  Striche), nie per animiertem `filter` – das rastert pro Frame neu und ruckelt.
  Überstand seitlich höchstens ~40 Einheiten (Handy-Breite).

---

## Offene Punkte

- [x] ~~**Handy-Test** der Joker auf echten Geräten~~ – erledigt 01.10.2026,
      läuft flüssig.
- [x] ~~Version 91 → 92~~ – erledigt; **aktueller Stand ist 1.5.7** (veröffentlicht; weiter 1.5 … 1.9, 1.10 …; kleine Nachlieferungen als 1.4.1, 1.4.2 …).
      Nächstes Release also 1.5.7 → 1.6 (oder 1.5.8) (`server/paths.py`, `web/static/app.js`,
      `?v=` in `web/index.html` + `web/tv.html`, `paket/START-HIER.txt`).
- [x] ~~Stufen-Schild auf den kleinen Listenkarten~~ – dort ausgeblendet.
- [x] ~~TV-Ansicht zeigt alle Karten sofort offen~~ – Spielerkarten jetzt erst
      nach dem Aufdecken (Joker-Moment ebenso). Falls doch anders gewünscht:
      `offen(c)` in `tv.js`.
- [ ] Geparkte Joker-Stile ggf. später weiterentwickeln (Ideen: Zerrissen noch
      feiner, Entladung als Alternative zu Blitz).

## 22.12.2026 – Leere Reiter ohne Füllsatz (Kalle: „Bauen")
Am Handy fielen weg: „Noch keine Buchung." samt Überschrift „Verlauf" (Geld,
solange nichts gebucht ist), „Noch leer." (Bogen-Leerzustand) und „Noch nichts
notiert." (Notizen). Knöpfe/Kacheln zeigen den nächsten Schritt schon. Ohne
Versionssprung hier: 2.0.82.

## 22.12.2026 – Fortsetzen-Karte mit Inhalt (Kalle: „Bauen"), 2.0.84
(2.0.83 gab es nie als Release, kam zusammen mit den vier Vorschlägen unten.)
Die helle „Gespeicherte Sitzung gefunden"-Karte fiel aus dem dunklen Look und
sagte nicht, was drin ist; „Verwerfen" löschte ohne Rückfrage. Jetzt:
`Game.saved_session_info` (Runde, Helden, Gegner, Speicherzeit; im Snapshot als
`savedInfo`, nur solange `hasSavedSession`), `fortsetzenKarteHtml` in `sl.js`
(CSS `fk-`), Verwerfen fragt per `frage`. Test: `tests/test_fortsetzen_karte.py`.
Dazu Bugfix: „▶ Starten" (Schnellkampf) brach im 1400er-Fenster um und ragte aus
dem Knopf. Browser-Tests: `tests/browser/test_fortsetzen_karte_browser.py`
(eigener Dateiname – gleiche Namen in `tests/` und `tests/browser/` lassen
pytest beim Einsammeln abbrechen).

## 22.12.2026 – Vier Vorschläge (Kalle: „alle bis auf 4"), 2.0.84
Bilder: Vorschlagsrunde vom Abend. Nicht gewählt: die Uhr im „Du bist
dran!"-Balken am Handy – sie bleibt auf der Karte.
- **Kampfzonen im leeren Platz:** `zonenFuellen` in `sl.js` – im Kampf ohne
  offene Schublade und ohne angeheftete Panels links zeigt `schubladeHtml("zones",
  true)` die Zonen (kein ×). Namen stehen unter dem Medaillon (`zones.js`, CSS).
- **Leiste unten** im Pergament-Skin dunkel, mit Mini-Karten (`leistenKarte`).
  Im Gegnerzug unter 1500 px fallen „ist dran"/„danach" weg, damit die Namen
  ganz bleiben. Treffer-Wahl und Menüs in der Leiste behalten ihre hellen Farben.
- **Ruhige Zeilen:** Wildcard = `.wc-stern`, Zone/Verbündet = `.tag-ruhig`,
  „↓ danach" in der Liste entfällt (steht oben und unten).
- **Anfragen am Handy** als Blatt (`anfragenBlattHtml` in `tisch.js`), Zurück-Geste
  schließt es. Vorher klappte es in der Seite auf und schob alles darunter weg.
Test: `tests/browser/test_vorschlaege_2212.py`.

## 22.12.2026 – Zugband in allen Handy-Reitern (Kalle: „Bauen"), 2.0.85
In Bogen, Geld, Notizen, Post und Gruppe stand nur „X ist dran". Jetzt dunkles
Band: Karte + Name des Aktiven, rechts „noch 4 vor dir" / „gleich du" + eigene
Karte (`zugbandHtml` in `spieler.js`, CSS `zb-`). Zählt mit `platzUndVorMir`
(`sl.js`) wie die Liste. Solange die eigene Karte zu ist oder man selbst dran
ist, bleibt die bisherige Zeile. Höhe unverändert (40 px, mit Countdown 64 px).
Test: `tests/browser/test_zugband.py`.

## 23.12.2026 – Fünf Verbesserungen (Kalle: „Alle bis auf 4"), 2.0.86
Gebaut: (1) Notizen-Leiste leerer Themen in einer Reihe (minmax 46 px); (2) Geld: `.g-null` für leere Posten, Fater-Erklärtext raus (`GELD_STEINTEXT` entfernt); (3) `.daumen-leiste.schlank` nur für „Karte aufdecken“ außerhalb des Kampf-Reiters; (5) „Anordnung zurücksetzen“ als Zeile in `kopfMenueHtml(anordnungAbweichend)`. Nicht gewählt: größere Reiter-Beschriftung (nicht wieder anbieten). Tests: `tests/browser/test_tages_2312.py`.
## 23.12.2026 – Gruppe-Reiter ab 5 Figuren in 3 Spalten (Kalle: „Bauen"), ohne Versionssprung (kommt mit #187)
`gruppeSeiteHtml` (gruppe.js) setzt Klasse `drei` am `.gr-grid`, CSS in style.css. Test: tests/browser/test_gruppe_spalten.py.

## 25.12.2026 – Handy-Zugleiste schlank (Kalle: „Alles"), ohne Versionssprung

Vor der ersten offenen Karte des Kampfes steht in der Handy-Zugleiste nur ein Satz („Korgo ist dran"): Leiste jetzt 46 statt 82 px (`.zl-handy.schlank`, Klasse in `zugleisteHandyHtml`), Karte und Kampfzonen rücken hoch. Mit Reihe (nach dem Aufdecken) und mit Countdown bleibt die volle Höhe. Aufdecken streckt die Leiste einmal (46 → 82), danach steht alles fest; `test_zugleiste` und `test_design` angepasst. Version zählt der Börse-PR hoch.
## 25.12.2026 – Schlanke Gegnerzeilen in der SL-Reihenfolge (Kalle: „Alles"), ohne Versionssprung
Figuren „Außer Reichweite" (Zone 4, nicht pausiert) bekommen in `combatantRow` (sl.js) die
Klasse `fern`: Name und Zone nebeneinander, Karte kleiner, Mindesthöhe 40 statt 54 px
(CSS am Ende von style.css). Aktive Figur bleibt gleich hoch, damit beim Weiterschalten
nichts rückt. Test: `tests/browser/test_gegnerzeilen_fern.py`. Versionssprung macht der
Release-PR „Börse in einer Linie".

## 25.12.2026 – Börse in einer Linie (Kalle: „Alles"), Release 2.0.87
Leere Börse am Handy: `geldChips` (geld.js) lässt bei leerem Stand das Münzbild weg (Klasse `g-leer`), Fater-Symbol ohne Negativrand, Zahlen in einer Spalte. Test: `tests/browser/test_boerse_linie.py`. Dieser PR zählt hoch und bündelt #188–#190 (Gegnerzeilen, SL-Zugleiste, Handy-Zugleiste).

## 25.12.2026 – 2.0.88: Panel in Spalte bei offener Schublade (Bug)
Kalle zog Kampfzonen aus der Leiste in die linke Spalte, Bibliothek-Schublade war offen: `renderGM` zeigte links nur Schublade + Kampf, das verschobene Panel (und sein Leistenknopf) war weg. Jetzt bleiben alle Spalten-Panels unter der Schublade. Test: `test_zonen_in_spalte_bleiben_bei_offener_schublade_sichtbar`.

## 26.12.2026 – 2.0.89: Zugband vor dem Aufdecken (Nachtlauf-Vorschlag, Kalle „Bauen“)
`spieler.js` zeigt das Zugband (`zugbandHtml`) auch ohne aufgedeckte eigene Karte: rechts „noch verdeckt“ + gestrichelter Platz (`.zb-leer`), keine Platz-Zahl (sonst verriete sie die Reihenfolge). Test: `tests/browser/test_zugband.py`.
## 26.12.2026 – Anfragen als Pille (ohne Versionssprung, kommt mit 2.0.89) (Kalle: „Bauen")
Handy-Kampf: `playerQuickControls` (tisch.js) zeigt „✋ Anfragen“ als Pille (`.req-pille`, style.css, 40 px Trefferfläche) statt breitem Kasten. Test: `tests/browser/test_anfragen_pille.py`.

## 27.12.2026 – 2.0.91: Gegnerzug-Leiste ohne Erklärtext (Nachtlauf-Vorschlag, Kalle „Bauen“)
`gegnerzugLeisteHtml` (sl.js) zeigt nur noch die Angriffswerte (`.gz-leiste`, nur wenn vorhanden), den Satz „Treffer in der Zeile“ nicht mehr. Test: `tests/browser/test_gegnerzug_leiste.py`.

## 29.12.2026 – 2.0.93: Canary groß (1B v2) als zweiter Erkenner, immer mit Fallback (Kalle: „Ja, aber immer mit Möglichkeit des Fallbacks")
Messung am echten Abend 27.11. (Teil 2, 2 x 12 min, ohne Referenztext, also keine Wortfehlerrate): groß 9x Echtzeit, klein (sherpa) 5,5x; Bericht + Skript in /mnt/project-files/mitschrift/canary-gross-2026-12-29.md. Der „T S F"-Müll von Canary klein landet NICHT im Text (Filter `text_sauber` greift) – kein Bug.
`server/canary_gross.py`: ONNX von istupakov/canary-1b-v2-onnx (fester Commit, int8, ca. 1 GB) über onnx-asr, in einem **Kindprozess** (sherpa-onnx und onnx-asr bringen je eine onnxruntime.dll mit, gleicher Name – in einem Prozess unter Windows riskant; gepackte App ruft sich mit `--canary-gross` selbst auf, `sw_initiative.py`). `sprache.ZweitErkenner`: groß bevorzugt, bei fehlendem Modell/Paket/Startfehler/Absturz/Hänger (180 s je Stück) kleiner Canary für den Rest. Einstellung `gross` (Standard an), Checkbox „Großes Modell“ im Aufnahme-Panel, sobald es da ist. Download am Ende von `modelle_laden`, Fehler dort sind nicht fatal; `genauer_nachholen` holt es beim Start nach. Nach Release am Windows-Laptop prüfen: Download, ein echter Abend, Task-Manager zeigt zweiten Prozess. Tests: tests/test_canary_gross.py.

## 29.12.2026 – 2.0.94: Joker-Lohn nach SWADE-Regel (Kalle: „Merke immer nach den Regeln, ansonsten homebrew“)
`_joker_lohn_pruefen` (game.py): Joker bei Spieler/Verbündetem → alle Spieler +1, SL nichts; Joker bei Gegner → SL-Pool +1 plus +1 je Wild-Card-Gegner, Spieler nichts (Handy-Münze kommt dann nicht, `jokerLohn.spieler` leer). Tests: test_joker_lohn.py, Browser-Tests 1512 + joker_lohn_browser angepasst.

## 30.12.2026 – 2.0.96: Mitschrift nach Neustart nachholen (Nachtlauf 3, Voice-Test)
Voice-Test mit Piper-Testsatz + Chromium-Fake-Mikro über die echte App: Aufnahme/Pause/Ende ok, Canary groß ok (11,5x Echtzeit, WER ~2 %), Fallback bei kaputtem Modell ok. Lücke: Aufnahme sauber beendet, Server 1 s später weg → `unterbrochene_abschliessen` übersprang sie (ende gesetzt), nie Mitschrift. Jetzt auch beendete Aufnahmen < 2 Tage ohne Transkript. Tests: tests/test_aufnahme.py.

---

## 2.0.98 – Notizen-Zeilen ohne Vorschau (Nachtlauf 30.12.)

Kalle „Bauen“: Themen-Zeilen im Notizen-Register (`nd-zeile`) ohne
`nd-vorschau` (abgeschnittener Text, doppelt zu „Zuletzt geändert“).

## 30.12.2026 – CI-Mails: wacklige Browser-Tests (ohne Versionssprung)
Rote Läufe (main 81e6dfa, PR-Zwischenstände 28.–30.12.) hatten jeweils einen anderen Browser-Test als Ursache, immer ein 5-s-`warte_bis`-Timeout bzw. zu früh geprüfter Text auf dem langsamen Windows-Runner (Lauf ~50 min). Gleicher Code lief im nächsten Lauf grün; beide Wiederholungen fielen direkt nacheinander (2 s Pause) in dieselbe Lastspitze. Fix: Standard-Frist `warte_bis` 5 s → 12 s (kostet nur im Fehlerfall Zeit), `--reruns-delay` 2 → 5. Keine Tests abgeschaltet.

---

## Spielmodus als Auswahl-Chip (ohne Versionssprung) (Nachtlauf 31.12.)

Kalle „Bauen“: `.modus-kopf` (modi.js modusKopfHtml) per CSS als Messing-Chip
mit Punkt + Pfeil statt flachem Knopf. Nur style.css. Test: test_modus_chip.py.
