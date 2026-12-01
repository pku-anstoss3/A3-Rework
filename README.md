# A3-Rework – inoffizieller Fehler-Patch für ANSTOSS 3

Dieser Patch behebt Programmfehler in ANSTOSS 3 (Ascaron, 2000), Version 1.40 in der Ausgabe von GOG.
Er korrigiert Fehler: Stellen, an denen das Programm nachweislich nicht das tut, was es selbst vorsieht. Spielwerte,
Wahrscheinlichkeiten und das Balancing bleiben dabei unverändert. Was darüber hinausgeht, ist als eigenes Modul
abgetrennt und nicht vorausgewählt (siehe „Module“).

Das Projekt ist ein Fanprojekt und steht in keiner Verbindung zu den Rechteinhabern des Spiels. Es enthält keine
Dateien des Spiels und setzt eine gekaufte Fassung voraus.

## Stand

Aktuelle Version: **1.50** (85 Korrekturen an 120 Stellen der `anstoss3.exe`, dazu zwei Anpassungen der Dialogdatei,
20 Meldungstexte und eine optionale Anpassung der `ddraw.dll`). Das Installationsprogramm ist seit dieser Version
ein Launcher: Es zeigt die wählbaren Module, installiert die Auswahl und startet auf Wunsch das Spiel.

Geprüft wurde der Patch an mehreren Spielständen einer langen Karriere, einzelne Korrekturen gezielt im Spiel, andere
nur am Programmcode. Version 1.50 wurde über eine Saison gespielt; Tests über viele Saisons stehen aus. **Die Verwendung erfolgt auf eigene Verantwortung; bitte
sichern Sie vorher Ihre Spielstände.** Welche Korrektur wie geprüft ist, steht in den Befunden unter `docs/`.

## Was korrigiert wird

- **Jugendspieler:** Aus der Jugend eines anderen Vereins abgeworbene Spieler erhielten ein Gehalt, aber keine
  Vertragslaufzeit. Im Profikader galten sie deshalb als abwesend (Haus-Symbol) und waren in der Probezeit nicht
  einsetzbar.
- **Spieltag:** Öffnete das Spiel während einer Partie das Fenster für Auswechslungen und Taktik selbsttätig
  (Platzverweis, Verletzung), wurde eine dort geänderte Spielweise nicht übernommen.
- **Geldanlagen:** Mit jedem Wertzuwachs einer Geldanlage sank das angezeigte Bankguthaben um denselben Betrag; beim
  Auflösen kam alles auf einmal zurück (bekannt als „doppelte Zinsen“).
- **Trainer, Co-Trainer und Torwarttrainer:** Ehemalige Spieler rückten wegen einer fehlerhaften Abfrage nie als
  Trainer nach. Frei werdende Stellen wurden über Jahrzehnte nur durch Nachfolger mit Mindestkompetenz besetzt.
- **Statistiken:** „Beste Mannschaft“, Rekordauf- und -absteiger, „Erfolgreichste Trainer“, „Meiste Spiele für den
  Verein“, Notenschnitt in den Spielerdetails, Liga-Statistik „Tagesform“.
- **Meldungen und Ereignisse:** über 40 Einträge, darunter fehlende oder vertauschte Namen, Wirkungen, die der Text
  nennt, die aber nicht oder falsch eintraten, und Ereignisse, die wegen eines Fehlers nie ausgelost wurden.
- **Spielerinfo:** Der Verlauf „Karten“ der Seite „Saison“ zeigte für Spiele ohne Karte die Vorlagen.
- **Optional:** Eingabeverzögerung nach Mausklicks mit aktuellen Grafikkarten (angepasste `ddraw.dll` der GOG-Ausgabe).

Die vollständige Liste mit Fehler, Korrektur und Auswirkung je Eintrag steht in
[`patch-1.50/CHANGELOG.txt`](patch-1.50/CHANGELOG.txt).

## Installation

1. Laden Sie das Archiv `Anstoss3-Patch-1.50.zip` unter „Releases“ herunter und entpacken Sie es vollständig.
2. Beenden Sie das Spiel und starten Sie `Anstoss3-Patch-1.50.cmd` per Doppelklick.
3. Wählen Sie den Ordner des Spiels, die Module und „Auswahl installieren“. „Spiel starten“ startet ANSTOSS 3.

Das Installationsprogramm ist ein PowerShell-Skript im Klartext. Es prüft jede Stelle vor der Änderung, legt
Sicherungen an und verändert nichts, wenn es eine abweichende Fassung der Programmdatei vorfindet. Über
„Deinstallieren“ wird der ursprüngliche Stand wiederhergestellt. Einzelheiten stehen in
[`patch-1.50/LIESMICH.txt`](patch-1.50/LIESMICH.txt).

### Module

| Modul | Inhalt | Vorausgewählt |
|---|---|---|
| Fehlerkorrekturen | Statistiken, Anzeigen und Texte; ändern den Spielverlauf nicht | immer |
| Berechnungskorrekturen | Fehler in Berechnungen und Ereignissen; greifen in den Spielverlauf ein | ja |
| Ansprache vor dem Spiel | Wendet die im Spiel hinterlegte Wirkung passender Ansprachen an | nein |
| Spielerinfo-Optimierungen | Einsätze und Tore aus allen Wettbewerben in der Spielerinfo (Erweiterung der Anzeige) | nein |
| Auf- und Abwertungen | Korrektur eines Zählers der Europapokal-Einsätze; dazu eine Anpassung der Spielregel: Die Abwertung „keine Spielpraxis“ zählt auch Pokal- und Europapokalspiele | nein |
| Angepasste ddraw.dll | Eingabeverzögerung nach Mausklicks, nur GOG-Ausgabe | nein |

Die Schaltfläche „Änderungen“ eines Moduls zeigt seine Einträge mit Fehler, Korrektur und Auswirkung.

### Zusammen mit anderen Modifikationen

„Balancing Patch“ und „Anstoss 3 HD + UI Update“ sind Modifikationen von Seeler1234 aus dem Forum der Anstoss-Jünger.
Sie sind kein Teil dieses Patches und wurden nicht mit ihrem Autor abgestimmt.

- **„Balancing Patch“ 0.4:** Das Installationsprogramm erkennt dessen Programmdatei und installiert den Patch darauf
  (Reihenfolge: zuerst „Balancing Patch“, dann dieser Patch). Die Stellen beider Änderungssätze überschneiden sich nicht.
- **„Anstoss 3 HD + UI Update“ 1.0.12:** ändert die `anstoss3.exe` nicht und kann zusammen mit dem Patch verwendet
  werden. Die optionale angepasste `ddraw.dll` ist damit nicht verträglich und deshalb nicht vorausgewählt.
- Das Fenster zeigt an, welche der beiden Modifikationen im gewählten Ordner erkannt wurde.

Die Kombinationen wurden im Spiel getestet; Tests über viele Saisons stehen aus. Die Verträglichkeit mit weiteren
Modifikationen wurde nicht geprüft.

## Texteditor (Testfassung)

Unabhängig vom Patch enthält das Repository einen Texteditor für die Texte des Spiels: Meldungen, Zeitungsmeldungen,
Fragen mit Antworten, Ansprachen, Interviews, Trainertest, Gespräche und Spielkommentar. Er ist eine einzelne HTML-Datei
(`texteditor/Texteditor.html`), liest und schreibt die Textdateien im Spielordner und zeigt zu Fragen und Ansprachen
an, was sie im Spiel bewirken. Die Fassung 0.1 Beta steht als eigenes Release bereit (Zip mit Editor und Anleitung);
Formate, Regeln und Stand der Untersuchung beschreibt `docs/texteditor.md`.

## Aufbau des Repositorys

| Ordner | Inhalt |
|---|---|
| `patch-1.50/` | Installationsprogramm (`.cmd`, `.ps1`), `LIESMICH.txt`, `CHANGELOG.txt` |
| `tools/` | Patch-Tabelle (`a3patch.py`: jede Stelle mit alten und neuen Bytes und Begründung), Erzeuger und Test des Installers (`patch_bauen.py`, `patch_test.ps1`), Handassembler der größeren Umbauten (`asm_*.py`), Werkzeuge zum Lesen von Spielständen und Texten |
| `docs/` | Befunde zu den einzelnen Fehlern (`befund-*.md`, `fehler-*.md`), Korrekturliste der Meldungen, Feldkarten der Datensätze, Fundstellen und Adressindex |

In den Befunden ist Gesichertes von Vermutetem getrennt gekennzeichnet. Interne Arbeitsnotizen, auf die einzelne
Befunde verweisen („siehe HANDOFF“), sind nicht Teil der Veröffentlichung.

## Selbst bauen

Der Installer wird aus der Patch-Tabelle erzeugt. Dazu werden die unveränderten Dateien einer eigenen Installation
in den Ordner `original/` kopiert (`anstoss3.exe`, `ddraw.dll`, `deb\MeineDialoge.rch`, `texte\Ereignis.saq`); der
Ordner ist nicht Teil des Repositorys.

```
python tools/patch_bauen.py
pwsh -File tools\patch_test.ps1 -Version 1.50
```

## Fehler melden

Fehlerberichte sind willkommen, am besten mit einem Spielstand unmittelbar vor und nach dem Fehler und einer
Beschreibung der Schritte. Aufgenommen werden Fehler des Programms, keine Wünsche zum Balancing.

## Entstehung

Die Analyse des Programmcodes, die Befunde und die Werkzeuge sind mit Unterstützung von Claude Code (Anthropic)
entstanden; die Fehler wurden im Spiel beobachtet, nachgestellt und geprüft.

## Dank

Einige Fehler wurden mit Hilfe des A2G-Patches für Anstoss 2 Gold gefunden: Sie bestanden dort bereits und sind
dort behoben. Die Punkte des A2G-Patches wurden einzeln am Programm von ANSTOSS 3 geprüft; übernommen wurden die,
die dort ebenfalls vorliegen. Vielen Dank an Mause, den Ersteller des A2G-Patches.

## Lizenz und Rechte

Der Code und die Dokumentation dieses Projekts stehen unter der [MIT-Lizenz](LICENSE). ANSTOSS 3 und alle Inhalte
des Spiels gehören den jeweiligen Rechteinhabern; die Lizenz erstreckt sich nicht darauf.
