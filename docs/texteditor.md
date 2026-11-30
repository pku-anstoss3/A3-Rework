# Texteditor für die Texte von Anstoss 3

Stand 30.11.2026 (Nacht auf den 1.12.), Grundlage `anstoss3.exe` 1.40. G = am Code oder an den Daten gelesen,
V = vermutet. Nichts hiervon ändert die exe; der Editor schreibt nur Textdateien.

## Zweck
Die Texte des Spiels (Meldungen, Zeitungsmeldungen, Fragen mit Antworten, Ansprachen vor dem Spiel und in der Halbzeit,
Interviews, Trainertest, Gespräche) sollen sich ändern lassen, ohne dass Text und Wirkung auseinanderlaufen. Die Wirkung
bleibt immer, wie sie im Programm steht; der Editor zeigt sie nur an.

## Teile
| Datei | Aufgabe |
|---|---|
| `texteditor/Texteditor.html` | der Editor, eine einzelne Datei ohne Installation (Chrome/Edge: Ordnerzugriff; andere Browser: Dateien wählen, Ergebnis als Download) |
| `texteditor/katalog.json` | Katalog (Kategorie, Verknüpfungen, Wirkung je Text); enthält keine Spieltexte; ist in die HTML-Datei eingebettet. Die ausführliche Fassung mit Programmstellen und Lesepaketen schreibt der Erzeuger nach `analyse/meldungen/katalog_voll.json` (lokal) |
| `texteditor/wirkungen.json` | von Hand am Code gelesene Wirkungen (Fragen, Halbzeit, Gespräche); Quelle für den Katalog |
| `tools/a3texte.py` | Referenz für alle Dateiformate: `pruefen` (Rundlauf), `export`, `import` |
| `tools/texte_katalog.py` | baut den Katalog aus exe, Analyse-Dateien und `wirkungen.json` und bettet ihn ein |
| `tools/texteditor_test.js` | prüft die Formatlogik des Editors ohne Browser gegen `a3texte.py` |

Nach Änderungen an `wirkungen.json`: `python tools/texte_katalog.py`, dann `node tools/texteditor_test.js original`.

**Paket für die Weitergabe (Stand 0.1 Beta):** `python tools/texteditor_paket.py` baut
`build/texteditor-0.1-beta/Anstoss3-Texteditor-0.1-beta.zip` (`Texteditor.html`, `Anleitung.pdf` aus `texteditor/anleitung.html`
über Edge ohne Fenster, `LIESMICH.txt`). Die Versionsnummer steht in der Kopfzeile des Editors. Die in die HTML-Datei
eingebettete Fassung des Katalogs lässt Programmstellen und Lesepakete weg; die Anzeige der Wirkungen blendet
Feldangaben und Adressen aus (`schlicht()`), „V:“ wird als „vermutlich“ gezeigt. Die Bilder der Anleitung
(`texteditor/bilder/`) entstehen aus einer Kopie des Editors mit angehängtem Ladeskript (`build/texteditor-0.1-beta/demo.html`,
Aufruf über den lokalen Vorschau-Server und Edge `--screenshot`). Entwurf des Forenbeitrags: `texteditor/forenbeitrag.md`.

## Bedienung in Kürze
1. Spiel beenden. „Spielordner öffnen“ (Ordner mit `anstoss3.exe`).
2. Links Gruppe, Mitte Text, rechts bearbeiten. Zu einer Frage stehen Antworten, Ergebnistexte und Wirkung zusammen.
3. „Geänderte Dateien schreiben“: legt je Datei einmal `<Datei>.vor-texteditor` an und schreibt dann. Beim nächsten
   Öffnen ist diese Sicherung der Vergleichsstand („Original“).
4. „Textpaket speichern / laden“: JSON nur mit den Änderungen (`alt` / `neu` je Text), zum Weitergeben im Forum. Beim
   Laden werden nur Texte übernommen, deren bisheriger Wortlaut zum Paket passt; der Rest wird gemeldet.
Nicht geschriebene Änderungen merkt sich der Browser und stellt sie beim nächsten Laden wieder her.

## Dateien und Formate (G)
| Datei | Inhalt | Format | Grenzen |
|---|---|---|---|
| `texte\Ereignis.saq` | 2483 Meldungstexte | int32 Größe, int32 Anzahl, dann jedes Byte XOR voriges gespeichertes Byte; Texte mit 0 getrennt, Nummern ab 1 | Lader `0x005EF298` verlangt genau 273692 Bytes (`0x005EF303`) und 2483 Texte. Der Editor füllt hinter dem letzten Text mit Nullbytes auf; länger geht nicht, dafür müssen andere Texte kürzer werden (Anzeige „Zeichen frei“). Original: 0 Zeichen frei. |
| `texte\Interv.saq` | 568 Interviewfragen | int32 Anzahl; Datensatz: int32 Länge, Kopf bis +0x5C, 6 Texte (2 Fassungen der Frage, 4 Antworten); Wirkung der Antwort a ab +0x24 + a×8: zwei Paare (Art, Wert) int16 | Lader `0x0065F0B8` liest höchstens 0x80000 Bytes (Datei heute 343884) |
| `texte\fort.saq` | 712 Fragen des Trainertests | 3 × int32 Fragen je Stufe (236, 275, 201), int32 Zahl der Texte (1424), int32 Textgröße, Offsets, Text byteweise invertiert (255 − b); Text 2k Frage, 2k+1 vier Antworten mit Komma | Lader `0x004A6AD4` (Speicher nach Dateigröße). Anzeige `0x004A7599`: **erste Antwort richtig**, gezeigt mit zwei der drei falschen an zufälliger Stelle; Antwortzeile wird in 500 Bytes kopiert; kein Komma in einer Antwort |
| `deb\MeineDialoge.rch` | 4325 Oberflächentexte (1000–5324), darunter Ansprachen | „V10“, int32 Zahl der Dialoge (422), Tabelle (Offset, Kennung) ab 0x10; Grafiknamen, Klangnamen, Texte: je `[Anzahl int16]`, Einträge `[Nr int16][Text 0]`, mit 0xCD auf gerade Länge aufgefüllt; danach die Dialoge | Die Offsets der Dialoge sind absolut (Lader `0x004318FA`, Texte `0x007B7DB8`). Ändert sich die Länge der Texte, verschiebt der Editor alle 422 Offsets. **Im Spiel noch nicht erprobt.** |
| `texte\Praesid.txt`, `VorstInt.txt`, `gegint.txt`, `sukint.txt` | Gespräche | eine Zeile je Text (CRLF) | Zeilenzahl fest; Zeilen nur aus einer Zahl oder „BlockN“ sind Steuerzeilen (gesperrt) |

Nicht im Editor: `texte\textmodus.bin` (Spielkommentar im Textmodus, 790 KB, deutsch und englisch, Aufbau nicht
ausgelesen), `texte\ereigN.saq` (wird von der exe nicht geladen), `Kunden.txt` (Namen).

Zeichensatz Windows-1252. Die Byte-Werte 0x81, 0x8D, 0x8F, 0x90, 0x9D haben dort kein Zeichen und bleiben als
Steuerzeichen erhalten. Geprüft: alle acht Dateien gehen byte-genau durch Lesen und Schreiben (Original und Spielordner),
und Änderungen ergeben im Editor dieselben Bytes wie in `a3texte.py`.

## Regeln, die der Editor prüft
- Platzhalter (`%1`…`%9`, `%s`, `%d`, `|1`, `\t`) müssen in gleicher Zahl bleiben (Fehler); bei mehreren `%s` zählt die
  Reihenfolge (Hinweis).
- Zeitungsmeldungen (`0x00789C32`): der Text wird in einen Puffer von 508 Bytes kopiert und am **ersten** Bindestrich
  geteilt (Schlagzeile / Unterzeile). Ohne Bindestrich bekommt die zweite Formatierung einen Nullzeiger.
- Trainertest: genau vier Antworten.
- Texte, die auch der Fehler-Patch ersetzt (20 Nummern, `SAQ_TEXTE` in `tools/patch_bauen.py`): Hinweis, weil dessen
  Installer die Textdatei bei unbekanntem Wortlaut unverändert lässt. Reihenfolge also: erst Patch, dann Texte.
- Länger als der längste Originaltext der Datei: Hinweis (Puffergrößen der Anzeige sind nicht einzeln gelesen).

## Katalog: was belegt ist
- **Kategorien der 2483 Meldungstexte:** 40 Fragen, 37 Antworten, 32 Ergebnistexte (aus den 80 Fragen-Datensätzen
  `0x0088F090`, G), 67 Zeitungsmeldungen (feste Aufrufe von `0x00789C32`, G), 11 Ansprachen, 45 Reaktionen im
  Einzelgespräch der Halbzeit (Nummernbereich 2001–2045), 427 Stadion/Fangesänge (ab 2057, Nummernbereich), 54 nur in
  nie ausgeführten Routinen, 104 Kurztexte (nach Länge, V), Rest „Meldung“.
- **Fragen-Datensätze:** Frage, Antworten und Ergebnistexte sind verknüpft (G). Die Wirkung jeder Antwort ist für alle
  43 benutzten Datensätze am Code gelesen (`wirkungen.json`, mit Fundstelle). Reste: Datensatz 65 Antwort 2 (Zweig ab
  `0x00657A01`), der Fragetext der zweiten Benutzung von Datensatz 16 (`0x006071A5`) und der Datensätze 67 und 69
  (Tabelle nennt den Platzhaltertext 1646).
- **Interviews:** die Wirkung steht in der Datei und wird beim Laden entschlüsselt (Auswertung `0x0065FF9E`): Art 1
  Fans, 2 Öffentlichkeit, 3 Medien, 6 Vertrauenswert (Manager +0x9C), 13 Stimmung im Verein, 7/8 Schiedsrichter,
  4/5/9/10/11/16/17 Ablauf des Interviews, 18–34 Motivation eines Spielers (nur Rollen 20 und 30 belegt),
  12/14/15/35/36 ohne Wirkung.
- **Halbzeitansprachen** (Oberflächentexte 4413–4425, Liste `0x00881A14`): Auswertung `0x0064AD03` für alle 13 gelesen;
  Nummer 13 hat dort keinen Fall. Die Zuordnung Listenplatz → Nummer ist aus der Tabelle abgeleitet.
- **Ansprachen vor dem Spiel** (Tabelle `0x00884C90`, Gruppen `0x008851B8`, Reaktionstexte `0x00885270`–`0x008852A0`):
  Gruppe, Prozentwerte und die Bedingung „passt, wenn …“ für alle 54 aus der Prüfroutine `0x005141C9`. Die
  Bedingungen sind wörtlich aus dem Code übertragen; die Namen einiger Größen sind vermutet und im Editor so
  gekennzeichnet (letztes Spiel = Verein +0x11E4, Hinspielwerte = Partie +8/+9, Ergebnisserie = Verein +0xD8).
  Drei Fälle sind Kurzfassungen (20, 30, 52), bei 43 fehlt eine Unterprüfung (`0x0075001E`).
- **Trainertest:** Stufen; richtige Antwort = erste der vier in der Datei, Auswertung `0x004A7B4F` vergleicht den
  gedrückten Knopf mit dem zufälligen Platz der ersten Antwort (im Spiel ist die Reihenfolge also nicht fest). Acht
  Fragen erzeugt das Spiel selbst (Oberflächentexte `IDS_FORTB_*`, Routine `0x004A70DD`).
- **Gespräche:** Präsident: Aufbau und Auswertung belegt (`0x006D3988`: nur die Antwort der dritten Runde zählt,
  Antwort 3 Vertrauenswert −5, Antwort 4 −10 und Merker). Vorstand, Gegnertrainer, Duell: in Dialog und Aufrufer kein
  Aufruf einer Wirkungsroutine gefunden; Aufbau aus den Dateien abgeleitet.
- **Platzhalter:** Der Editor bietet je Text die Platzhalter des Originals zum Einfügen an (Rechtsklick oder Knopf).
  Die Bedeutung (Spielername, Geldbetrag …) ist aus den Wörtern um den Platzhalter im Originaltext abgeleitet, nicht aus
  dem Code; in Fragen sind %4 und %5 Geldbeträge (aus den gelesenen Datensätzen).

## Im Nachgang (bewusst zurückgestellt, mit Umfang)
- `texte	extmodus.bin`: Baum aus Knoten mit deutschen und englischen Texten in fester Verschachtelung (Kopf: 1,
  5858 Knoten; Lader `0x007345DA`). Nicht aufgenommen: Die Spieltexte waren nicht Teil des Auftrags, und der
  Aufbau müsste erst ganz gelesen werden.
- Kopffelder der Interview-Datensätze (wann welche Frage gestellt wird) – für das Ändern der Texte nicht nötig.
- Die oben genannten Reste bei den Fragen und Ansprachen.
- Erprobung im Spiel: geänderte `Ereignis.saq`, `Interv.saq`, `fort.saq` und vor allem eine `MeineDialoge.rch` mit
  geänderter Länge.

## Auffälligkeiten beim Lesen (nicht bewertet, nichts geändert)
- Frage 432 (Datensatz 14): Antwort 2 „überlegen“ und Antwort 3 „wird nicht spielen“ haben dieselbe Wirkung.
- Frage 1979 (Datensatz 72): als Antwortknöpfe dienen die Texte 1980 und 1981, die wie Ergebnistexte klingen.
- Frage 173 (Kinderheim): „Ja“ bucht an dieser Stelle kein Geld.
- Halbzeitansprache 13 („Wenn wir verlieren …“) hat in `0x0064AD03` keinen Fall.
- Halbzeit: „Begeisterung zeigen“ und „Spieler loben“ senken den Partiewert (Block +0x0C) und heben die Stimmung.
- Ansprache 31 („Die Niederlage im letzten Spiel wirft uns nicht um“) verlangt einen negativen Wert der Routine
  `0x00775F0A`, die laut Beschreibung nie negativ wird – sie kann dann nie passen (V).
- Ansprache 47 („6-Punkte-Spiel“): die Bedingung läuft ohne Abschluss in den Fall 48 weiter und passt dadurch immer.
- Ansprachen 11 („Unentschieden genügt“) und 24 („Revanche“) verlangen im Rückspiel dieselbe Lage der Hinspielwerte.
- Präsidentengespräch: die Antworten der ersten beiden Runden werden gespeichert, aber nirgends gelesen.
- Frage 67/69: der Datensatz nennt als Fragetext den Platzhalter 1646.
