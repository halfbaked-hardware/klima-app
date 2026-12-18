# Klima-App Deutschland

Eine Lern-App für Schulklassen (Klasse 10-13): Die Schüler*innen wählen auf einer Karte eine Wetterstation des Deutschen Wetterdienstes und untersuchen Temperatur, Schwellentage und Niederschlag – mit Trend, Temperaturanomalie, Warming Stripes, Zeitscheiben, Stationsvergleich und Lerneinheiten mit Übungen.

Weiterentwicklung der Karlsruher Klima-App (R/Shiny) von Dr. Kay Burger, Jun.-Prof. Dr. Engin Kardas und Prof. Dr. El Hamdani-Ludwig.

Die App ist eine reine Webseite: Sie läuft komplett im Browser, braucht keinen Server und wird kostenlos über **GitHub Pages** veröffentlicht.

## Ordner

| Ordner | Inhalt |
|---|---|
| `docs/` | Die App selbst. `docs/index.html` enthält alle Texte, das Design und das Programm. |
| `docs/en.html` | Englische Fassung – wird automatisch aus `index.html` erzeugt, nicht von Hand ändern. |
| `docs/data/` | Aufbereitete Klimadaten (werden automatisch erzeugt – nicht von Hand ändern). |
| `docs/lib/` | Programmbibliotheken (Karte, Diagramme) und die Schrift Lato (werden automatisch geholt). |
| `tools/` | Skripte, die die DWD-Daten laden und aufbereiten, sowie die historische Karlsruher Klimareihe. |
| `.github/workflows/` | Automatische Abläufe „App bauen und DWD-Daten aktualisieren“ und „Englische Fassung bauen“. |

## Texte selbst ändern

1. Auf GitHub die Datei `docs/index.html` öffnen.
2. Oben rechts auf das **Stift-Symbol** („Edit this file“) klicken.
3. Mit **Strg+F** (Mac: Cmd+F) die Stelle suchen, z. B. einen Satz einer Forscherfrage.
4. Nur den Text zwischen den spitzen Klammern ändern, z. B. in `<p>Hier steht der Text.</p>` nur „Hier steht der Text.“.
5. Oben rechts auf **„Commit changes …“** und dann noch einmal auf **„Commit changes“** klicken.
6. Nach ein bis zwei Minuten ist die Änderung auf der Webseite zu sehen (eventuell Seite neu laden).

Wo was steht:

- **Forscherfragen:** Suche nach `class="ff"`.
- **Merke-Kästen:** Suche nach `class="merke"`.
- **Erklärungen der Fachbegriffe** (Pop-ups): Suche nach `const GLOSSAR`. Jeder Eintrag hat die Form `trend: ['Titel', 'Erklärung'],` – nur den Text in den Anführungszeichen ändern.
- **Erklärungen zu den Analyseverfahren** (Seitenleiste „Erklärung“ und Seite „Hilfe“): Suche nach `data-lp="`.
- **Fragen zum Testen:** Suche nach `mc($('#lc`.
- **Farben:** ganz oben in der Datei, z. B. `--brand` (Dunkelblau, Knöpfe und Leiste), `--akzent` (Türkis, Navigation und Erklärungen), `--frage` (Orange, Fragen). `--warm` (Rot) und `--cold` (Blau) sind nur für warm/kalt in den Daten gedacht.

Jede Änderung wird gespeichert und kann im Reiter „History“ der Datei wieder rückgängig gemacht werden. Größere Änderungen an Diagrammen oder Rechnungen am besten nicht direkt hier, sondern mit Hilfe vornehmen – ein falsches Zeichen im Programmteil kann die ganze Seite lahmlegen.

## Englische Fassung

Oben rechts in der App schaltet der Knopf **EN / DE** zwischen Deutsch und Englisch um. Die englische Seite `docs/en.html` wird automatisch erzeugt, sobald `docs/index.html` gespeichert wird (Ablauf „Englische Fassung bauen“, dauert etwa eine Minute).

Die Übersetzungen stehen in `tools/uebersetzung_en.json`, jeweils als Paar `"deutscher Text": "englischer Text"`.

- **Deutschen Text geändert?** Dann fehlt danach die Übersetzung dieser Stelle – sie bleibt auf der englischen Seite deutsch. Im Reiter **Actions** → „Englische Fassung bauen“ → letzter Lauf steht unter „Englische Fassung erzeugen“, welche Texte fehlen. In `tools/uebersetzung_en.json` den neuen deutschen Text (genau so, wie er in `index.html` steht) mit seiner Übersetzung eintragen.
- **Englischen Text verbessern?** In `tools/uebersetzung_en.json` nur den rechten Teil ändern.
- Einträge mit `null` sind Programmteile oder Eigennamen, die absichtlich nicht übersetzt werden.

## Daten

- **Quelle:** Deutscher Wetterdienst, Climate Data Center (https://opendata.dwd.de/climate_environment/CDC/), Lizenz CC BY 4.0: tägliche Klimadaten aller Stationen (Tagesmittel, Höchst- und Tiefsttemperatur, Niederschlag) sowie Gebietsmittel für Deutschland und die Bundesländer.
- **Orte und Postleitzahlen** für die Ortssuche (`docs/data/orte.json`): GeoNames (https://www.geonames.org/), Lizenz CC BY 4.0, aufbereitet aus dem Datensatz zauberware/postal-codes-json-xml-csv.
- **Karlsruher Klimareihe 1779–2022:** aus der ursprünglichen Karlsruher Klima-App (`tools/Die_Klimareihe.csv`).
- **Aktualisierung:** automatisch am 15. Februar und 15. August. Von Hand: Reiter **Actions** → **App bauen und DWD-Daten aktualisieren** → **Run workflow**. Der Ablauf dauert etwa 10–20 Minuten.
- **Regeln:** Ein Monatsmittel gilt, wenn höchstens 3 Tage fehlen; ein Jahreswert, wenn alle 12 Monate gültig sind. Niederschlagssummen gelten, wenn höchstens 1 Tag im Monat fehlt. Lücken werden nicht aufgefüllt.

## Lizenzen der verwendeten Bausteine

Leaflet (BSD-2-Clause), Plotly.js (MIT), Schrift Lato (SIL Open Font License, `docs/lib/fonts/OFL-Lato.txt`), Ländergrenzen: Natural Earth (gemeinfrei).
