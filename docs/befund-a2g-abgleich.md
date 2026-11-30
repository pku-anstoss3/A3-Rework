# Befund: Abgleich mit dem A2G-Patch (26.11.2026)

Anlass: Der A2G-Patch (Anstoss 2 Gold, Forum der Anstoss-Jünger, Thema 7349, Fassung bis 0.9) behebt eine Reihe von
Fehlern. Auftrag des Nutzers: prüfen, ob dieselben Fehler in Anstoss 3 vorkommen, und die Machbarkeit einschätzen.
Jeder Punkt ist am A3-Code (Original 1.40) gelesen. **G** = am Code oder an Daten belegt, **V** = Vermutung.
Arbeitsnotizen mit allen Zwischenschritten: `analyse/a2g-abgleich.md` (lokal). Nichts davon ist gepatcht.

## Übersicht
| A2G-Punkt | In A3 | Abschnitt |
|---|---|---|
| Geldanlagen, Notenschnitt, Liste „Meiste Einsätze“, Trainerkompetenz, Trainer-Nachwuchs, Mausklicks (GOG-ddraw) | gab es auch, mit 1.41–1.44 behoben | – |
| Ereignisse: Meldung passt nicht zur Wirkung | gab es auch, mit 1.45 behoben; neu K51 (Fischvergiftung) | `befund-meldungen.md` 6.18 |
| Ereignis-Abstürze (ausgeloster Spieler ohne Prüfung) | **ja, vier Stellen** | 1 |
| Langer Windows-Betrieb (24 Tage) | nein; eigene Variante nach 49,7 Tagen an zwei Stellen | 2 |
| Verhandlungssperre lässt nicht nach | Fehler im Code vorhanden, in 97 Spielständen nie wirksam | 3 |
| Interviews ohne Wirkung | nein; zwei Wirkungsarten unfertig | 4 |
| Ansprachen ohne Abzug | kein Abzug wie A2G; dazu wirken die Prozente der passenden Ansprache nie (K57) | 5 |
| Manager-Ereignisse aus der falschen Tabelle | nein | 6 |
| Schiedsrichter-Groll trifft den falschen Verein | nein; Nebenfund im Dialog „Schiedsrichter ablehnen“ | 7 |
| Kadergröße (31. Spieler) | nein (Platz 40, Grenze 35, in 97 Spielständen höchstens 35) | 8 |
| Kontostand über 2,1 Mrd. | nein (int64) | 8 |
| Große Festplatten, Videos (Indeo), Audiogerät, Kopierschutz der GOG-Fassung | nein | 8 |
| Pokalauslosung, Aufstellungsknöpfe, Kalkulation, Pfeiltasten, Auflösung nach Absturz, Fensterrahmen, Linie an Animationen, Abspann-Tempo | eigener Oberflächencode, nur bei beobachtetem Symptom prüfbar | 8 |
| Mehr Tore, Texte (Euro, Liganamen, Quiz) | Balancing bzw. im Editor anpassbar, kein Fehlerpatch | – |

## 1. Ausgeloster Spieler wird ohne Prüfung benutzt (G)
Die Auslosungen aus `analyse/meldungen/namen.tsv` liefern 0, wenn kein Kandidat da ist, die gezogene Spielernummer über
17000 liegt oder (mit Flag 1) der Spieler abwesend ist: Wort Spieler +0x6A ≠ 0, Grund in +0x66 (Kaderliste
`0x0050B7DF`: Nationalmannschaft, Gefängnis u. a.). Beispiel `0x005EBBF6`: zufälliger Kaderplatz, 0 bei Nr > 0x4268 oder
(Flag und +0x6A ≠ 0). Alle 137 Aufrufe der 21 Auslosungen geprüft; an vier Stellen wird der Zeiger ohne Prüfung benutzt
(Lesezugriff auf eine Adresse nahe 0, Absturz):

| Stelle | Ereignis | Auslosung | Bedingung | Benutzung |
|---|---|---|---|---|
| `0x005F3E78` in `0x005F3BAF` | Text 244 Malaria | `0x005EB4AA(Verein, 1)` (nicht verletzt, nicht angeschlagen) | Land 0x0E, Tageszähler ≤ 30 | Meldung `0x005EE5C0`, Verletzung `0x00766B92` |
| `0x00603736` in `0x00602594` | Text 321 Wechselgerüchte | `0x005EBBF6(Verein, 1)` | – | sofort `0x006FF037` |
| `0x00604EAA` in `0x00602594` | Text 366 kein neuer Vertrag | `0x005EBBF6(Verein, 1)`, bis zu 5 Versuche | Monat 5 oder 6 | sofort `0x006FF01B` (Alter) |
| `0x006A7BB9` in `0x006A7A7D` | Termin 0x3D (`0x006A6C20`) | `0x005EBBF6(Verein, 1)` | Verein +0xA6 = 4, Tageszähler < 42, Zufall 1 von 15 | `movsx edx,word ptr [ecx]` |

- `0x005F3BAF` und `0x006024FD` → `0x00602594` sind die Nummern 3 und 4 des Verteilers „Verein und Manager“
  `0x005F0133` (Gewicht je 250 von 10000). `0x006A7A7D` wird aus `0x00772624` (in `0x00772416`, Aufrufer
  `0x0064FEB1`, tägliche Vereinsroutine) gerufen.
- Nicht betroffen: `0x0060435C` (Schleife ohne Benutzung des Ergebnisses), alle übrigen Aufrufe prüfen auf 0.
- Häufigkeit (gerechnet 26.11.2026): „Verein und Manager“ läuft an den Ereignistagen, an denen das tägliche Ereignis
  nichts ausgelöst hat (rund 180–230 je Saison und Manager); Nr. 3 und Nr. 4 je 250 von 10000, also 4,5–5,8 Züge je
  Saison. Malaria ist Los 6 der Nr. 3 (2 von 69), 321 Los 29 und 366 Los 56 der Nr. 4 (2 bzw. 5 von 310; Sprungtabellen
  `0x005F48C4` / `0x0060A703`). Fall 0x3D: Verein +0xA6 zählt die Trainingslager der letzten Monate (`0x007725E9` +1,
  monatlich −1), der Fall braucht das vierte. Spielernummern über 17000: 7 von 7653 Kaderplätzen der Managervereine.
  Abwesend beim Speichern (Rückkehrdatum Satz 0x1C4/0x1C6 nach dem Datum in Block 1 +0x56/+0x58, Lage aus den
  Speicheradressen abgeleitet): 4,4 % der Kaderplätze, in 22 von 97 Spielständen. Ergebnis je Manager: Absturz bei 321
  etwa einmal in 600–800 Saisons, bei 366 einmal in 300–500 (bei EM/WM öfter), Malaria und 0x3D praktisch nie.
- Kandidaten (26.11.2026): `spieler-pruefen-244`, `-321`, `-366`, `-termin` in `tools/a3patch.py`; Testfassung
  `build/kandidat-a2g/anstoss3.exe` (1.47 mit Berechnung + alle sechs Kandidaten K51–K56), mit dumpbin gegengelesen.
- Machbarkeit: je Stelle an Ort und Stelle, ohne neuen Platz. Die Folge „Ergebnis speichern, wieder laden“ des
  Compilers lässt Raum für `test eax,eax` und einen kurzen Sprung auf einen vorhandenen Ausgang: `0x00603744` →
  `0x00603757` (Ereignis fällt aus), `0x006A7BC1` → `0x006A7BD9` ([ebp-14h] wird danach nicht mehr gelesen),
  `0x005F3E80` → `0x005F3E6A`, `0x00604EB2` → nächster Versuch (nach 5 Versuchen endet die Schleife bei `0x00604EE8`
  ohne Benutzung). Wirkung: Das Ereignis fällt aus statt abzustürzen.

## 2. Zeitgeber nach 49,7 Tagen Windows-Laufzeit (G)
Der A2G-Fehler (vorzeichenbehafteter Vergleich, Einfrieren nach 24 Tagen) kommt in A3 nicht vor: Die Wartezeiten mit
`timeGetTime` (IAT `0x0080D7A0`) rechnen „jetzt − Start“ ohne Vorzeichen (z. B. `0x0040ACC2`). Zwei Stellen rechnen
„jetzt ≥ letzter Wert + n“ und hängen, wenn der Zähler überläuft, während das Spiel läuft:
- `0x00432727` = WM_MOUSEMOVE-Handler (MFC-Nachrichtentabelle `0x0080DE38`): Prüfung `0x0043275C`–`0x00432769`
  (25 ms), einziger Schreiber `0x00432818`. Die Überlauf-Behandlung bei `0x00432809` wird hinter der ersten Prüfung nie
  erreicht. Danach werden Mausbewegungen nicht mehr an `0x007B1879` weitergegeben, bis das Spiel neu startet. Was man
  dabei sieht: V.
- `0x007BAC97` in `0x007BA408`: Animationszähler (Feld `0x01C989B0`), 160 ms, Schreiber `0x007BACC1`, Rücksetzen
  `0x007C12A2`. Danach stehen diese Animationen.
- Machbarkeit: je 18 Bytes an Ort und Stelle (`mov eax,[jetzt]; sub eax,[letzter]; cmp eax,n; jb weg`). Relevanz sehr
  gering (Spiel muss genau beim Überlauf laufen; der Schnellstart von Windows setzt die Laufzeit nicht zurück).

## 3. Verhandlungssperre (G, Wirkung in den Spielständen nie eingetreten)
- Prüfung `0x005A5D3F`: Byte Verein +0xE04 + Index ≥ 3 → Rückgabe 14 → Text 3136 „… unter keinen Umständen
  freigeben“ (Meldungsroutine `0x005A4E48`).
- Erhöhung `0x00768D2B`–`0x00768D3D` (in `0x00768638`, Verhandlungstermin aus der Warteschlange `0x01C54000`):
  Verkäuferverein +0xE04 + Managernummer (Byte Verein +0x8B des Interessenten; nur ≠ 0).
- Monatsroutine `0x00784F66` (alle Vereine, bei jedem Monatswechsel über `0x007853A7`) halbiert fest +0xE01 bis
  +0xE04 (`0x00785187`–`0x007851D1`). Die Zähler liegen aber bei +0xE05 bis +0xE08 (Vereinssatz 0x378, Spielstand
  0x358; Aufbau `0x0063C193`, Rückschreiben `0x0063D52E`) und werden nie abgebaut. +0xE01 bis +0xE04 (Satz 0x344) ist
  ein eigenes Merkerfeld je Manager (Bit 0x40 gesetzt bei `0x00669B20` / `0x0066A8E5`, geprüft bei `0x0074F6DF` /
  `0x0074F999`); das Halbieren lässt es nach sieben Monaten auslaufen und wirkt dort gewollt.
- Daten: In allen 97 Spielständen ist jeder Zähler 0 (Merkerfeld dagegen häufig gesetzt). Vereine der Manager:
  Satz 0x88/0x89 = 1 bzw. 2. Die Sperre ist in den Spielen des Nutzers nie eingetreten. V: Menschliche Manager kommen in
  die Liste dieses Verhandlungswegs nur über Typ 4 (`0x00681AE6`), der nicht zählt.
- Einschätzung: nicht korrigieren, solange es nicht auftritt (zusätzlicher Code für vier Bytes nötig, ohne Wirkung in
  der Praxis).

## 4. Interviews (A2G-Fehler nicht vorhanden; zwei Wirkungsarten unfertig) (G)
- Die Antwortknöpfe schreiben 0/1/2 nach `0x00B62280` (`0x004CE844`, `0x004CE8A6`, `0x004CE908`); die Auswertung
  `0x0065FF9E` liest `[0x00B62270 + 0x10]` (`0x006603E7`), also dieselbe Stelle.
- Datei `texte\Interv.saq`: int32 Anzahl (568), Datensätze mit int32 Länge, Wirkungen ab +0x24 (je Antwort zwei Paare
  Art/Wert, int16), Texte ab +0x5C (2 Fragen, 4 Antworten). Auswertung über die Sprungtabelle `0x0066078C` (Arten
  1–17); Arten 18–34 wirken auf Spieler (Motivation `0x007007A1`, Rollen in `[this+0x467C + Art×2]`).
- Arten 12, 14 und 15 springen ans Ende, ohne Code: 14 steht bei Beleidigungen von Schiedsrichter und Verband (−1 bis
  −10, +3 bei „Doping? Nein“), 15 ist eine Geldstrafe (20 000; 100 000 steht als 16-Bit-Zahl übergelaufen als −31 072
  in den Daten). Zusammen 62 Vorkommen. Arten 35 und 36 (6×) liegen außerhalb der Prüfung ≤ 0x22. Von den Rollen
  werden nur Art 20 und 30 belegt (`0x0065F9BF`, `0x0065F9D0`).
- Einschätzung: unfertig, nach der Vorgabe des Nutzers nicht freischalten.

## 5. Ansprachen vor dem Spiel (kein Abzug wie A2G; Prozente nie angewendet) (G)
Nachgelesen 27.–29.11.2026; der erste Stand dieses Abschnitts („Wirkung bei passender Ansprache“) war unvollständig.
- **Ablauf:** Die Ansprache ist Auftrag 0xC5 (Verteiler `0x006AA226`, Fall `0x006AA70D` → `0x00654845`). Er wird in
  der Spielroutine `0x006EF296` je Managerverein eingereiht (`0x006F01EB` / `0x006F0224`), nachdem für alle Partien
  das Anpfiff-Setup `0x006F6FC7` gelaufen ist, und vor der Simulation abgearbeitet (`0x006F025C`). Die Partien des
  Tages werden vorher neu und genullt angelegt (`0x0062A325`, memset 0x2DF00; im Spieltag `0x006DAA33` und `0x006DAA78`).
- **Dialog:** Klasse mit Vtabelle `0x0081E944` (Konstruktor `0x005132E9`, Aufrufer `0x006548D3` Verein und
  `0x00654B64` Nationalteam). Felder: +0x17E4 eigener Verein (+0x11E2 gewählte Ansprache), +0x17E8 Gegner,
  +0x17EC eigener Mannschaftsblock der Partie (Partie `0x01BAF714` + Nr × 0x498, Heim +0x5C, Gast +0x250, je 0x1F4),
  +0x17F0 Block des Gegners, +0x17F8 Heim = 1.
- **Bewertung** `0x005141C9`: zu viele Ansprachen (Zähler Verein +0x11EE + Nr × 2, ab `0x00514257`) → Text aus
  `0x00885270`, unpassend → `0x00885280`, zu geringe Motivationsfähigkeit → `0x008852A0`, sonst `0x00885290`. Nur bei
  passend und nicht zu viele (`0x00515B1B`): Block +0xF8 = 1, +0xF9 = Nummer, **Faktor +0x1C = 100**. Ansprache 46
  („Wir werden heute offensiv spielen.“, `Ereignis.saq` 2048) setzt in ihrer Prüfung Verein +0xA8 = 5 (`0x005157CB`,
  Spielweise; das Setup kopiert +0xA8 nach Block +0x30, `0x006F7BD9`). Einen Abzug für eine unpassende Ansprache gibt
  es nicht; das Handbuch (S. 36) deutet ihn an. Ein Abzug wäre neues Verhalten.
- **Was wirkt:** Das Setup setzt den Faktor auf 100 und senkt ihn bei deutlicher Überlegenheit zufällig auf 70/90/98 %
  (Unterschätzung, `0x006F7410`–`0x006F7648`; Balancing 0.4 ändert diese Werte). Die passende Ansprache setzt ihn
  danach wieder auf 100. Die Stärkeberechnung `0x006F4744` (Aufrufer `0x006F2D4F`, während der Partie oft) rechnet
  jedes Mal aus den Rohwerten Block +0x00…+0x0C die Ergebniswerte Block +0x0E…+0x16 neu (Abwehr +0x10, Angriff
  +0x16; berichtigt 30.11.2026, vorher stand hier „Rohwerte +0x0E…+0x16“). Die Chancenroutine `0x006F562B` liest
  diese Ergebniswerte; die Reaktion des Computertrainers `0x0041321D` (Vergleich der Stärkesummen `0x00414F4E`) läuft
  im ausführlichen Rechenweg vor dem K57-Einsprung `0x006F51A1` und sieht die Prozente der Ansprache deshalb nicht.
- **Was nie wirkt:** Tabelle `0x00884C90` (54 × 24 Byte: +8 Text, +0x0C Prozent Abwehr, +0x0D Prozent Angriff,
  +0x0E Wert für Block +0x31 oder 99, +0x10 Merker; Text mit Bit 31 aus `Ereignis.saq`). Die Prozente liest nur
  `0x00515C3A` (Block +0x10 / +0x16 × (100 + p) / 100, Bedingung Spielstand bei Merker Bit 0, Block +0x31); die Funktion
  hat **keinen Aufrufer** (kein Aufruf, kein Zeiger). Ebenso ohne Aufrufer: `0x00515D28` (Wirkung über den Manager,
  setzt danach +0x11E2 = 0). Block +0xF8 / +0xF9 liest sonst niemand.
- Werte: meist +3 bis +5 % auf beides, bis +15 %; „Tore, Tore, Tore“ −10 / +10, „Unentschieden genügt“ +10 / −10 (nur
  wenn nicht im Rückstand; Partie +0x0E / +0x10 = Tore Heim / Gast, abgeleitet aus der Anzeige `0x004C03F6`, V), „gelbe Karten vermeiden“ −5 / −5 und Block +0x31 = 4. Block +0x31 = Verein +0xAA
  (Taktikfenster, `0x006F7BF7`).
- Balancing 0.4 schaltet das Abnutzen „zu viele Ansprachen“ ab (`0x0051426E`, `0x0051428C`).
- Korrektur: K57 in `docs/korrekturliste-meldungen.md` (Kandidat `ansprache-wirkung`).

## 6. Manager-Ereignisse aus der falschen Tabelle (nicht vorhanden) (G)
Alle 72 Auslosungen sind in `analyse/meldungen/gewichte.txt` erfasst. „Verein und Manager“ `0x005F0133` erreicht alle
16 Nummern. Nicht erreichte Fälle gibt es nur in runden Nummernblöcken (`0x005FEDB0`, siehe `befund-meldungen.md` 6.16
und 6.17) und als Einzelfälle. `0x00615225` wählt seine Tabelle nach dem Land (Verein +0x104: 0x0E, 0x10, 0x14, 0x1C,
0x3F, sonst); zusammen decken die sechs Tabellen die Fälle ab. Im Datenbereich `0x0088D000`–`0x00891400` liegt keine
unbenutzte Lostabelle.

## 7. Schiedsrichter (A2G-Fehler nicht vorhanden; Nebenfund) (G)
- Schiedsrichter: `0x019F4ED8 + Nr × 0x34`, Nr 1–240; lesen `0x0063161E` (Puffer +7 = Satz +0x27 = Verein, dem er
  grollt), schreiben `0x006316F7`. Gesetzt im Interview (Art 8, `0x006605A3`) und im Ereignis `0x005F6072`, jeweils
  mit Verein +0x103. Spiel: `0x006EF867` übernimmt den Wert nach Spiel +0x458; `0x006F6525` / `0x006F66DB`
  vergleichen Verein +0x103 damit (−10). Gleiches Feld, kein Versatz wie in A2G.
- **Nebenfund:** Dialog „Schiedsrichter ablehnen“ `0x0053CBDF`. Die Liste trägt als Wert die volle Nummer
  (Ordnungszahl des Landes × 40 + i, `0x0053CAA5`). Beim Bestätigen liest `0x0053CC7C` den Schiedsrichter aber mit
  `Byte[0x00AE5C97 + Land] + Listenwert` (`0x0053CC6D`–`0x0053CC7B`, `03 D0` = add edx,eax), also um die Ordnungszahl
  verschoben. Betroffen ist nur der Name in den Schlagzeilen 1750/1751; gespeichert wird die richtige Nummer
  (`0x0069D83B`). Bei Ordnungszahl 0 kein Fehler (V: Deutschland = 0). Ab Nummer 241 liest `0x0063161E` nichts und der
  Puffer bleibt ungefüllt. Korrektur: `0x0053CC79` `03 D0` → `8B D0` (2 Bytes).

## 8. Weitere Punkte (G)
- **Kadergröße:** Zeigerfeld Verein +0xB50 bis +0xBEF (40 Plätze), Satz 0x1D2 (40 × int16). `0x0070DF0B` („in den
  Kader“) prüft keine Grenze; die Oberfläche prüft 35 (`cmp …,23h`, z. B. `0x004D8782`); neun Aufrufer ohne Prüfung.
  In 97 Spielständen hat kein Verein mehr als 35 Spieler.
- **Kontostand:** Grundwert int64 (Finanzblock +0), Gewinn und Vermögen mit 64 Bit (`0x0061FC81`, `0x00621EAC`,
  `0x0061FD97`); die Monatsroutine kappt +0x2C8 bei 0x7FFFFFFF (`0x00784FF0`).
- **Festplatte:** `0x006ED408` rechnet den freien Platz mit 64 Bit (`_allmul` `0x007E1200`, `_alldiv` `0x007E1240`).
- **Videos:** Das Programm spielt nur `.sks` über `VTO.dll`; die fünf Indeo-Dateien (EM, WM, FINALE, INTRO_2, EXTRO)
  werden nirgends geladen.
- **Ton:** `SSFX.dll` öffnet waveOut mit WAVE_MAPPER (`0x10006230`); der DirectSound-Rückruf `0x10004770` nimmt nur
  das Gerät mit dem eingestellten Namen (`0x100590B4`), sonst das Standardgerät. Disassembly `analyse/SSFX.disasm.txt`.
- **Kopierschutz:** Die Dialoge mit den Texten 3240/3241 (`0x0065476B`, `0x006547D8`) haben keinen Aufrufer, keinen
  Zeiger und keinen versteckten Sprung.
