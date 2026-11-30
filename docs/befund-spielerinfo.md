# Befund Spielerinfo (30.11.2026)

Auftrag des Nutzers: die vier Seiten der Spielerinfo (Aktuell, Saison, Historisch, Privat) auf falsche oder irreführende
Zahlen prüfen, vor allem dort, wo zusammengerechnet wird. Testfall: Jordan Sciberras (Borussia M'gladbach) in
`Karriere83`, vier Bildschirmfotos des Nutzers vom selben Stand (nur im Gespräch, nicht als Datei). Nichts gepatcht.
Arbeitsnotizen: `analyse/spielerinfo-notizen.md` (lokal). G = am Code und an den Daten belegt, V = vermutet.

## 1. Ergebnis
| Punkt | Ergebnis |
|---|---|
| Balken „Karten“ der Seite Saison | **Fehler (G):** zeigt ohne Karte die Vorlagen des Spiels (Abschnitt 4) |
| Einsätze Pokal 66, im Satz ein Zähler mit 65 | kein Fehler: Summe aus fünf Zählern (Abschnitt 5) |
| Station „(J)“ mit 15 Toren und 0 Einsätzen | kein Fehler: ausgeloste Jugendtore (Abschnitt 6) |
| Form 18 auf „Aktuell“, letzter Wert im Formverlauf 17 | kein Fehler: „Aktuell“ wird frisch berechnet (Abschnitt 7) |
| Verdienst bisher | stimmt, gespeicherter Wert (Abschnitt 7) |
| Marktwert | berechnet von `0x00708836`, Formel nicht gelesen (kommt im Nachgang, wenn der Nutzer es will) |
| alle übrigen Zahlen der vier Seiten | stimmen mit dem Satz überein bzw. gehen rechnerisch auf (Abschnitt 3) |

Irreführend aus Sicht des Nutzers (kein Programmfehler): „Einsätze“ der Seite Saison und die Spalten Einsätze/Tore der
Tabelle „Bisherige Vereine“ zählen nur Ligaspiele. Wünsche dazu in Abschnitt 8.

## 2. Speicheraufbau (G)
- Statischer Spielersatz im Speicher: 852 Byte je Spieler ab `0x00C02550`; **Speicher-Offset = Spielstand-Offset + 0x20**.
- Das Laufzeitobjekt „Spieler“ füllt `0x00636638` aus dem statischen Satz. Für die Spielerinfo wichtig
  (Laufzeit ← Spielstand): +0x32/+0x33/+0x34 Gelb/Rot/Gelb-Rot Liga ← 0x20C/0x20D/0x20E; +0x37 Gelb Pokal ← 0x211;
  +0x39 Gelb Europapokal ← 0x215; +0x3E/+0x3F/+0x40 Saisontore Liga/Pokal/Europapokal ← 0x21C/0x21D/0x21E;
  +0x47 Eigentore ← 0x226; +0x48 Vorlagen ← 0x227; +0x4A/+0x4B Tore/Vorlagen des letzten Spiels ← 0x229/0x22A;
  +0x54 Liga-Einsätze der Saison ← 0x233; +0x55/+0x56 Ein-/Auswechslungen ← 0x234/0x235; +0x59 Pokal-Einsätze der
  Saison ← 0x23E; +0x5A…+0x5E Pokal-Einsätze gesamt je Pokalart ← 0x23F…0x243; +0x5F und +0x60 Europapokal-Einsätze
  ← 0x244/0x245; +0x61 Länderspiele ← 0x246; +0x63 Elf des Tages (Saison) ← 0x248.
- Nur im statischen Satz: Stationen ab 0x00, je 20 Byte: von (Datum), bis (Datum), Ablöse (int32, Tausend), Tore
  (int16, +0x0C), Einsätze (int16, +0x0E), Land, Verein, Byte +0x12, Byte +0x13 = Stärke (Bit 0x40 bei der
  Jugendstation, V). Anzahl Stationen 0x1F2. Tore je Liga 0x170 + 2 × Liga, Einsätze je Liga 0x180 + 2 × Liga (8 Ligen:
  1.–4. Liga, England, Frankreich, Italien, Spanien). Tore Pokal gesamt 0x21F, Tore Europapokal gesamt 0x220.
  Verdienst bisher 0x198 (int32, DM). Jugendtore der Saison 0x332 (V für „Saison“).

## 3. Abgleich Sciberras (G)
Im Satz gefunden wie angezeigt: Stärke 12; Festgehalt 4500, Auflaufprämie 600, Torprämie 1000 (Einheiten des Spiels),
Vertragsende 2048; Motivation 108 mit den Teilwerten 106/102/100…; Saison: Tore 12, Pokaltore 0, Europapokaltore 3,
Vorlagen 1, Einsätze 24, Elf des Tages 5; Historisch: 1. Liga 12/24, Italien 99/262, Europapokal 24/92, Tore Pokal 56,
Länderspiele 80/51, Meisterschaften 4, Champions League 1, Torschützenkönig 2, Elf des Tages 32, Elf des Jahres 3,
Rote Karten 2, Europameister 1; Stationen: Daten, Ablöse 48 000, Stärke 5/6/12, Mailand 99/262, Gladbach 12/24.
Nachgerechnet: Formschnitt 17,0 (26 Wochenwerte ab 0x2B1, Summe 442), beste 19, schlechteste 16; Notenschnitt 2,83
aus 24 Noten (angezeigt 2,8); Balken Tore 1+1+1+2+1+2+4 = 12; 24 Einsätze, davon 7 ausgewechselt.
Die Stationen zählen nur Liga: Mailand = Zeile „Italien“, Gladbach = Zeile „1. Liga“.

## 4. Fehler: Balken „Karten“ (G)
- Je Ligaspiel schreibt `0x006FF2F7(Index = Partie +0x45E)` zwei Bytes: Spielstand 0x2CB + Index = (Tore des Spiels
  << 4) | Vorlagen des Spiels (Laufzeit +0x4A / +0x4B; +0x4B wird zusammen mit dem Vorlagenzähler +0x48 erhöht,
  `0x00740E1D` ff.) und 0x2F9 + Index = Einsatz (Bits 6–7) | Note × 2 (Bits 2–5) | Karte (Bits 0–1).
- Die Zeichenroutine der Seite Saison (in `0x00560D30`) nimmt für den Balken „Tore“ das obere Halbbyte
  (`0x00561E34`) und lädt für „Karten“ das **untere Halbbyte** als Höhe (`0x00561EEA`). Nur wenn die Kartenbits 1, 2
  oder 3 sind, setzt sie Höhe 2 und die Kartenfarbe (`0x00561F4F` ff.). Ohne Karte bleibt die Vorlagenzahl als Höhe
  stehen, gezeichnet in der zuletzt gesetzten Farbe des Einsatzbalkens.
- Sciberras: eine Vorlage im 2. Ligaspiel, keine Karte in der Liga (alle Kartenbits 0, Zähler Gelb Liga 0); die eine
  Gelbe Karte steht richtig beim Europapokal (0x215 = 1). Der Balken zeigt trotzdem einen Block im 2. Spiel.
- Korrektur (nicht gebaut): ohne Karte Höhe 0.
- Die Felder der Tabelle „Karten, Sperren, Verletzungen“ lesen +0x32 / +0x37 / +0x39 (Gelb M/P/EP, `0x005611B4` ff.)
  und sind richtig. Buchung: Liga `0x00744BCE`, Pokal `0x00744DE9`, Europapokal `0x00745049`.

## 5. Einsätze und Tore je Wettbewerb (G)
- Nach einem Ligaspiel `0x00744496`: +0x54 + 1; `0x00704C20(Liga, 1)` erhöht die Einsätze je Liga und die Einsätze
  der letzten Station. Ligatore je Liga und Stationstore: `0x00704B2A` (Aufrufer `0x00741D1F`).
- Nach einem Pokalspiel `0x00744A69`: +0x59 + 1 und +0x5A[Pokalart] + 1 (Art = Byte `0x00AE5C97` + Land).
  Die Seite Historisch zeigt als „Einsätze Pokal“ die Summe der fünf Zähler (`0x00704D7B`); Sciberras 1+0+0+65+0 = 66.
- Nach einem Europapokalspiel `0x00745049`: +0x5F + 1 und +0x60 + 1. Angezeigt wird +0x60 (`0x00704EA7`).
- Pokaltor `0x00704D10`, Europapokaltor `0x00704E51` (Buchung der Tore `0x00740AAD`): Saison- und Gesamtzähler, keine
  Station.
- **Berichtigt 30.11.2026 (Abschnitt 11):** +0x54 und +0x59 löscht `0x007762CC`, nicht `0x0070665A`.
- Der Saisonwechsel `0x0070665A` löscht +0x54 und +0x59, aber weder +0x5F noch +0x60. Für Europapokal-Einsätze gibt
  es also keinen Saisonzähler; in `Karriere83` sind 0x244 und 0x245 bei allen 16 294 Spielern gleich.
- Tore und Einsätze der Stationen liest nur die Liste der Spielerinfo (`0x0055C4C7`, `0x0055C815` ff.); geprüft an
  allen 29 Stellen des Programms, die Stationssätze adressieren. Ganze Sätze kopiert `0x00722752`.

## 6. Jugendtore (G für den Ablauf, V für „Jugendspiel“)
`0x0066FDB8` lost je Durchgang ein Tor aus (Zufall aus 1000 gegen einen Schwellwert) und danach den Schützen (Zufall aus
100 gegen Gewichte je Spieler). Der Schütze bekommt über `0x00706C77` Spielstand 0x332 + 1 und ein Stationstor
(`0x0070432D`). Einsätze werden dabei nicht gezählt, die Tore gehen in keine Ligazeile ein.

## 7. Berechnete und gespeicherte Werte (G)
- **Verdienst bisher** (Feld 4837): `0x00706290` liest Spielstand 0x198; Sciberras 38 207 653 DM → „38.20 Mio“. Erhöht
  nur über `0x007062AD` (16 Aufrufer: Gehalt, Prämien, Handgeld …), jeweils mit dem Betrag, der beim Verein gebucht
  wird; Zurücksetzen `0x007062E1`.
- **Form** auf „Aktuell“: `0x006FF037`: m = (Kondition `0x00457E00` + Frische `0x006FF649`) / 2, begrenzt auf 20…80;
  Form = ((m − 20) / 3 + Byte Spielstand 0x333) / 2. Sciberras: (62 + 82) / 2 = 72 → 17; (17 + 20) / 2 = 18.
  Frische = (0x1B0 + 0x1B2 + 0x1B4) / 100 = 82. Aus 0x1AE / 100 ergäbe sich Kondition 67, angezeigt ist 62; den Abzug
  in `0x00457E00` habe ich nicht gelesen (V: Übergewicht, Raucher). Der Formverlauf speichert Wochenwerte.
- **Profijahre** `0x007043F1`: laufendes Jahr (`0x00B5CBCA`) + 1 − Startjahr der ersten Station, die keine Jugendstation ist.
- **Marktwert** (Feld 4843): `0x00708836`, nicht gespeichert, Formel nicht gelesen.

## 8. Wünsche des Nutzers (30.11.2026) – nichts gebaut, jeder Punkt braucht Plan und Einzelfreigabe
Eigener Eintrag im Installer „Spielerinfo-Optimierungen“ (Nutzer); der Kartenbalken ist dagegen ein Fehler.
| Wunsch | Machbarkeit |
|---|---|
| Saison-„Einsätze“ über alle Wettbewerbe | Liga +0x54 und Pokal +0x59 vorhanden; Europapokal: einen der zwei gleichen Zähler (+0x5F) zum Saisonwechsel löschen, dann stimmt die Summe ab der nächsten Saison |
| Stationen mit allen Spielen und Toren | an vier Stellen mitzählen (Pokal- und Europapokal-Einsatz, Pokal- und Europapokaltor); wirkt nur ab dem Patch, alte Stationen bleiben Ligazahlen; Summe der Stationen passt dann nicht mehr zu den Ligazeilen |
| zusätzliche Zeile | Dialogdatei `deb\MeineDialoge.rch`: je Steuerelement ein Eintrag variabler Länge mit x, y, Breite, Höhe, Text, Kennung, Name (Feld „Einsätze“: Name bei Datei-Offset 0x77F3C, x 212, y 186, Breite 33, Höhe 13, Kennung 0x12FE). Weg 1: Einträge einfügen (Datei wird länger; Lader des Dialogteils nicht gelesen). Weg 2: vorhandenes Feld verbreitern und z. B. „25 (Liga 24)“ schreiben (ohne Längenänderung) |

## 9. Auf- und Abwertungen: welche Einsätze zählen (30.11.2026, Frage des Nutzers; G, nichts gepatcht)
Meldung des Nutzers: Spieler mit genug Pokalspielen werden wegen zu wenig Einsatz abgewertet, es zählten nur Ligaspiele.
- Rechenroutine: `0x0040FA91(Verein, Arg2)` (einziger Aufrufer `0x0040FA68`). Sie legt je Verein einen Block von 2536
  Byte in der Liste `0x008E2CB4` an (Anzahl `0x008E2CB0`; je Spieler 72 Byte ab +0x10: Maske der Gründe +0x24, Punkte
  je Grund +0x2C + 2 × Grund). Gründe = Texte 0x756 + n (Tabelle `0x0087F548`): 0 einsatzbedingt, 1 Anzahl Tore, 2 Form,
  3 Alter/Talent, 4 lange verletzt, 5 keine Spielpraxis, 6 Abwehrbonus, 7 Sturmbonus, 8 nimmt Beruf ernst,
  9 Sternstunde, 10 Dusel/Pech. Anzeige: Dialog `0x00479873` / Liste `0x00479AFE`.
- **Aufwertung „einsatzbedingt“** (Bit 0, Stärke 1–6, `0x0040FF1C`–`0x004102B8`): zählt Laufzeit +0x54 + +0x5F + +0x59,
  also Liga + Europapokal + Pokal, gegen Schwellen aus der Tabelle `0x00876E40` (12 Byte je Zeile, Zeile nach
  `[ebp-3Eh]`; erste Zeile 3, 1, 5, 2, 8, 4, 11, 5, 0, 25, 0, 31). **Fehler:** +0x5F wird hier als Saisonwert benutzt,
  aber beim Saisonwechsel nie gelöscht (Abschnitt 5) – gezählt werden die Europapokal-Einsätze der ganzen Laufbahn.
- **Abwertung „keine Spielpraxis“** (Bit 5, −1; `0x00410405`–`0x00410553`; nur wenn Verein +0x8B ≠ 0, Arg2 = 0 und
  Alter ≥ 20):
  - Stärke unter 11 und keine einsatzbedingte Aufwertung: Abwertung, wenn Liga (+0x54) + Pokal (+0x59) = 0
    (Torhüter nur in der Hälfte der Fälle); sonst Abwertung, wenn alle Liga-Einsätze Einwechslungen waren
    (+0x54 = +0x55) und es weniger als 5 sind (Torhüter in 1 von 5 Fällen). **Europapokal zählt nicht.**
  - Stärke ab 11: Abwertung, wenn die Liga-Einsätze (+0x54) kleiner sind als ein Drittel von `0x00692997(Verein)`
    (Zahl der Spieltage der Liga, Abschnitt 10; berichtigt 30.11.2026, vorher „nicht gelesen“); Torhüter in
    1 von 5 Fällen. **Pokal und Europapokal zählen nicht** – das ist der vom Nutzer beschriebene Fall.
- Einordnung: Die Aufwertung rechnet mit allen drei Wettbewerben, die Abwertung mit weniger. Ob das Absicht war, lässt
  sich am Code nicht entscheiden; der Nutzer wertet es als Fehler. Möglicher Umbau (nicht gebaut): in den drei
  Vergleichen der Abwertung Liga + Pokal + Europapokal der Saison zählen; dafür braucht +0x5F das Löschen zum
  Saisonwechsel (derselbe Schritt wie für die Saison-Einsätze der Spielerinfo, Abschnitt 8). Zu klären vor dem Plan:
  Wirkung des gelöschten +0x5F auf die Aufwertung (heute durch den Laufbahnwert begünstigt), Bedeutung von
  `[ebp-3Eh]` und von `0x00692997`, übrige Gründe der Routine (nicht gelesen).
- Vorgabe des Nutzers für das Feld der Seite Saison: vorhandenes Feld verbreitern, Anzeige „30 (Liga 23)“.

## 10. Auf- und Abwertungen vollständig (30.11.2026, Auftrag des Nutzers: „alles prüfen“; G, nichts gepatcht)
Routine `0x0040FA91(Verein, Art)`, ganz gelesen. Aufruf über `0x0040F99C(Art)` aus dem Saisonablauf `0x006DA3A9`:
**Art 1** einmal je Saison bei Zähler `0x00B5CBD2` = 56 (`0x006DAC94` / `0x006DB1B7`; V: Winterpause) und **Art 0** im
Saisonabschluss (`0x006DB2D2`, neben der Fortschreibung „Beste Mannschaft“). Also zwei Bewertungen je Saison.
Nur Ligen mit Index unter 10 (Verein +0x105).

**Vorbereitung**
- N = `0x00692997(Verein)` = Spieltage der Liga (aus dem Liga-Objekt, sonst 34 bzw. 18); Tabellenzeile z = (N − 22) / 4
  (34 → 3, 38 → 4, 30 → 2).
- Höchststärke: 13, in Liga-Index 1 höchstens 9, darunter 7; dazu das Talent (Laufzeit +8, Tabelle `0x00876E94`:
  Talent 0…4 → 12, 11, 10, 9, 8) und `0x006FF4C0`. Die Höchststärke begrenzt nur Aufwertungen, sie erzwingt keine
  Abwertung. Stärke 13 gibt es nur über „Sternstunde“ (Stärke 12, D-Form über einer Schwelle, 1 von 500).
- D-Form = `0x006FF257` = Summe (Spielstand 0x1C0) × 10 / Anzahl (0x25B); 100 entspricht Form 10,0.
- Summe aller Punkte je Bewertung auf −2…+2 begrenzt, Stärke mindestens 1; geschrieben über `0x00704F34`.

**Gründe (Aufwertung = Maske `[ebp-1Eh]`, Abwertung = Maske `[ebp-36h]`)**
| Grund | Wann | Regel |
|---|---|---|
| einsatzbedingt +1 (Bit 0) | nur Art 0, Verein +0x8B ≠ 0, Stärke 1–6 | Einsätze E = Liga +0x54 + Europapokal +0x5F + Pokal +0x59, „durchgespielt“ D = +0x54 − +0x55 − +0x56 (nur Liga). Stärke 1: Liga + Einwechslungen/2 > 3, oder (Alter < 30) E > T[z][0] und D > T[z][1]; Stärke 2: E + Einw./2 > 6, oder (< 30) E > T[2], D > T[3]; Stärke 3: E > 2N/3, oder (< 34) E > T[4] und D-artig > T[5]; Stärke 4–6: Paare T[6..11]; Stärke 6 nur unter 30. Tabelle `0x00876E40`, Zeile 3: 3, 1, 5, 2, 8, 4, 11, 5, 0, 25, 0, 31 |
| Anzahl Tore −1 (Bit 1) | nur Art 0, Alter < 34, Stärke < 13, Stürmer | Stärke × 9 / 10 > Tore (+0xC0 + Pokal +0x3F + Europapokal +0x40) + Vorlagen / 3 **und Liga-Einsätze > 6N/10** |
| Anzahl Tore +1 (Bit 1) | wie oben, kein Torwart | Tore (alle drei Wettbewerbe) > Tabelle `0x00876D86`[z][Stärke], oder +0x44 + +0x45 + +0x46 > zweite Spalte |
| keine Spielpraxis −1 (Bit 5) | nur Art 0, Alter ≥ 20 | Abschnitt 9: Stärke < 11: Liga + Pokal = 0, oder nur Einwechslungen und < 5 Liga-Einsätze; Stärke ≥ 11: **Liga-Einsätze < N/3** |
| Alter/Talent +1 (Bit 3) | beide Arten | Chance in %: unter 22 Jahren 40 (+ Managerwert `[ebp-20h]`, ab 20 nur die Hälfte), 22–25: 20, ab 26: 0. Talent 0: × 1,5 unter 25, × 1,25 bis 28; Talent 1: × 1,25 unter 25, ab Stärke 12 keine Chance; Talent 2: ab Stärke 10 keine; Talent 3: ab 9 keine; Talent 4: ab 8 keine |
| Alter −1 (Bit 11; bei Managervereinen ab 33 Jahren Bit 12, Text 0x109A) | **beide Arten** | Chance in %: 30–33 Jahre 20 (Torwart und Position 2: 10), 34–39: 30, ab 40: 50; Talent 3: × 1,25, Talent 4: × 1,5. **Unabhängig von Stärke, Einsätzen und Form** |
| Form +1 / −1 (Bit 2) | beide Arten | D-Form über 100: Chance (D-Form − 100) %; darunter Abwertung mit (100 − D-Form) % |
| Sturmbonus / Abwehrbonus +1 (Bit 7 / 6) | nur Art 0, wenn sonst nichts anfiel, **Liga-Einsätze ≥ N/2**, unter der Höchststärke | Mannschaftswerte Verein +0xCA / +0xCB je Spieltag über einer Schwelle, je 1 von 5 |
| nimmt Beruf ernst +1 (Bit 8) | beide Arten | Alter 25–29 und Stärke ≤ 2 |

**Zur Beobachtung des Nutzers („ab 30 wird ein 12er eigentlich immer auf 11 abgewertet, ab 35 auch“):** Das ist die
Alters-Regel. Sie läuft zweimal je Saison und trifft mit 20 % (30–33 Jahre) bzw. 30 % (34–39) und 50 % (ab 40) je
Bewertung, also rund 36 %, 51 % und 75 % je Saison; über die vier Jahre 30–33 zusammen rund 83 %. Sie fragt weder
Einsätze noch Leistung ab. Am Code ist das keine Fehlfunktion, sondern so angelegt; eine Änderung wäre eine Änderung
der Spielregel (Entscheidung des Nutzers).

**Wo nur Ligaspiele zählen (Vorgabe des Nutzers 30.11.2026: bei Auf- und Abwertungen sollen grundsätzlich alle
Pflichtspiele zählen):** „durchgespielt“ D der einsatzbedingten Aufwertung (+0x54 − +0x55 − +0x56; Ein- und
Auswechslungen werden nur in der Liga gezählt), erster Test bei Stärke 1, Liga-Schwelle der Tor-Abwertung (6N/10),
alle drei Vergleiche von „keine Spielpraxis“, Liga-Schwelle der Boni (N/2). Die Schwellen sind auf N Ligaspieltage
bezogen; zählen alle Pflichtspiele mit, werden sie leichter erreicht (Folge für den Plan).
**Fehler:** +0x5F wird als Saisonwert benutzt, aber nie gelöscht (Abschnitte 5 und 9).

**Entscheidungen des Nutzers (30.11.2026):** die gefundenen Fehler gelten als Korrekturen; alle Änderungen an den
Auf- und Abwertungen kommen als **eigener, abwählbarer Punkt** in den Installer. Nicht gelesen: `0x006FF4C0`
(zweite Höchststärke), `0x00677C5F` (Bedingung des Abwehrbonus), Schwellen `0x0080DCB4` / `0x0080DCB0` / `0x0080DCAC`,
Text 0x109A, Bedeutung von Verein +0x8B (V: menschlicher Manager) und der Zähler +0x44…+0x46.

**Umfang nach Abstimmung (Nutzer, 30.11.2026, ersetzt „alle Pflichtspiele überall“):** +0x5F zum Saisonwechsel
löschen; „keine Spielpraxis“ mit Liga + Pokal + Europapokal bei unveränderten Schwellen; Tor-Abwertung, Boni und
„durchgespielt“ bleiben. Die Alters-Abwertung bleibt. Einzelheiten und offene Fragen für den Plan in `HANDOFF.md`.

## 11. Klärungen vor den Patch-Plänen (30.11.2026, zweite Sitzung; G, nichts gepatcht)
- **Verein +0x8B = Nummer des menschlichen Managers.** Die Übernahme eines Vereins (`0x006FD390`) schreibt die
  Managernummer über `0x00409DF5` nach +0x8A und über `0x00409EED` nach +0x8B (dabei wird der Computertrainer +0x7E
  freigegeben); `0x0040A008` / `0x0040A07E` setzen beide auf 0. „Keine Spielpraxis“ (`0x00410424`) und die
  einsatzbedingte Aufwertung gelten also **nur für Vereine mit menschlichem Manager**. Von den 216 Lesestellen sind
  nur diese und `0x007765E8` gelesen.
- **Wer die Saisonzähler löscht (berichtigt Abschnitt 5):** `0x007762CC(Spieler)` löscht je Spieler alle Saisonwerte
  (+0x3E…+0x40, Karten, +0x42…+0x49, +0x54, +0x55, +0x56, +0x59, +0x62, +0x63 …), aufgerufen in der Kaderschleife von
  `0x0077655C(Land)` (`0x00776CAF`, alle Vereine des Landes, auch Computervereine) ← `0x0077650C` ← `0x0065E659` ←
  Saisonablauf **Fall 0** (`0x006DA54B`). Die Bewertung Art 0 läuft in **Fall 5** (`0x006DB2D2`), der danach den
  Zustand auf 0 setzt: **erst Bewertung, dann Löschen.** Die Winter-Bewertung (Art 1) liegt mitten in der Saison.
  `0x0070665A` (drei Aufrufer `0x006B46BA` ff., nicht gelesen) löscht Saisontore und Karten, aber keine Einsätze.
- **Zwei weitere Löschstellen mitten in der Saison:** `0x00706821` (+0x54, +0x55, +0x56, +0x59 und die Spieltagsfelder
  0x2CB / 0x2F9; über `0x00707BBF` zusammen mit dem Anlegen der neuen Station, acht Aufrufer = Vereinswechsel) und
  `0x0070DA5B` (+0x54, +0x59, Karten; in der Transferroutine `0x0070DB4B`, wenn kein alter Verein oder anderes Land).
  +0x5F wird an keiner der drei Stellen gelöscht.
- **Platz:** `0x007762CC` schreibt +0x62 und +0x63 doppelt (`0x0077637B` / `0x00776382` und `0x007763EE` /
  `0x007763F5`). Das zweite `mov byte ptr [edx+62h],0` (`C6 42 62 00` bei `0x007763EE`) kann +0x5F löschen: **ein
  Byte, Datei-Offset 0x3763F0, 62 → 5F.** `0x00706821` (11 × 7 Byte) und der Block „keine Spielpraxis“
  (`0x0041044B`–`0x00410552`, 264 Byte) sind so umständlich übersetzt, dass der Zusatz an Ort und Stelle Platz hat.
- **Vor dem Plan noch zu lesen:** die übrigen Leser von +0x5F (`0x005130B9`, `0x0057EA29`, `0x006073C2`, `0x00609828`,
  `0x00717DBA`, `0x00717F88`, `0x00718007`, `0x00718A98`; `0x00636C2C` / `0x00637676` sind Laden / Speichern) – ob es
  Spielerobjekte sind und ob sie den Laufbahnwert erwarten; Einsprünge von außen in den Spielpraxis-Block.

## 12. Zweites Lesepaket und Patch-Pläne (30.11.2026; G wo nicht anders vermerkt; nichts gepatcht, nichts freigegeben)
**Leser von +0x5F (alle Stellen des Programms):** Spielerobjekte sind nur: Bewertung `0x0040FA91` (acht Stellen),
`0x0051307D(Spieler, Wettbewerbsart)` (liefert die Einsätze der Saison je Wettbewerb: Europapokal-Arten → +0x5F, Pokal →
+0x59, Länderspiele → +0x61, sonst +0x54; mindestens zehn Aufrufer, nicht einzeln gelesen), zwei Ereignisse in
`0x00602594` (Fall 94 mit Frage 18: +0x54 + +0x59 + +0x5F ≥ 3; Fall 131: Summe ≤ 10), Laden / Speichern
(`0x00636C2C` / `0x00637676`) und das Nachspiel `0x00745069`. `0x00717DBA`, `0x00717F88`, `0x00718007`, `0x00718A98`
und `0x0057EA29` lesen andere Objekte. **Alle Spieler-Leser behandeln +0x5F als Saisonwert**; der Laufbahnwert ist
+0x60. Das Löschen ist damit an allen Stellen eine Korrektur.

**Plan 1 – Kartenbalken (optisch):** Der Block `0x00561EEA`–`0x00561F4E` berechnet aus dem unteren Halbbyte
(Vorlagen) eine Höhe; verwendet wird davon nur `[ebp-224h]` (Höhe), das bei einer Karte auf 2 gesetzt wird. Kein
Einsprung von außen in den Block. Datei-Offset 0x161EEA, 11 Byte: alt `8B 8D DF FD FF FF 81 E1 FF 00 00`, neu
`66 C7 85 DC FD FF FF 00 00 EB 5A` (`mov word ptr [ebp-224h],0` / `jmp 00561F4F`). Ohne Karte Höhe 0, es wird nichts
gezeichnet (`0x00562008`). `0x00561EF5`–`0x00561F4E` (90 Byte) sind danach unbenutzt.
**Freigegeben und eingetragen (Nutzer, 30.11.2026):** `kartenbalken` in `tools/a3patch.py`; nur statisch geprüft.

**Plan 3a – +0x5F löschen:** (i) Saisonwechsel: Datei-Offset 0x3763F0, `62` → `5F` (zweites, doppeltes Löschen von
+0x62 in `0x007762CC`). (ii) Vereinswechsel `0x00706821` und (iii) Auslandstransfer `0x0070DA5B`: an Ort und Stelle
kürzer schreiben und +0x5F mitlöschen (Bytes noch zu erzeugen). Wirkung: einsatzbedingte Aufwertung, Anzeigen über
`0x0051307D` und die zwei Ereignisse rechnen mit Saisonwerten. In alten Spielständen stimmt +0x5F erst nach dem
nächsten Saisonwechsel.

**Plan 3b – „keine Spielpraxis“:** Block `0x0041044B`–`0x00410552` (264 Byte, kein Einsprung von außen) an Ort und
Stelle neu schreiben; S = +0x54 + +0x59 + +0x5F ersetzt (1) `+0x54 + +0x59 = 0`, (2) `+0x54 = +0x55 und +0x54 < 5`
→ `S = +0x55 und S < 5`, (3) `+0x54 < N/3` → `S < N/3`. Zufall für Torhüter und Schwellen unverändert. Bytes noch zu
erzeugen.

**Plan 2b – Stationen:** `0x00704C20(Liga, n)` und `0x00704B2A(Liga, n)` überspringen bei Liga < 0 den Zähler je Liga
und erhöhen nur Einsätze bzw. Tore der letzten Station. Vier Stellen an Ort und Stelle kürzer schreiben und
`(−1, 1)` aufrufen: Pokal-Einsatz `0x00744B2D`–`0x00744B53` (39 Byte), Europapokal-Einsatz `0x00745066`–`0x00745081`
(28 Byte), Pokaltor `0x00704D10` (107 Byte), Europapokaltor `0x00704E51` (86 Byte). Bytes noch zu erzeugen.

**Plan 2a – Feld „Einsätze“:** `0x005610FE`–`0x00561119` (28 Byte) setzt Feld 0x12FE über `0x007B4F18(Kennung, Zahl)`.
Neu: Sprung in einen Zusatzblock (rund 73 Byte Code + 13 Byte Formattext „%d (Liga %d)“), der mit der
Formatroutine `[0x0080D5B8]` in den vorhandenen Puffer `[ebp-214h]` schreibt (wie `0x005610A8` für „%d/%d“) und den
Text über `0x007B4DB3(Kennung, Text)` setzt. Platz: die nach Plan 1 unbenutzten 90 Byte ab `0x00561EF5` in derselben
Routine (setzt Plan 1 voraus) oder eine tote Routine (noch zu suchen). `deb\MeineDialoge.rch`: Eintrag des Felds bei
Datei-Offset 0x77F19 (x, y, Breite, Höhe als int32: 212, 186, 33, 13; Kennzeichen 02 wie alle Zahlenfelder, V:
rechtsbündig – die rechten Kanten der Felder einer Spalte sind gleich). Beschriftung „Einsätze“ x 68, Breite 96;
rechts erst bei x 333 das Feld „Verletzung“. Vorschlag: x 212 → 166, Breite 33 → 79 (rechte Kante bleibt 245),
zwei int32 ohne Längenänderung. Im Spiel zu prüfen: Ausrichtung und Breite.

**Stand 30.11.2026 abends:** alle Pläne vom Nutzer einzeln freigegeben und in `tools/a3patch.py` eingetragen
(`kartenbalken`, `ep-saisonzaehler`, `spielpraxis-einsaetze`, `stationen-alle-spiele`, `einsaetze-anzeige`,
`einsaetze-feld`); Bytes und Listing: `python tools/asm_spielerinfo.py original/anstoss3.exe`. +0x5F wird nach
Entscheidung des Nutzers auch bei Vereinswechsel und Auslandstransfer gelöscht. Nur statisch geprüft.

## 13. Zusammenspiel mit „Balancing Patch“ 0.4 in der Routine der Auf- und Abwertungen (30.11.2026, G; nur gelesen)
Verglichen: `build/balancing-0.4/anstoss3.exe` gegen das Original im Bereich `0x0040F99C`–`0x00411200`. Zwei Änderungen:
- `0x0040FA68`: der einzige Aufruf von `0x0040FA91` geht auf `0x01CC59F9`. Diese Hülle ruft zuerst die
  **unveränderte Originalroutine** `0x0040FA91(Verein, Art)` auf und danach die eigene Routine `0x01CC561D(Verein, Art)`.
- `0x004107D6`: die Zufallsziehung der Aufwertung „Alter/Talent“ geht auf `0x01CC5A22`, das die Ziehung ausführt und
  das Ergebnis über `0x01CC54F7(Verein, Spieler, Art, Zufall, Zeiger auf die Chance)` verändert.
Folge: Der Block „keine Spielpraxis“ (`0x0041044B`) und die Löschstellen von +0x5F liegen in Code, den die Modifikation
unverändert ausführt; unsere Änderungen wirken dort wie ohne die Modifikation. In `0x01CC54F7`–`0x01CC59F8` (436
Befehle) kommt kein Zugriff auf die Einsatzzähler +0x54…+0x60 vor; am Ende wird die Stärke (Spieler +2) erhöht oder
gesenkt (`0x01CC5990`, `0x01CC59C4`) – eigene Auf- und Abwertungen der Modifikation nach denen des Spiels. Nicht
gelesen: die sieben Hilfsroutinen (`0x01CC3961`, `0x01CC3D4D`, `0x01CC46DB`, `0x01CC53CD`, `0x01CC5425`,
`0x01CC544A`, `0x01CC548A`) und die Regeln der Modifikation selbst. Im Spiel in dieser Kombination nicht geprüft.
