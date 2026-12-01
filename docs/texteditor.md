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

**Paket für die Weitergabe (veröffentlicht: 0.1 Beta; gebaut, nicht veröffentlicht: 0.2 Beta):** `python tools/texteditor_paket.py` baut
`build/texteditor-<Version>/Anstoss3-Texteditor-<Version>.zip` (`Texteditor.html`, `Anleitung.pdf` aus `texteditor/anleitung.html`
über Edge ohne Fenster, `LIESMICH.txt`). Die Versionsnummer steht in der Kopfzeile des Editors. Die in die HTML-Datei
eingebettete Fassung des Katalogs lässt Programmstellen und Lesepakete weg; die Anzeige der Wirkungen blendet
Feldangaben und Adressen aus (`schlicht()`), „V:“ wird als „vermutlich“ gezeigt. Die Bilder der Anleitung
(`texteditor/bilder/`) entstehen aus einer Kopie des Editors mit angehängtem Ladeskript (`build/texteditor-<Version>/demo.html`,
Aufruf über den lokalen Vorschau-Server und Edge `--screenshot`). Entwurf des Forenbeitrags: `texteditor/forenbeitrag.md`.

## Bedienung in Kürze
1. Spiel beenden. „Spielordner öffnen“ (Ordner mit `anstoss3.exe`).
2. Links Gruppe, Mitte Text, rechts bearbeiten. Zu einer Frage stehen Antworten, Ergebnistexte und Wirkung zusammen.
3. „Geänderte Dateien schreiben“: legt je Datei einmal `<Datei>.vor-texteditor` an und schreibt dann. Beim nächsten
   Öffnen ist diese Sicherung der Vergleichsstand („Original“).
4. „Textpaket speichern“ / „Textpakete laden“: JSON nur mit den Änderungen (`alt` / `neu` / `von` je Text, dazu Name
   und Beschreibung; Format 2, Format 1 wird weiter gelesen). Mehrere Pakete lassen sich auf einmal laden
   (`paketAnwenden`): unverändert hier → übernehmen; gleich geändert → nichts zu tun; anders geändert → Konflikt
   (`S.konflikte`, Gruppe „Konflikte“, Auswahl je Fassung); anderer Ausgangstext → nicht übernommen und gemeldet.
   Die Herkunft je Text (`S.von`) bleibt im zusammengeführten Paket erhalten (ab 0.2 Beta).
Nicht geschriebene Änderungen merkt sich der Browser und stellt sie beim nächsten Laden wieder her.

## Dateien und Formate (G)
| Datei | Inhalt | Format | Grenzen |
|---|---|---|---|
| `texte\Ereignis.saq` | 2483 Meldungstexte | int32 Größe, int32 Anzahl, dann jedes Byte XOR voriges gespeichertes Byte; Texte mit 0 getrennt, Nummern ab 1 | Lader `0x005EF298` verlangt genau 273692 Bytes (`0x005EF303`) und 2483 Texte. Der Editor füllt hinter dem letzten Text mit Nullbytes auf; länger geht nicht, dafür müssen andere Texte kürzer werden (Anzeige „Zeichen frei“). Original: 0 Zeichen frei. |
| `texte\Interv.saq` | 568 Interviewfragen | int32 Anzahl; Datensatz: int32 Länge, Kopf bis +0x5C, 6 Texte (2 Fassungen der Frage, 4 Antworten); Wirkung der Antwort a ab +0x24 + a×8: zwei Paare (Art, Wert) int16 | Lader `0x0065F0B8` liest höchstens 0x80000 Bytes (Datei heute 343884) |
| `texte\fort.saq` | 712 Fragen des Trainertests | 3 × int32 Fragen je Stufe (236, 275, 201), int32 Zahl der Texte (1424), int32 Textgröße, Offsets, Text byteweise invertiert (255 − b); Text 2k Frage, 2k+1 vier Antworten mit Komma | Lader `0x004A6AD4` (Speicher nach Dateigröße). Anzeige `0x004A7599`: **erste Antwort richtig**, gezeigt mit zwei der drei falschen an zufälliger Stelle; Antwortzeile wird in 500 Bytes kopiert; kein Komma in einer Antwort |
| `deb\MeineDialoge.rch` | 4325 Oberflächentexte (1000–5324), darunter Ansprachen | „V10“, int32 Zahl der Dialoge (422), Tabelle (Offset, Kennung) ab 0x10; Grafiknamen, Klangnamen, Texte: je `[Anzahl int16]`, Einträge `[Nr int16][Text 0]`, mit 0xCD auf gerade Länge aufgefüllt; danach die Dialoge | Die Offsets der Dialoge sind absolut (Lader `0x004318FA`, Texte `0x007B7DB8`). Ändert sich die Länge der Texte, verschiebt der Editor alle 422 Offsets. **Im Spiel noch nicht erprobt.** |
| `texte\Praesid.txt`, `VorstInt.txt`, `gegint.txt`, `sukint.txt` | Gespräche | eine Zeile je Text (CRLF) | Zeilenzahl fest; Zeilen nur aus einer Zahl oder „BlockN“ sind Steuerzeilen (gesperrt) |
| `texte\textmodus.bin` | Spielkommentar des Textmodus: 4912 Knoten, 6943 deutsche Texte | int32 1, int32 5858, dann Knoten in Vorordnung: `[int32 Ebene][Kopf 0x2A Bytes][5 × int16 Zahl der weiteren Fassungen je Sprache][je Sprache: erster Text 0, dann die Fassungen 0]`, mit 0 auf Vielfache von 4 aufgefüllt. Sprache 0 deutsch, 1 englisch, 2–4 leer. Kopf +4 (Wort) Nummer eines Abschnitts (0 bei Sätzen), Kopf +6 (Wort) Gewicht | Lader `0x007345DA` liest höchstens 0x200000 Bytes, je Knoten 0x80 Bytes im Speicher (Puffer 0x200000); Knoten liest `0x007344F0` (ein Knoten mit kleinerer Ebene beendet die Kinder), Inhalt `0x0073417D`. Keine Offsets in der Datei, Längen also frei. Ein Text, der mit „KEIN T“ beginnt, ist Endmarke (Vergleich bei `0x007370F8` und `0x007385ED`) |

Nicht im Editor: `texte\ereigN.saq` (wird von der exe nicht geladen), `Kunden.txt` (Namen).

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
- Spielkommentar (seit 0.3 Beta im Editor): Die übrigen Kopffelder der Knoten (Bedingungen, wann ein Zweig gewählt
  wird) sind nicht gelesen; die Bedeutung der Platzhalter %1–%17 ist aus dem Wortlaut abgeleitet. Fassungen lassen sich
  nicht hinzufügen oder entfernen, obwohl das Format es zuließe (bewusst gesperrt, im Spiel nicht erprobt).
- Kopffelder der Interview-Datensätze (wann welche Frage gestellt wird) – für das Ändern der Texte nicht nötig.
- Die oben genannten Reste bei den Fragen und Ansprachen.
- Erprobung im Spiel: geänderte `Ereignis.saq`, `Interv.saq`, `fort.saq` und vor allem eine `MeineDialoge.rch` mit
  geänderter Länge.

## Stand und nächste Schritte (1.12.2026)
- **Veröffentlicht:** 0.1 Beta (Release `texteditor-0.1-beta`, Vorabversion; Quelltext im öffentlichen Repository).
- **Gebaut, nicht veröffentlicht:** 0.2 Beta (Textpakete zusammenführen, Konflikte) und 0.3 Beta (Spielkommentar).
  Der Arbeitsstand ist 0.3 Beta; Paket `build/texteditor-0.3-beta/`. Vor einer Veröffentlichung: Erprobung im Spiel,
  dann `tools/veroeffentlichen.py`, Unterschied ansehen, hochladen, Release über die GitHub-API (Skript lokal
  `analyse/skripte/texte/release_texteditor.py`, Tag und Zip-Namen anpassen), Download-Zeile im Forenbeitrag umstellen.
- **Wünsche aus dem Forum (1.12.2026):**
  - Auslöser der Interviewfragen („wird gestellt, wenn …“): nicht untersucht. Die Bedingungen stehen im Kopf der
    Datensätze von `Interv.saq` (Satz +8 bis +0x23, wird bisher unverändert durchgereicht); die Auswahl trifft das
    Programm vor der Auswertung `0x0065FF9E` (u. a. `0x0065FCA8`, `0x0065F9E0`). Umfang etwa wie die Ansprachen-Routine.
  - Guide zu allen Interviewfragen und Antworten als PDF: zurückgestellt. Ein fertiges PDF enthielte den Wortlaut des
    Spiels; Alternative wäre eine Übersicht, die der Editor aus den eigenen Dateien erzeugt. Dazu grundsätzliche
    Zurückhaltung beim „Decodieren“ (siehe HANDOFF).
- **Auslöser der Gespräche (am Code gelesen, noch nicht im Editor angezeigt):** Beide stehen hintereinander im Ablauf
  nach dem Spiel (`0x00650B84`, Aufrufe `0x00651BD5` und `0x00651BE8`) und entfallen, wenn `0x006A5B60` für den Manager
  einen Wert ungleich 0 liefert (dword im statischen Managersatz, gesetzt bei `0x006A5B81`; Bedeutung nicht gelesen).
  - Interview des Vorstands (`0x007788D2`): nur wenn das letzte Spiel verloren ging (`0x0069947B`), der Ansehenswert
    des Managers (`0x007701B2`) unter 60 liegt und ein Zufallswert 0–3 gleich 0 ist.
  - Gespräch mit dem Präsidenten (`0x006D36BD`): nur wenn Bit 2 in Manager +0xA4 gesetzt ist. Gesetzt wird es in
    `0x006D360A` (Aufruf aus `0x00770267`), wenn Bit 1 und Bit 4 nicht gesetzt sind, `0x006FE28C(Manager) / 30` mindestens
    24 ergibt (Bedeutung des Zeitwerts nicht gelesen), der Ansehenswert unter 58 liegt, Verein +0xDE ungleich 0 ist,
    das letzte Spiel verloren ging und `0x00775F6E(Verein)` größer als 0 ist. Nach dem Gespräch wird Bit 1 gesetzt und
    Bit 2 gelöscht.
  - Direkt davor im selben Ablauf: Interview mit einem Spieler (`0x0070A5C4` / `0x0070A60A`), dessen Textdatei
    `texte\Spieleri.txt` es im Spielordner nicht gibt.
- **Platzhalter:** Der Editor meldet jede Abweichung als Fehler. Lockerung besprochen, nicht umgesetzt: nummerierte
  Platzhalter dürfen wegfallen oder mehrfach stehen (`0x005EEE7F` setzt für fehlende „?“), `%s` nur am Ende weglassen.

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
