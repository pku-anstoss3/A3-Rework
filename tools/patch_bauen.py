"""Build the installer of the unofficial Anstoss 3 patch from the patch table in a3patch.py.

Usage: python tools/patch_bauen.py
Writes patch-<VERSION>/ with .cmd, .ps1, LIESMICH.txt, CHANGELOG.txt and the zip of these four files, and the reference
files build/endpaket-<VERSION>/ (patched copies of the files in original/, used by tools/patch_test.ps1).

The installer contains no game files, only offsets with old and new bytes and the old and new wording of 20 event
texts. It changes four files: anstoss3.exe, deb\\MeineDialoge.rch, texte\\Ereignis.saq and (optional) ddraw.dll. The
corrections of anstoss3.exe form two installer groups (wish of the user, 18.11.2026: only these two):
  B  "Optische Änderungen" (statistics, display, texts), always installed
  L  "Berechnungskorrekturen und -änderungen", can be deselected; decided by the kind-of-error group of the entry
     (GRUPPEN). Internal names keep the older word "Spiellogik" (switch -OhneSpiellogik, tools/patch_test.ps1).
Expected SHA-256 values are computed here by applying the patches to the untouched files in original/.

All texts shipped with the patch are defined in this file. Rules of the user: factual and formal, no names of persons,
change log grouped by kind of error. Every entry has a short title and three parts: the error, the correction and its
effect. Entries of the messages and events (since 1.45, tools/patch_meldungen.py) have a fourth part: the estimated
frequency of the message (wish of the user, 18.11.2026).
Since 1.50 the window is a launcher: modules with a button "Änderungen" that lists their entries, and "Spiel starten".
Until 1.49 the window showed the entries as a list; "Details ..." opened the three parts of the selected entry (wish of the user,
16.11.2026: larger window, clean list, details per entry).
"""
import hashlib
import os
import re
import textwrap
import zipfile
import struct
import a3patch
from patch_meldungen import MELDUNGEN

VERSION = '1.50'              # version of the installer
EXE_VERSION = '1.50'       # version shown by the game (the text in the exe has room for four characters only)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, f'patch-{VERSION}')
REF = os.path.join(ROOT, 'build', f'endpaket-{VERSION}')
EXE_SHA = '89B88EF522574098014E9F1E68448593E2A992A8EBD0318760E552C3B15F6B2A'
RCH_SHA = 'AA68E14E697CE944CBF3AF4F8AE1769965597B3BB6087A9BE01B32006E927536'
DDRAW_SHA = 'B2CB0FD03C1D1A0401E0468DAADE7B6D2A33D3EA75897F3E836D68E1E85C3440'
RCH_IDS = ['tagesform-ueberschrift', 'einsaetze-feld']
DDRAW_IDS = ['hw-vertexverarbeitung']
# Former contents that are accepted in addition to the original bytes: file offset -> [(patch version, hex string)].
# "%s Version 1.4x/%s" was written by the earlier patches.
FRUEHER = {0x00482378: [(v, '25732056657273696F6E20' + v.encode('ascii').hex().upper() + '2F257300')
                        for v in ('1.41', '1.42', '1.43', '1.44', '1.45', '1.46', '1.47', '1.48', '1.49')]}
# The test build of 23.11.2026 (first built as "1.48", renamed to 1.47.1) wrote "1.48" here; since installer 1.48
# that is the regular new content, so it needs no entry of its own any more.
# Second known base of anstoss3.exe: the program file written by the third-party mod "Balancing Patch" 0.4 (version
# 1.40 plus its changes; all sites of this patch still have their original content there). The installer names it and
# confirms the result against it. For the check at build time put the file into build/balancing-0.4/ (optional).
BAL_NAME = 'Balancing Patch 0.4'
BAL_SHA = '2233F4016428EFCEB5D82AC973BE355A1D46851637612B8B7E067870D9EDA9A3'
BAL_EXE = os.path.join(ROOT, 'build', 'balancing-0.4', 'anstoss3.exe')
# Third-party mod "Anstoss 3 HD + UI Update": shown in a line of its own. Recognised by its file A3HD.dll; the version
# by the SHA-256 of that file (read on 23.11.2026 from an installation made by A3HD_full_installer_1.0.12).
MOD_AUTOR = 'Seeler1234'    # forum name of the author of both mods; named as credit (user's decision, 23.11.2026)
HD_VERSION = '1.0.12'
HD_SHA = 'A418E0E3C1D370ED010669EFE1CB343FB3167ED95525CE066F171993BFC9AECA'
# Test build of 17./18.11.2026 (build/kandidat-1.45-nacht before the correction of K15, installed by the user for a
# test): 'trennung-1083' with the 'push 0' before the random call. Accepted so that this state can be updated.
FRUEHER[0x001F9F76] = [('1.45 (Testfassung)',
                        '8B4D0CE8E98410006A006A0AE8890819000FBFC8BAF6FFFFFF2BD1528B4D0CE83F71100050FF75FC6A028B4D0CE8B4781000'
                        '50FF750C683B0400006A60FF7508E8887000009090')]
NB = chr(0xA0)      # no line break here in wrapped texts; written as a normal space
# Patches of a3patch.py that are candidates only: built into test files, not part of this installer.
# Empty since 1.45: all points of docs/korrekturliste-meldungen.md released by the user are part of the installer;
# 'jugend-abwerben-vertrag' was a candidate on 18.11.2026 and is part of 1.46.
# 'spielweise-ereignisfenster' was a candidate on 19.11.2026 and is part of 1.47 (user: group "Berechnung").
# The six candidates from the comparison with the A2G patch (docs/befund-a2g-abgleich.md, test file
# build/kandidat-a2g/anstoss3.exe) were released by the user on 26.11.2026 ("korrektur für alle"), part of 1.48:
# 'fischvergiftung-732', 'spieler-pruefen-244', 'spieler-pruefen-321', 'spieler-pruefen-366',
# 'spieler-pruefen-termin', 'schiri-name-1750'.
# 'ansprache-wirkung' (K57, 29.11.2026) is part of 1.49 as an own option of the installer (user: "ein eigener punkt").
# 'kartenbalken', 'ep-saisonzaehler', 'spielpraxis-einsaetze', 'stationen-alle-spiele', 'einsaetze-anzeige'
# (released one by one on 30.11.2026) are part of 1.50; the last four belong to two new own options.
KANDIDATEN = set()

# Kinds of error: (title, belongs to the game-logic group of the installer)
GRUPPEN = [('Statistik „Historisches“', False), ('Vereinsstatistik', False), ('Liga-Statistik', False),
           ('Spielerdetails', False), ('Saisonabschluss', False),
           ('Trainer, Co-Trainer und Torwarttrainer', True), ('Fans und Presse', True), ('Finanzen', True),
           ('Allgemein', False), ('Darstellung', False),
           ('Meldungen und Ereignisse: Anzeige und Texte', False), ('Meldungen und Ereignisse: Wirkung', True),
           ('Jugendspieler', True), ('Spieltag', True), ('Ansprache vor dem Spiel', False),
           ('Spielerinfo-Optimierungen', False), ('Auf- und Abwertungen', False)]
G_ALLGEMEIN, G_DARSTELLUNG, G_MELD_OPTISCH, G_MELD_LOGIK, G_JUGEND, G_SPIELTAG = 8, 9, 10, 11, 12, 13
G_ANSPRACHE = 14    # own option of the installer (installer group 'A', not preselected), user's decision 29.11.2026
G_SPIELERINFO, G_AUFAB = 15, 16    # own options since 1.50 (installer groups 'S' and 'W', not preselected)
REIHENFOLGE = [0, 1, 2, 3, 4, 5, G_JUGEND, G_SPIELTAG, 6, 7, G_MELD_OPTISCH, G_MELD_LOGIK, G_ANSPRACHE,
               G_SPIELERINFO, G_AUFAB, G_ALLGEMEIN, G_DARSTELLUNG]    # order of the lists
# Installer group of the own options; every other kind of error is 'L' (game logic) or 'B' (always installed).
OPTION = {G_ANSPRACHE: 'A', G_SPIELERINFO: 'S', G_AUFAB: 'W'}
# 'E': sites shared by the options S and W (installed as soon as one of them is chosen), user's decision 30.11.2026.
GEMEINSAM = {'ep-saisonzaehler': 'E'}
# Modules of the launcher window: (key, title, one short line). 'B' cannot be deselected, 'D' is ddraw.dll.
# User's rule (30.11.2026): one short line per module that names the goal of the module, not one of the things it
# does; no hints or remarks, nothing that repeats the entries behind "Änderungen".
MODULE = [
    ('B', 'Fehlerkorrekturen', 'Korrigiert fehlerhafte Statistiken, Anzeigen und Texte'),
    ('L', 'Berechnungskorrekturen', 'Korrigiert fehlerhafte Berechnungen und Ereignisse'),
    ('A', 'Ansprache vor dem Spiel', 'Korrigiert die Wirkung der Ansprachen'),
    ('S', 'Spielerinfo-Optimierungen', 'Verbessert Berechnung und Anzeige der Werte'),
    ('W', 'Auf- und Abwertungen', 'Korrigiert die Auf- und Abwertung der Spieler'),
    ('D', 'Angepasste ddraw.dll', 'Behebt die Eingabeverzögerung nach Mausklicks'),
]
OPTION_MARKE = ' (eigene Option)'
ANSPRACHE_TEXT = ('Wendet die Wirkung einer passenden Ansprache vor dem Spiel auf Abwehr und Angriff an, wie sie im '
                  'Spiel für jede Ansprache hinterlegt ist (je nach Ansprache etwa 3 bis 15 Prozent). Ohne diese '
                  'Option bleibt eine passende Ansprache dafür ohne Wirkung.')
LOGIK_MARKE = ' (Berechnung, abwählbar)'
LOGIK_TEXT = ('Die Berechnungskorrekturen und -änderungen greifen in den Spielverlauf ein. Sie betreffen Funktionen und '
              'Ereignisse, die im Spiel angelegt sind, wegen eines Programmfehlers aber nie, zu selten oder fehlerhaft '
              'gearbeitet haben; einige Ereignisse treten dadurch erstmals oder häufiger ein. Die geschätzte Häufigkeit '
              'steht bei den Einträgen in der Liste „Änderungen“. Die optischen Änderungen (Anzeigen, Statistiken, Texte) werden '
              'immer installiert.')

# One entry per corrected error: patch ids, kind of error, version of introduction, short title, and the three parts
# shown under "Details": fehler (the error), korrektur (what the correction does), auswirkung (effect and extent).
# Numbers: docs/befund-personal.md, docs/befund-notenschnitt.md, docs/befund-finanzen.md, analyse/skripte/wirkung*.py.
EINTRAEGE = [
    dict(ids=['beste-mannschaft'], gruppe=0, seit='1.41',
         titel='„Beste Mannschaft“: Tabelle wurde ab der 21. Saison überschrieben',
         fehler='Ab der 21. Saison wurde beim Weiterrücken der Tabelle der falsche Eintrag geleert. Ein Eintrag '
         'vervielfachte sich dadurch von Saison zu Saison, bis alle 20 Zeilen dieselbe Mannschaft zeigten.',
         korrektur='Beim Weiterrücken wird wieder der letzte Eintrag freigemacht; die Tabelle wird saisonweise '
         'fortgeschrieben.',
         auswirkung='Wirkt ab dem nächsten Saisonwechsel. Bereits mehrfach vorhandene Einträge werden nicht berichtigt; '
         'sie rücken mit jeder weiteren Saison aus der Tabelle.'),
    dict(ids=['beste-mannschaft-anzeige'], gruppe=0, seit='1.41',
         titel='„Beste Mannschaft“: zuletzt abgeschlossene Saison fehlte',
         fehler='Ab der 21. Saison zeigte der Bildschirm nur 19 der 20 Einträge; die zuletzt abgeschlossene Saison '
         'fehlte.',
         korrektur='Der Bildschirm zeigt wieder alle 20 Einträge.',
         auswirkung='Sofort sichtbar. Reine Anzeige.'),
    dict(ids=['aufstieg-doppelt'], gruppe=0, seit='1.41',
         titel='„Rekordaufsteiger“: Aufstiege in die 2. Bundesliga doppelt gezählt',
         fehler='Aufstiege aus den Regionalligen in die 2. Bundesliga wurden an zwei Stellen gemeldet und deshalb '
         'doppelt gezählt.',
         korrektur='Die zweite Meldung zählt nicht mehr mit.',
         auswirkung='Ab dem nächsten Saisonwechsel wird richtig gezählt. Bereits zu hoch gezählte Aufstiege bleiben '
         'stehen.'),
    dict(ids=['aufstieg-rl-sued'], gruppe=0, seit='1.41',
         titel='„Rekordaufsteiger“: Aufstiege in die Regionalliga Süd ohne Spalte',
         fehler='Aufstiege in die Regionalliga Süd wurden keiner Spalte zugeordnet; die Gesamtzahl wuchs, die Spalten '
         'nicht.',
         korrektur='Sie werden wie die Aufstiege in die Regionalliga Nord in der dritten Spalte geführt.',
         auswirkung='Ab dem nächsten Saisonwechsel. Frühere Aufstiege in die Regionalliga Süd fehlen weiterhin in den '
         'Spalten.'),
    dict(ids=['abstieg-spanien'], gruppe=0, seit='1.41',
         titel='„Rekordabsteiger“: Spanien in der falschen Spalte',
         fehler='Abstiege aus der spanischen 1. Liga wurden in der Spalte der 2. Liga geführt.',
         korrektur='Sie werden in der Spalte der 1. Liga geführt.',
         auswirkung='Ab dem nächsten Saisonwechsel. Ältere Einträge bleiben in der falschen Spalte.'),
    dict(ids=['trainer-eps'], gruppe=0, seit='1.41',
         titel='„Erfolgreichste Trainer“: Champions League und Europäischer Supercup fehlten',
         fehler='Im Eintrag eines menschlichen Managers zählte die Spalte „EPs“ nur den Europapokal. '
         'Champions-League-Siege und Europäische Supercups fehlten, während sie bei Computertrainern gezählt wurden.',
         korrektur='Champions-League-Siege zählen zu „EPs“, Europäische Supercups zu „Sonstige“, wie bei den '
         'Computertrainern.',
         auswirkung='Der Eintrag eines Managers wird mit dessen nächstem Titelgewinn berichtigt.'),
    dict(ids=['trainer-reihenfolge'], gruppe=0, seit='1.42',
         titel='„Erfolgreichste Trainer“: zuletzt gewonnener Titel fehlte',
         fehler='Der Eintrag eines menschlichen Managers wurde geschrieben, bevor der Zähler des gerade gewonnenen Titels '
         'erhöht war. Er lag deshalb stets einen Titel zurück.',
         korrektur='Der Zähler wird erhöht, bevor der Eintrag geschrieben wird.',
         auswirkung='Mit dem nächsten Titelgewinn stimmt der Eintrag.'),
    dict(ids=['vereinsliste-spiele'], gruppe=1, seit='1.42',
         titel='Vereinsliste „Meiste Spiele“: keine neuen Spieler nach 50 Einträgen',
         fehler='Das Kennzeichen „im Verein“ wurde beim Abgang eines Spielers für diese Liste nie gelöscht. War die '
         'Liste mit 50 Spielern gefüllt, wurde kein weiterer Spieler aufgenommen.',
         korrektur='Nach jedem Pflichtspiel werden die Kennzeichen aus dem aktuellen Kader neu gesetzt. Ehemalige '
         'Spieler können dadurch von Spielern des Kaders verdrängt werden.',
         auswirkung='Wirkt ab dem nächsten Pflichtspiel. Einsätze, die vor der Installation nicht erfasst wurden, können '
         'nicht nachgetragen werden; neu aufgenommene Spieler beginnen mit dem ersten erfassten Einsatz.'),
    dict(ids=['tagesform', 'tagesform-ueberschrift'], gruppe=2, seit='1.43',
         titel='„Tagesform“: Durchschnittsnote statt eines nicht erläuterten Werts',
         fehler='Die Statistik beruht auf den Noten der Spieler im letzten Spiel ihrer Mannschaft, zeigte aber das '
         'Zwanzigfache der Durchschnittsnote unter der Überschrift „Form“. Spieler ohne Note gingen mit der Note 0 in '
         'den Durchschnitt ein, und die Mannschaft mit den schlechtesten Noten stand auf Platz 1.',
         korrektur='Angezeigt wird die Durchschnittsnote der Mannschaft im letzten Spiel mit einer Nachkommastelle unter '
         'der Überschrift „Note“. Ein niedrigerer Wert ist besser, die beste Mannschaft steht oben; berücksichtigt '
         'werden nur Spieler, die in diesem Spiel eine Note erhalten haben. Für die Überschrift wird die Textdatei '
         'deb\\MeineDialoge.rch angepasst.',
         auswirkung='Reine Anzeige. Die Statistik wird nach jedem Spieltag neu berechnet; ein Spielstand, der vor der '
         'Installation gespeichert wurde, zeigt bis zum nächsten Spieltag unzutreffende Werte.'),
    dict(ids=['notenschnitt-details'], gruppe=3, seit='1.43',
         titel='Seite „Noten“: Notenschnitt der Saison zu gut',
         fehler='Der Notenschnitt der Saison wurde durch die Zahl aller Einsätze geteilt, auch der Einsätze ohne Note '
         '(zum Beispiel nach einer späten Einwechslung), und fiel dadurch zu gut aus.',
         korrektur='Geteilt wird nur durch die benoteten Einsätze, wie in der Statistik „Notenschnitt Mannschaft“.',
         auswirkung='Sofort sichtbar. Reine Anzeige. Beispiel: Bei fünf Einsätzen, davon einer ohne Note, stand 3,0 '
         'statt 3,8.'),
    dict(ids=['aufsteiger-liste'], gruppe=4, seit='1.42',
         titel='Übersicht der Auf- und Absteiger: falsche Vereine unter „Aufsteiger 3. Liga“',
         fehler='Unter „Aufsteiger 3. Liga“ wurden die Aufsteiger in die 2. Bundesliga erneut aufgeführt; dadurch '
         'fehlten je Regionalliga zwei der vier Neulinge.',
         korrektur='Die Liste führt nur noch die Aufsteiger in die Regionalligen.',
         auswirkung='Ab dem nächsten Saisonwechsel. Die Zusammensetzung der Ligen ändert sich nicht.'),
    dict(ids=['trainer-nachwuchs'], gruppe=5, seit='1.41',
         titel='Ehemalige Spieler wurden nie Trainer oder Torwarttrainer',
         fehler='Das Spiel sieht vor, dass Spieler nach dem Karriereende auf eine Warteliste für Trainer und '
         'Torwarttrainer gelangen und frei werdende Stellen übernehmen. Wegen einer fehlerhaften Abfrage wurde nie ein '
         'Spieler eingetragen; ausscheidende Trainer wurden daher stets über das Ersatzverfahren des Spiels durch einen '
         'Nachfolger mit Mindestkompetenz (1 bis 3) ersetzt.',
         korrektur='Die Abfrage ist berichtigt, die Warteliste arbeitet. Das Ersatzverfahren ist unverändert und greift '
         'weiterhin, wenn im jeweiligen Land niemand wartet.',
         auswirkung='In zwei Prüfläufen über einen Saisonwechsel wurden 3 von 24 beziehungsweise 5 von 34 frei '
         'gewordenen Trainerstellen aus der Warteliste besetzt (Kompetenz 12 bis 14). Stellen für Torwarttrainer wurden '
         'in diesen Läufen nur in einem Land frei, in dem kein ehemaliger Torhüter wartete. Trainer aus der Warteliste '
         'erscheinen erst, wenn eine Stelle frei wird, und in der Angebotsliste erst, sobald das Spiel sie dort '
         'aufnimmt.'),
    dict(ids=['trainer-geburt'], gruppe=5, seit='1.41',
         titel='Trainer aus der Warteliste übernahmen das Geburtsdatum des Vorgängers',
         fehler='Trainer, die aus der Warteliste übernommen werden, erhielten nicht ihr eigenes Geburtsdatum, sondern '
         'behielten das ihres Vorgängers.',
         korrektur='Das Geburtsdatum wird übernommen, wie es das Spiel bei Torwarttrainern bereits tut.',
         auswirkung='Betrifft ausschließlich die Trainer aus der Warteliste; ohne die vorstehende Korrektur blieb der '
         'Fehler ohne Wirkung.'),
    dict(ids=['trainer-ausgleich'], gruppe=5, seit='1.41',
         titel='Jährliche Anhebung der Trainer- und Managerkompetenz wurde nicht gespeichert',
         fehler='Das Spiel hebt einmal jährlich in Ländern, in denen die durchschnittliche Kompetenz der Trainer und '
         'Manager unter 6 liegt, jede zehnte Person um 1 bis 2 Punkte an. Der Zuschlag wurde berechnet, aber nicht im '
         'Wert der Person gespeichert.',
         korrektur='Der Zuschlag wird gespeichert. Die übrigen Stufen dieses Ausgleichs, darunter die Absenkung bei '
         'einem Durchschnitt über 10, arbeiteten bereits und sind unverändert.',
         auswirkung='Im Prüflauf über einen Saisonwechsel stieg der Wert bei 49 Trainern und Managern ab 46 Jahren um '
         '1 oder 2 Punkte (Skala 0 bis 15); ohne die Korrektur waren es in zwei Vergleichsläufen 7 und 0. Das '
         f'Spiel führt insgesamt rund 1{NB}440 Trainer und Manager.'),
    dict(ids=['verhasst-noten'], gruppe=6, seit='1.43',
         titel='Fan-Status „verhasst“: Einsätze ohne Note zählten mit',
         fehler='Bei der Prüfung des Notenschnitts der letzten zehn Spieltage zählten Einsätze ohne Note als Einsätze '
         'mit der Note 0. Der Schnitt fiel dadurch zu gut aus, und die verlangte Mindestzahl von Einsätzen wurde auch '
         'durch Einsätze ohne Note erreicht.',
         korrektur='Es zählen nur benotete Einsätze, wie in der Statistik „Notenschnitt Mannschaft“. Die Schwellen '
         'des Spiels (Schnitt 4,5 oder schlechter, bei bestimmten Spielereigenschaften 3,8 oder schlechter) sind '
         'unverändert.',
         auswirkung='Nachgerechnet an einer vollständigen Saison der 1. Bundesliga (18 Vereine, 397 eingesetzte '
         f'Spieler): Die Bedingung mit der Schwelle 4,5 war an 45 statt 33 von 13{NB}498 Spieler-Spieltagen erfüllt, '
         'bei 16 statt 13 Spielern. Bei der Schwelle 3,8 steigt die Zahl der Fälle um etwa ein Viertel.'),
    dict(ids=['totalausfall'], gruppe=6, seit='1.43',
         titel='Zeitungsmeldung „… erneut ein Totalausfall“ konnte nie erscheinen',
         fehler='Die Meldung ist im Spiel enthalten, konnte aber nie erscheinen. Der dafür berechnete Saisonschnitt eines '
         'Spielers wurde fehlerhaft ausgelesen und erreichte höchstens den Wert 3,5; die Meldung verlangt einen Schnitt '
         'schlechter als 4,0.',
         korrektur='Der Saisonschnitt wird richtig ausgelesen; es gehen nur benotete Einsätze der laufenden Saison ein. '
         'Die Meldung erscheint unter den im Spiel festgelegten Bedingungen (letzte Note 5,0 oder schlechter, mehr als '
         'zehn Einsätze, Saisonschnitt schlechter als 4,0 sowie eine unveränderte Bedingung zum Abschneiden des Vereins) '
         'mit dem dort festgelegten Abzug von 6 Punkten beim Teilwert „Presse“ der Motivation.',
         auswirkung='Nachgerechnet an derselben Saison: Die Notenbedingungen waren 30-mal erfüllt, bei 13 von 383 '
         'benoteten Spielern, im Mittel also weniger als zweimal je Verein und Saison; die Bedingung zum Verein kommt '
         'hinzu. Der Abzug entspricht knapp einem Punkt der Gesamtmotivation (Skala 0 bis 100).'),
    dict(ids=['goldkettchen'], gruppe=6, seit='1.43',
         titel='Zeitungsmeldung „Goldkettchen und teure Autos“: falsche Noten, Abzug nie angewendet',
         fehler='Die Meldung gehört zu den Zufallsereignissen aus dem Privatleben eines Spielers. Der Notenschnitt der '
         'letzten drei Einsätze wurde fehlerhaft ausgelesen, sodass mittlere Noten (2,5 bis 3,5) die Meldung auslösten, '
         'schlechte Noten dagegen nicht. Der mit der Meldung übergebene Abzug von 2 Punkten beim Teilwert „Presse“ der '
         'Motivation wurde nie angewendet.',
         korrektur='Ausgewertet werden die letzten drei benoteten Einsätze der laufenden Saison; die Meldung setzt einen '
         'Schnitt schlechter als 4,0 voraus, und der Abzug wird angewendet. Die übrigen Bedingungen (Spielerstärke, '
         'Abschneiden des Vereins, Auslosung des Ereignisses) sind unverändert. Der Schwellenwert des Programms wird '
         'dabei wie bei der Meldung „Totalausfall“ als Note 4,0 gelesen; aus dem Programm selbst ist diese Lesart '
         'nicht zweifelsfrei zu belegen.',
         auswirkung=f'Nachgerechnet an derselben Saison: Die Notenbedingung galt an 14,7{NB}% der Spieler-Spieltage. '
         'Die Meldung setzt zusätzlich die Auslosung des Ereignisses und die Bedingung zum Verein voraus. Der Abzug '
         'entspricht rund 0,3 Punkten der Gesamtmotivation.'),
    dict(ids=['konto-anlagen'], gruppe=7, seit='1.44',
         titel='Bilanz: Bankguthaben bei laufenden Geldanlagen zu niedrig',
         fehler='Das Vereinsvermögen führt eine Geldanlage mit dem eingezahlten Betrag; ihr Wertzuwachs wird erst beim '
         'Auflösen als Einnahme gebucht. Das Bankguthaben wurde dagegen als Vermögen abzüglich des aktuellen Werts der '
         'Anlagen berechnet. Mit jedem Wertzuwachs sank deshalb das Bankguthaben, obwohl kein Geld abgeflossen war, und '
         'das „Aktuelle Vereinsvermögen“ enthielt den Zuwachs nicht. Beim Auflösen stieg das Bankguthaben um die '
         'Auszahlung und zusätzlich um den gesamten Zuwachs seit dem Anlegen.',
         korrektur='Das Bankguthaben wird als Vermögen abzüglich der eingezahlten Beträge berechnet. Die Zeile '
         '„Aktuelles Vereinsvermögen“ der Bilanz zeigt das Bankguthaben zuzüglich des aktuellen Werts der Anlagen und '
         'abzüglich der Kredite. Gespeicherte Werte, die Einnahmen und Ausgaben der Saison und die Besteuerung bleiben '
         'unverändert.',
         auswirkung='Der bisher abgezogene Zuwachs steht sofort im Bankguthaben; beim Auflösen steigt es nur noch um die '
         'Auszahlung. Es entsteht und verschwindet kein Geld: Nach dem Auflösen aller Anlagen ergibt sich derselbe '
         'Betrag wie ohne die Korrektur. Das Bankguthaben ist auch für die Dispozinsen und für die Prüfung beim Anlegen '
         'maßgeblich; Dispozinsen fallen nur noch bei tatsächlichem Minus an. In einem Prüfspielstand stand das '
         'Bankguthaben zweier Vereine um 755 Mio. und 571 Mio. zu niedrig (Anlagen im Wert von 1,005 Mrd. und '
         '871 Mio. bei eingezahlten 250 Mio. und 300 Mio.). Die Zeile „Vereinsvermögen am Anfang der Saison“ ist '
         'unverändert und enthält den Zuwachs der Anlagen weiterhin nicht.'),
    dict(ids=['jugend-abwerben-vertrag'], gruppe=G_JUGEND, seit='1.46',
         titel='Abgeworbene Jugendspieler erhielten keine Vertragslaufzeit',
         fehler='Wird ein Jugendspieler ohne Vertrag über die Liste der vertragslosen Jugendspieler von einem anderen '
         'Verein in die eigene Jugend geholt, trug das Programm das Gehalt ein, nicht aber die Laufzeit des '
         'Jugendvertrags. Der Spieler stand mit einer Restlaufzeit von 0 Jahren in der Jugend. An den beiden '
         'vergleichbaren Stellen des Programms, darunter der Jugendvertrag im eigenen Jugendbereich, werden zusammen '
         'mit dem Gehalt zehn Jahre eingetragen. Ein Spieler ohne Restlaufzeit gilt im Profikader als abwesend: In der '
         'vierwöchigen Probezeit wurde er mit dem Symbol „abwesend“ angezeigt und war nicht einsetzbar.',
         korrektur='Beim Abwerben wird wie an den beiden anderen Stellen eine Laufzeit von zehn Jahren eingetragen.',
         auswirkung='Betrifft nur Vereine menschlicher Manager und nur Jugendspieler, die nach der Installation '
         'abgeworben werden. Bereits abgeworbene Spieler in bestehenden Spielständen behalten die Restlaufzeit von '
         '0 Jahren. Die Altersgrenze der Jugend und das Gehalt sind unverändert.'),
    dict(ids=['spielweise-ereignisfenster'], gruppe=G_SPIELTAG, seit='1.47',
         titel='Spielweise aus dem selbsttätig geöffneten Wechselfenster wurde nicht übernommen',
         fehler='Verlässt ein Spieler während einer Partie das Feld, zum Beispiel nach einem Platzverweis oder einer '
         'Verletzung, öffnet das Spiel das Fenster für Auswechslungen und Taktik selbsttätig. Eine dort geänderte '
         'Spielweise wurde in die Taktik der Partie eingetragen, nicht aber in den Wert des Managers, aus dem das '
         'Spiel die Spielweise während der Partie fortlaufend übernimmt und den auch der Regler des Spielbildschirms '
         'verwendet. Nach dem Schließen des Fensters galt deshalb wieder die vorherige Spielweise. Wird das Fenster '
         'über den Spielbildschirm aufgerufen, trägt das Programm beide Werte ein.',
         korrektur='Nach dem selbsttätig geöffneten Fenster wird die Spielweise wie nach dem aufgerufenen Fenster in '
         'beide Werte eingetragen.',
         auswirkung='Betrifft nur Mannschaften menschlicher Manager und nur die Spielweise; die übrigen Einstellungen '
         'des Fensters wurden bereits übernommen. Die Korrektur wirkt ab der nächsten Partie.'),
    dict(ids=['versionsanzeige'], gruppe=G_ALLGEMEIN, seit=EXE_VERSION,
         titel=f'Versionsangabe {EXE_VERSION}',
         fehler='',
         korrektur=f'Die Versionsangabe des Spiels lautet {EXE_VERSION}.',
         auswirkung='An der Versionsangabe ist die installierte Fassung des Patches erkennbar.'),
    dict(ids=['hw-vertexverarbeitung'], gruppe=G_DARSTELLUNG, seit='1.41', ziel='ddraw',
         titel='Eingabeverzögerung nach Mausklicks (nur GOG-Ausgabe)',
         fehler='Mit aktuellen Grafikkarten kann das Spiel nach jedem Mausklick 2 bis 3 Sekunden verzögert reagieren '
         '(festgestellt mit einer Radeon RX 6800 XT). Die ddraw.dll der GOG-Ausgabe schaltet auf eine langsame '
         'Verarbeitung im Hauptprozessor um, wenn der Grafiktreiber eine bestimmte Fähigkeit nicht meldet.',
         korrektur='Die Umschaltung unterbleibt (Komponente „Angepasste ddraw.dll“).',
         auswirkung='Auf Systemen ohne dieses Verhalten bleibt die Anpassung ohne Wirkung. Geprüft wurde sie in der '
         '2D-Oberfläche des Spiels. Treten Darstellungsfehler auf, kann die Option abgewählt werden; die Datei wird '
         'dann auf ihren ursprünglichen Stand zurückgesetzt. Die Komponente ist nicht mit der HD-Modifikation '
         '„Anstoss 3 HD + UI Update“ verträglich.'),
]
# Messages and events (docs/korrekturliste-meldungen.md), with the estimated frequency as a fourth part
EINTRAEGE += [dict(ids=m['ids'], gruppe=G_MELD_LOGIK if m['logik'] else G_MELD_OPTISCH, seit='1.45', titel=m['titel'],
                   fehler=m['fehler'], korrektur=m['korrektur'], auswirkung=m['auswirkung'], haeufigkeit=m['haeufigkeit'])
              for m in MELDUNGEN]
# Points K51-K56 from the comparison with the A2G patch (docs/befund-a2g-abgleich.md, released 26.11.2026).
# Frequencies: section 1 of that document and docs/korrekturliste-meldungen.md.
_OHNE_SPIELER = ('Ist der ausgeloste Spieler gerade abwesend, zum Beispiel bei der Nationalmannschaft, liefert die '
                 'Auslosung keinen Spieler. Das Ereignis verwendete das Ergebnis ohne Prüfung; das Programm konnte '
                 'dabei abstürzen.')
EINTRAEGE += [
    dict(ids=['fischvergiftung-732'], gruppe=G_MELD_LOGIK, seit='1.48',
         titel='Anschlag auf einen Spieler: Fischvergiftung wurde als Ermüdungsbruch eingetragen',
         fehler='Im Spiel mit mehreren Managern kann ein Manager einen Spieler eines anderen Managers verletzen lassen. '
         'In einem der beiden möglichen Fälle meldet das Spiel „… hat sich eine Fischvergiftung zugezogen und fällt '
         'drei Wochen aus“, eingetragen wurde jedoch die Verletzung „Ermüdungsbruch“ mit 112 Tagen Ausfall.',
         korrektur='Eingetragen wird die Verletzung „Fischvergiftung“ mit 21 Tagen Ausfall, wie in der Meldung '
         'angegeben.',
         auswirkung='Betrifft nur das Spiel mit mehreren Managern. Der zweite Fall (Sturz auf der Rolltreppe, vier '
         'Wochen) und die übrigen Folgen eines Anschlags sind unverändert.',
         haeufigkeit='Bei jedem Anschlag dieser Art in etwa 4 von 10 Fällen.'),
    dict(ids=['spieler-pruefen-244'], gruppe=G_MELD_LOGIK, seit='1.48',
         titel='Ereignis „Malariainfektion“: möglicher Absturz, wenn kein Spieler ausgelost wurde',
         fehler='Das Ereignis lost einen nicht verletzten Spieler aus. ' + _OHNE_SPIELER,
         korrektur='Wird kein Spieler ausgelost, findet das Ereignis an diesem Tag nicht statt, wie bei den übrigen '
         'nicht erfüllten Bedingungen des Ereignisses.',
         auswirkung='Ist ein Spieler ausgelost, verläuft das Ereignis unverändert.',
         haeufigkeit='Das Ereignis kommt nur für deutsche Vereine und in den ersten 31 Tagen einer Saison in Frage, '
         'etwa einmal in 70 bis 90 Saisons; der fehlerhafte Fall ist darunter selten.'),
    dict(ids=['spieler-pruefen-321'], gruppe=G_MELD_LOGIK, seit='1.48',
         titel='Ereignis „Wechselabsichten unterstellt“: möglicher Absturz, wenn kein Spieler ausgelost wurde',
         fehler='Das Ereignis lost einen Spieler des Kaders aus. ' + _OHNE_SPIELER,
         korrektur='Wird kein Spieler ausgelost, findet das Ereignis an diesem Tag nicht statt, wie bei den übrigen '
         'nicht erfüllten Bedingungen des Ereignisses.',
         auswirkung='Ist ein Spieler ausgelost, verläuft das Ereignis unverändert.',
         haeufigkeit='Das Ereignis kommt etwa einmal in 30 Saisons; in den geprüften Spielständen waren im Mittel 4 % '
         'der Spieler abwesend.'),
    dict(ids=['spieler-pruefen-366'], gruppe=G_MELD_LOGIK, seit='1.48',
         titel='Ereignis „noch immer kein neuer Vertrag“: möglicher Absturz, wenn kein Spieler ausgelost wurde',
         fehler='Das Ereignis lost in bis zu fünf Versuchen einen Spieler mit auslaufendem Vertrag aus. '
         + _OHNE_SPIELER,
         korrektur='Wird kein Spieler ausgelost, folgt der nächste Versuch, wie wenn der ausgeloste Spieler die '
         'Bedingungen nicht erfüllt.',
         auswirkung='Die Zahl der Versuche und die Bedingungen des Ereignisses sind unverändert.',
         haeufigkeit='Das Ereignis kommt nur im Mai und Juni in Frage, etwa einmal in 60 bis 80 Saisons; der '
         'fehlerhafte Fall ist darunter selten, bei Welt- und Europameisterschaften häufiger.'),
    dict(ids=['spieler-pruefen-termin'], gruppe=G_MELD_LOGIK, seit='1.48',
         titel='Termin nach mehreren Trainingslagern: möglicher Absturz, wenn kein Spieler ausgelost wurde',
         fehler='Beginnt innerhalb weniger Monate das vierte Trainingslager, kann das Spiel vor dem 42. Tag der Saison '
         'einen Termin mit einem ausgelosten Spieler anlegen. ' + _OHNE_SPIELER,
         korrektur='Wird kein Spieler ausgelost, wird kein Termin angelegt.',
         auswirkung='Ist ein Spieler ausgelost, verläuft das Ereignis unverändert.',
         haeufigkeit='Nur beim vierten Trainingslager kurz nacheinander, dann in 1 von 15 Fällen; praktisch nie.'),
    dict(ids=['schiri-name-1750'], gruppe=G_MELD_OPTISCH, seit='1.48',
         titel='Ablehnung eines Schiedsrichters: Schlagzeile nannte einen anderen Schiedsrichter',
         fehler='Lehnt ein Manager für einen Verein außerhalb des Hauptlandes der Karriere einen Schiedsrichter ab, '
         'wurde für die Schlagzeile ein anderer Schiedsrichter gelesen; die gespeicherte Ablehnung war richtig.',
         korrektur='Die Schlagzeile nennt den abgelehnten Schiedsrichter.',
         auswirkung='Nur der Text der Schlagzeile. Im Hauptland der Karriere war die Anzeige bereits richtig.',
         haeufigkeit='Bei jeder Ablehnung durch einen Verein außerhalb des Hauptlandes.'),
]
# K57 (docs/befund-a2g-abgleich.md section 5): own option, user's decision 29.11.2026.
EINTRAEGE.append(dict(
    ids=['ansprache-wirkung'], gruppe=G_ANSPRACHE, seit='1.49',
    titel='Ansprache vor dem Spiel: Wirkung auf Abwehr und Angriff wurde nie angewendet',
    fehler='Für jede Ansprache vor dem Spiel ist im Programm hinterlegt, um wie viel Prozent sie Abwehr und Angriff '
    'der Mannschaft verändert, bei drei Ansprachen auch eine Taktikvorgabe. Die Routine, die diese Werte '
    'anwendet, wird vom Programm nie aufgerufen. Eine passende Ansprache bewirkte deshalb nur, dass eine Unterschätzung '
    'des Gegners aufgehoben wurde; „Wir werden heute offensiv spielen.“ stellt außerdem die Spielweise um.',
    korrektur='Nach jeder Berechnung der Mannschaftsstärke während des Spiels wird die hinterlegte Wirkung der '
    'gehaltenen Ansprache angewendet, für beide Mannschaften. Die Taktikvorgabe wird einmal bei der Ansprache '
    'gesetzt; eine spätere Änderung im Taktikfenster bleibt erhalten.',
    auswirkung='Nur nach einer passenden Ansprache: Abwehr und Angriff steigen meist um 3 bis 5 Prozent, bei '
    'einzelnen Ansprachen um bis zu 15 Prozent. Einige Ansprachen verschieben das Gewicht, zum Beispiel „Ich erwarte '
    'heute Tore, Tore, Tore“ (Angriff +10, Abwehr −10 Prozent); „Ein Unentschieden genügt heute“ wirkt nur, solange die '
    'Mannschaft nicht zurückliegt. Unpassende Ansprachen bleiben ohne Abzug. Das Programm enthielt die Routine bereits; '
    'sie war nicht angeschlossen.',
    haeufigkeit='Bei jedem Spiel nach einer passenden Ansprache des Managers.'))
# Player info and up-/downgrades (docs/befund-spielerinfo.md sections 4 and 9 to 12), released one by one on 30.11.2026.
# 'bisher': the entry is no bug fix; the first two parts are labelled "Bisher" / "Änderung" instead of "Fehler" / "Korrektur".
EINTRAEGE.append(dict(
    ids=['kartenbalken'], gruppe=3, seit='1.50',
    titel='Spielerinfo, Seite „Saison“: Der Verlauf „Karten“ zeigte Vorlagen',
    fehler='Im Verlauf „Karten“ wurde für ein Spiel ohne Karte die Zahl der Vorlagen dieses Spiels als Balken '
    'gezeichnet.',
    korrektur='Ohne Karte wird kein Balken gezeichnet.',
    auswirkung='Nur die Anzeige. Karten wurden schon bisher richtig gezeichnet und gezählt.'))
EINTRAEGE.append(dict(
    ids=['ep-saisonzaehler'], gruppe=G_AUFAB, seit='1.50', module='SW',
    titel='Europapokal-Einsätze der Saison wurden nie zurückgesetzt',
    fehler='Das Programm führt für jeden Spieler die Europapokal-Einsätze der Saison. Es verwendet sie bei der '
    'einsatzbedingten Aufwertung, bei zwei Ereignissen und überall, wo es die Einsätze der Saison je Wettbewerb '
    'abfragt. Der Zähler wurde aber weder zum Saisonwechsel noch beim Vereinswechsel zurückgesetzt und enthielt '
    'deshalb die Einsätze der ganzen Laufbahn.',
    korrektur='Der Zähler wird wie die Zähler für Liga und Pokal zum Saisonwechsel, beim Vereinswechsel und beim '
    'Transfer aus einem anderen Land zurückgesetzt. Die Einsätze der Laufbahn führt das Programm getrennt; sie '
    'bleiben unverändert.',
    auswirkung='Die einsatzbedingte Aufwertung (Stärke 1 bis 6, nur Vereine menschlicher Manager) rechnet mit den '
    'Europapokal-Einsätzen der Saison; Spieler mit vielen früheren Europapokal-Einsätzen werden nicht mehr '
    'bevorzugt. In laufenden Spielständen stimmt der Zähler ab dem nächsten Saisonwechsel. Die Korrektur wird mit '
    'jeder der beiden Optionen „Spielerinfo-Optimierungen“ und „Auf- und Abwertungen“ installiert.'))
EINTRAEGE.append(dict(
    ids=['spielpraxis-einsaetze'], gruppe=G_AUFAB, seit='1.50', bisher=True,
    titel='Abwertung „keine Spielpraxis“: Pokal- und Europapokal-Einsätze zählen mit (Anpassung)',
    fehler='Die Abwertung zum Saisonende zählte bei Spielern ab Stärke 11 nur Ligaspiele, bei schwächeren Spielern '
    'Liga und Pokal, Europapokalspiele nie. Die einsatzbedingte Aufwertung zählt dagegen alle drei Wettbewerbe. Das '
    'Programm arbeitete hier wie angelegt; es handelt sich um eine Anpassung der Spielregel, nicht um eine '
    'Fehlerkorrektur.',
    korrektur='Alle drei Prüfungen zählen die Einsätze der Saison in Liga, Pokal und Europapokal. Die Schwellen '
    'bleiben unverändert: kein Einsatz; nur Einwechslungen und weniger als fünf Einsätze; ab Stärke 11 weniger '
    'Einsätze als ein Drittel der Ligaspieltage. Auch die Ausnahmen für Torhüter bleiben.',
    auswirkung='Betrifft nur Vereine menschlicher Manager und Spieler ab 20 Jahren. Es gibt weniger Abwertungen als '
    'bisher, nie mehr: Wer die Schwelle mit Pokal- und Europapokalspielen erreicht, wird nicht mehr abgewertet. '
    'Einwechslungen zählt das Programm nur in der Liga; ein Pokal- oder Europapokalspiel gilt deshalb nicht als '
    'bloße Einwechslung. Alle anderen Auf- und Abwertungen (Alter, Form, Tore, Boni) bleiben unverändert.'))
EINTRAEGE.append(dict(
    ids=['stationen-alle-spiele'], gruppe=G_SPIELERINFO, seit='1.50', bisher=True,
    titel='Spielerinfo, „Bisherige Vereine“: Einsätze und Tore aus allen Wettbewerben',
    fehler='Die Tabelle zählte je Verein nur die Ligaspiele und die Ligatore.',
    korrektur='Pokal- und Europapokalspiele und die dort erzielten Tore werden beim aktuellen Verein mitgezählt.',
    auswirkung='Nur die Anzeige. Gezählt wird ab der Installation; frühere Vereine und bisherige Spiele behalten '
    'ihre Ligazahlen. Die Summe der Vereine stimmt danach nicht mehr mit den Ligazeilen der Seite „Historisch“ '
    'überein, die unverändert nur Ligaspiele zeigen.'))
EINTRAEGE.append(dict(
    ids=['einsaetze-anzeige', 'einsaetze-feld'], gruppe=G_SPIELERINFO, seit='1.50', bisher=True,
    titel='Spielerinfo, Seite „Saison“: „Einsätze“ mit allen Pflichtspielen',
    fehler='Das Feld „Einsätze“ zeigte nur die Ligaspiele der Saison.',
    korrektur='Das Feld zeigt die Einsätze in Liga, Pokal und Europapokal zusammen und dahinter die Ligaspiele, zum '
    'Beispiel „30 (Liga 23)“. Dafür wird das Feld in der Datei deb\\MeineDialoge.rch verbreitert.',
    auswirkung='Nur die Anzeige. Die Europapokal-Einsätze der Saison stimmen in laufenden Spielständen ab dem '
    'nächsten Saisonwechsel. Liegt die Datei deb\\MeineDialoge.rch in einer abweichenden Fassung vor, bleibt das '
    'Feld schmal und der Text kann abgeschnitten erscheinen.'))
EINTRAEGE.append(dict(
    ids=[], gruppe=G_MELD_OPTISCH, seit='1.45', ziel='saq',
    titel='Texte von 20 Meldungen berichtigt (Datei texte\\Ereignis.saq)',
    fehler='In 20 Texten fehlten Namen (im Spiel erschien stattdessen „%s“), waren Namen vertauscht oder der Text '
    'nannte eine andere Wirkung als die tatsächliche, zum Beispiel einen Ausfall statt einer Beeinträchtigung.',
    korrektur='Die Texte sind berichtigt: Platzhalter und Reihenfolge der Namen, Angaben zu Dauer und Wirkung. Die '
    'Länge der Datei bleibt unverändert, weil das Spiel sie sonst nicht lädt.',
    auswirkung='Nur der Wortlaut der Meldungen. Die Datei wird nur angepasst, wenn alle 20 Texte im ursprünglichen '
    'Wortlaut vorliegen; andernfalls bleibt sie unverändert.',
    haeufigkeit='Betrifft 20 Meldungen unterschiedlicher Häufigkeit; siehe die Einträge zu den einzelnen Meldungen.'))

# Corrected event texts of texte\Ereignis.saq: (number, [(old part, new part)]). The loader 0x005EF298 demands exactly
# 273692 bytes of text (0x005EF303), so the total length must stay the same: text SAQ_FUELL is padded with blanks.
SAQ_SHA = None      # set in saq_build()
SAQ_FUELL = 1210
SAQ_TEXTE = [
    (285, [('und 20 Punkte Beliebtheit in der Öffentlichkeit und bei den Medien kosten',
            'und je 5 Punkte Beliebtheit in der Öffentlichkeit, bei den Fans und bei den Medien kosten')]),
    (888, [('einer Fanblockade ', 'einer Fanblockade')]),
    (889, [('wegen schlechtem Wetter', 'schlechten Wetters')]),
    (954, [('%s', '%1')]),
    (1083, [('mit Ihrem Freund', 'mit ihrem Freund')]),
    (1094, [('%1, die Freundin von %2, entdeckt in der Jackentasche Ihres Freundes',
             '%2, die Freundin von %1, entdeckt in der Jackentasche ihres Freundes')]),
    (1115, [('%s, die Frau von %s ist', '%2, die Frau von %1, ist')]),
    (1116, [('%s', '%1')]),
    (1117, [('%s', '%1')]),
    (1127, [('%1, die Frau von %2, setzt', '%2, die Frau von %1, setzt')]),
    (1178, [('Ihrem Mann', 'ihrem Mann')]),
    (1194, [('Er fällt zwei Wochen aus.', 'Er ist zwei Wochen angeschlagen.')]),
    (1207, [('Seit Single %1', 'Seit %1')]),
    (1210, [(' Seine Frau %2 ist darüber so entsetzt, daß Sie ihm sein Hobby einfach verbietet. Der Spieler kann in den '
             'nächsten Tagen nur eingeschränkt trainieren.', ' Er gibt sein Hobby daraufhin auf.')]),
    (1224, [('Die nächste Woche ist er ziemlich angeschlagen.', 'Er fällt zwei Wochen aus.')]),
    (1276, [('%s', '%1')]),
    (1294, [(' "Der Rasen', 'Ihr Spieler %1 bricht das Training ab. "Der Rasen')]),
    (1296, [('bei meiner Frau %2 bleiben', 'bei meiner Frau bleiben')]),
    (1338, [('für %s', 'für %1')]),
    (1355, [('%s', '%1')]),
]


def saq_build():
    """(original file, patched file, [(number, old bytes, new bytes)]) for texte\\Ereignis.saq."""
    d = open(os.path.join(ROOT, 'original', 'texte', 'Ereignis.saq'), 'rb').read()
    size, count = struct.unpack_from('<ii', d, 0)
    assert size == 273692 and count == 2483
    plain, key = bytearray(), size & 0xFF
    for c in d[8:8 + size]:
        plain.append(c ^ key)
        key = c
    parts = bytes(plain).split(b'\0')
    texte, delta = [], 0
    for nr, pairs in SAQ_TEXTE:
        alt = parts[nr - 1]
        neu = alt.decode('cp1252')
        for a, b in pairs:
            assert neu.count(a) == 1, (nr, a)
            neu = neu.replace(a, b)
        neu = neu.encode('cp1252')
        delta += len(neu) - len(alt)
        texte.append([nr, alt, neu])
    assert delta <= 0, delta                                   # shorter in total: pad one text with blanks
    for t in texte:
        if t[0] == SAQ_FUELL:
            t[2] += b' ' * -delta
    for nr, alt, neu in texte:
        parts[nr - 1] = neu
    new = b'\0'.join(parts)
    assert len(new) == size
    out, key = bytearray(), size & 0xFF
    for c in new:
        key = c ^ key
        out.append(key)
    return d, d[:8] + bytes(out) + d[8 + size:], [tuple(t) for t in texte]


def ps_texte(texte):
    return '\n'.join("        @{{ Nr = {}; Alt = '{}'; Neu = '{}' }}".format(nr, alt.hex().upper(), neu.hex().upper())
                     for nr, alt, neu in texte)


# Further sections of the change log that are not corrections of the game: version -> [(title, [texts])]
ZUSATZ = {
    '1.50': [('Installationsprogramm', [
        'Das Installationsprogramm ist als Launcher neu gestaltet: Statt der Liste aller Korrekturen zeigt das Fenster '
        'die wählbaren Module; die Schaltfläche „Änderungen“ eines Moduls öffnet die Liste seiner Einträge mit Fehler, '
        'Korrektur und Auswirkung. „Spiel starten“ startet ANSTOSS 3 aus dem gewählten Ordner. „Dateistatus ...“ '
        'nennt den Zustand der einzelnen Dateien.',
        'Zwei neue Optionen, beide nicht vorausgewählt: „Spielerinfo-Optimierungen“ und „Auf- und Abwertungen“; ohne '
        'Fenster mit den Schaltern -MitSpielerinfo und -MitAufAbwertung. Beide installieren die Korrektur der '
        'Europapokal-Einsätze der Saison; sie wird zurückgenommen, wenn keine der beiden Optionen gewählt ist.',
        'Die Option „Auf- und Abwertungen“ enthält neben einer Fehlerkorrektur eine Anpassung der Spielregel '
        '(Abwertung „keine Spielpraxis“); sie ist im Eintrag als Anpassung gekennzeichnet.',
        'Auch die neuen Stellen haben in der Programmdatei von „Balancing Patch“ 0.4 den ursprünglichen Inhalt. Die '
        'Modifikation ändert dieselbe Routine der Auf- und Abwertungen an anderer Stelle (644 Bytes entfernt); das '
        'Zusammenspiel wurde nicht geprüft.'])],
    '1.49': [('Installationsprogramm', [
        'Neue Option „Ansprache vor dem Spiel“ neben den Berechnungskorrekturen und -änderungen. Sie ist nicht '
        'vorausgewählt und kann jederzeit gesetzt oder wieder entfernt werden; ohne Fenster mit dem Schalter '
        '-MitAnsprachen.',
        'Die Stellen der Option haben in der Programmdatei von „Balancing Patch“ 0.4 den ursprünglichen Inhalt; die '
        'nächste Änderung der Modifikation liegt mehr als 6000 Bytes entfernt. Die Modifikation schaltet die Abnutzung '
        'bei zu häufigen Ansprachen ab; mit ihr ist daher jede passende Ansprache wirksam.'])],
    '1.48': [('Installationsprogramm', [
        'Neu sind sechs Korrekturen aus einem Abgleich mit den Fehlern, die für Anstoss 2 Gold bekannt sind: Die Stellen '
        'wurden im Programm von Anstoss 3 einzeln geprüft; übernommen wurden nur Fehler, die dort ebenfalls vorliegen.',
        'Auch die neuen Stellen haben in der Programmdatei von „Balancing Patch“ 0.4 den ursprünglichen Inhalt; die '
        'nächste Änderung der Modifikation liegt mindestens 596 Bytes entfernt.'])],
    '1.47.1': [('Installationsprogramm', [
        'Das Installationsprogramm erkennt die Programmdatei der Modifikation „Balancing Patch“ von Seeler1234 in '
        'Version 0.4 als Ausgangsfassung. Der Patch kann auf eine Installation aufgespielt werden, auf der diese Modifikation bereits '
        'eingerichtet ist; die Deinstallation stellt deren Programmdatei wieder her. Reihenfolge: zuerst die '
        'Modifikation, danach der Patch.',
        'Die Stellen beider Änderungssätze überschneiden sich nicht: Alle 98 Stellen des Patches haben in der '
        'Programmdatei der Modifikation den ursprünglichen Inhalt, keine liegt näher als 64 Bytes an einer ihrer '
        'Änderungen. Die Kombinationen mit „Balancing Patch“, mit der HD-Modifikation und mit beiden wurden im Spiel '
        'getestet; Tests über viele Saisons stehen aus.',
        'Das Fenster zeigt in zwei eigenen Zeilen, ob „Balancing Patch“ und die HD-Modifikation „Anstoss 3 HD + UI '
        'Update“ (beide von Seeler1234) im gewählten Ordner erkannt wurden und in welcher Version.',
        'Die Option „Angepasste ddraw.dll“ ist nicht mehr vorausgewählt; ist die Anpassung bereits installiert, bleibt '
        'sie gesetzt. Die Komponente ist nicht mit der HD-Modifikation „Anstoss 3 HD + UI Update“ verträglich.',
        'An den Korrekturen ändert sich nichts: Die Programmdatei ist dieselbe wie in Version 1.47, die Versionsangabe '
        'des Spiels lautet weiterhin 1.47. Eine Installation von Version 1.47 muss nicht aktualisiert werden.'])],
    '1.45': [('Installationsprogramm', [
        'Die Korrekturen sind in zwei Gruppen geteilt: optische Änderungen (Anzeigen, Statistiken, Texte; werden immer '
        'installiert) und Berechnungskorrekturen und -änderungen (abwählbar). Die frühere Gruppe „Spiellogik“ gehört '
        'zur zweiten Gruppe.',
        'Neu sind 42 Einträge zu Meldungen und Ereignissen. Bei ihnen nennt „Details ...“ zusätzlich die geschätzte '
        'Häufigkeit der Meldung. Die Angaben sind aus den Lostabellen des Programms berechnet, nicht im Spiel gemessen: '
        'Die täglichen Ereignisse laufen nur für Vereine menschlicher Manager und an rund 230 Tagen je Saison; die '
        'Schätzung gilt jeweils unter der genannten Voraussetzung.',
        'Zusätzlich wird die Textdatei texte\\Ereignis.saq angepasst (20 Meldungstexte).'])],
    '1.44': [('Installationsprogramm', [
        'Das Fenster ist größer und in der Größe veränderbar. Die behobenen Fehler stehen in einer Liste nach '
        'Fehlerart; „Details ...“ (oder ein Doppelklick) zeigt zu jedem Eintrag den Fehler, die Korrektur und die '
        'Auswirkung.'])],
    '1.43': [('Installationsprogramm', [
        'Die Korrekturen der Spiellogik bilden eine eigene Gruppe, die bei der Installation abgewählt und später '
        'wieder hinzugefügt werden kann. Zur Gruppe gehören auch die mit Version 1.41 eingeführten Korrekturen zu '
        'Trainern, Co-Trainern und Torwarttrainern.',
        'Neben der Programmdatei anstoss3.exe wird die Textdatei deb\\MeineDialoge.rch angepasst '
        '(Spaltenüberschrift der Liga-Statistik „Tagesform“).'])],
}
VERSIONEN = [('1.50', '30.11.2026'), ('1.49', '29.11.2026'), ('1.48', '26.11.2026'), ('1.47.1', '23.11.2026'), ('1.47', '19.11.2026'), ('1.46', '18.11.2026'), ('1.45', '18.11.2026'), ('1.44', '16.11.2026'), ('1.43', '16.11.2026'), ('1.42', '16.11.2026'), ('1.41', '15.11.2026')]   # newest first


def is_logic(e):
    return GRUPPEN[e['gruppe']][1]


def installer_group(pid):
    """'L' (game logic, can be deselected), an own option ('A', 'S', 'W'), 'E' (shared by S and W) or 'B' (always)."""
    if pid in GEMEINSAM:
        return GEMEINSAM[pid]
    for e in EINTRAEGE:
        if pid in e['ids']:
            return OPTION.get(e['gruppe']) or ('L' if is_logic(e) else 'B')
    raise KeyError(pid)


def module_of(e):
    """Keys of the launcher modules whose list of changes shows the entry."""
    if e.get('module'):
        return e['module']
    if e.get('ziel') == 'ddraw':
        return 'D'
    return OPTION.get(e['gruppe']) or ('L' if is_logic(e) else 'B')


def group_title(e):
    title = GRUPPEN[e['gruppe']][0]
    if e['gruppe'] in OPTION:
        return title + OPTION_MARKE
    return title + (LOGIK_MARKE if is_logic(e) else ' (optional)' if e['gruppe'] == G_DARSTELLUNG else '')


def kind(e):
    """Column "Art" of the window list."""
    if e['gruppe'] in OPTION or e['gruppe'] == G_DARSTELLUNG:
        return 'Eigene Option'
    if e['gruppe'] == G_ALLGEMEIN:
        return 'allgemein'
    return 'Berechnung' if is_logic(e) else 'Optische Änderung'


def labels(e):
    return ('Bisher', 'Änderung') if e.get('bisher') else ('Fehler', 'Korrektur')


def sites(sha, ids, group=installer_group):
    """[(patch id, installer group, offset, [accepted old contents, original first], [their names], new content)]"""
    out = []
    for pid in ids:
        for off, old, new in a3patch.TARGETS[sha][pid]:
            former = FRUEHER.get(off, [])
            alt = [old.upper()] + [h for _, h in former]
            names = ['1.40'] + [v for v, _ in former] if former else []
            assert all(len(a) == len(new) for a in alt), (pid, hex(off))
            out.append((pid, group(pid), off, alt, names, new.upper()))
    return out


def patched(name, sha, st, groups='BL'):
    """Content of original/<name> with the sites of the given installer groups applied."""
    data = bytearray(open(os.path.join(ROOT, 'original', name), 'rb').read())
    assert hashlib.sha256(data).hexdigest().upper() == sha, name
    for pid, g, off, alt, _, new in st:
        assert data[off:off + len(new) // 2] == bytes.fromhex(alt[0]), (name, pid, hex(off))
        if g in groups:
            data[off:off + len(new) // 2] = bytes.fromhex(new)
    return bytes(data)


def sha256(data):
    return hashlib.sha256(data).hexdigest().upper()


def ps_sites(st):
    out = []
    for pid, g, off, alt, names, new in st:
        extra = ' AltName = @({});'.format(', '.join(f"'{n}'" for n in names)) if names else ''
        out.append("        @{{ Name = '{}'; Gruppe = '{}'; Offset = 0x{:X}; Alt = @({});{} Neu = '{}' }}".format(
            pid, g, off, ', '.join(f"'{a}'" for a in alt), extra, new))
    return '\n'.join(out)


def ps_text(s):
    """Windows PowerShell treats typographic quotes as quote characters: use guillemets inside the script."""
    return (s.replace('„', '»').replace('“', '«').replace('‚', '›').replace('‘', '‹').replace('’', '‹')
            .replace("'", "''").replace(NB, ' '))


def ordered(version=None):
    """Entries in the order of GRUPPEN, optionally only those introduced in one version."""
    return [e for g in REIHENFOLGE for e in EINTRAEGE
            if e['gruppe'] == g and (version is None or e['seit'] == version)]


def wrap(text, width, first, rest):
    text = re.sub(r'(\d\.) ', lambda m: m.group(1) + NB, text)    # keep "2. Bundesliga", "21. Saison" on one line
    return textwrap.fill(text, width=width, initial_indent=first, subsequent_indent=rest,
                         break_on_hyphens=False).replace(NB, ' ')


def entry_lines(e, width):
    """Change log: title, then the labelled parts with a hanging indent."""
    out = [wrap(e['titel'], width, '  * ', '    ')]
    l1, l2 = labels(e)
    for label, key in (((l1 + ':').ljust(12), 'fehler'), ((l2 + ':').ljust(12), 'korrektur'),
                       ('Auswirkung: ', 'auswirkung'), ('Häufigkeit: ', 'haeufigkeit')):
        if e.get(key):
            out.append(wrap(e[key], width, '      ' + label, '      ' + ' ' * len(label)))
    return out


def changelog():
    out = ['ANSTOSS 3 - Inoffizieller Patch', 'Änderungsprotokoll', '=' * 31, '',
           wrap('Je Version sind die behobenen Fehler nach Fehlerart gegliedert. Zu jedem Eintrag stehen der Fehler, '
                'die Korrektur und ihre Auswirkung, bei Meldungen und Ereignissen außerdem die geschätzte Häufigkeit.',
                100, '', ''), '',
           wrap('Gruppen mit dem Zusatz „Berechnung, abwählbar“ (bis Version 1.44: „Spiellogik, abwählbar“): '
                + LOGIK_TEXT, 100, '', ''), '']
    for v, datum in VERSIONEN:
        out += ['', f'Version {v} ({datum})', '=' * (len(f'Version {v} ({datum})'))]
        sections = []
        for e in ordered(v):
            if not sections or sections[-1][0] != group_title(e):
                sections.append((group_title(e), []))
            sections[-1][1].extend(entry_lines(e, 100) + [''])
        sections += [(title, [line for t in texts for line in (wrap(t, 100, '  * ', '    '), '')])
                     for title, texts in ZUSATZ.get(v, [])]
        sections.sort(key=lambda s: s[0] == GRUPPEN[G_ALLGEMEIN][0])           # the version entry stays last
        for title, lines in sections:
            out += ['', title, '-' * len(title)] + lines[:-1]
        out += ['']
    return '\n'.join(out).rstrip() + '\n'


def window_entries():
    """PowerShell hashtables for the lists of changes of the launcher modules."""
    out = []
    for e in ordered():
        f = {k: ps_text(e.get(k, '')) for k in ('titel', 'fehler', 'korrektur', 'auswirkung', 'haeufigkeit')}
        out.append("    @{{ Modul = '{}'; Bereich = '{}'; Art = '{}'; Seit = '{}'; Titel = '{}'\n"
                   "       LFehler = '{}'; LKorrektur = '{}'\n"
                   "       Fehler = '{}'\n       Korrektur = '{}'\n       Auswirkung = '{}'\n"
                   "       Haeufigkeit = '{}' }}".format(
                       module_of(e), ps_text(GRUPPEN[e['gruppe']][0]), ps_text(kind(e)), e['seit'], f['titel'],
                       labels(e)[0], labels(e)[1], f['fehler'], f['korrektur'], f['auswirkung'], f['haeufigkeit']))
    return '\n'.join(out)


def window_modules():
    return '\n'.join("    @{{ Key = '{}'; Titel = '{}'\n       Text = '{}' }}".format(k, ps_text(t), ps_text(d))
                     for k, t, d in MODULE)


EXE_GRUPPEN = 'BLASWE'


def letters(l, a, s_, w):
    """Installer groups that are installed for a choice of the four options (B always, E with S or W)."""
    return 'B' + 'L' * l + 'A' * a + 'S' * s_ + 'W' * w + 'E' * (s_ or w)


def ps_sums(order, table):
    """Lines 'state of every group' = 'checksum' for the PowerShell hashtable Summen."""
    return '\n'.join("        '{}' = '{}'".format('/'.join('neu' if g in groups else 'original' for g in order), sha)
                     for groups, sha in table)


LIESMICH = '''ANSTOSS 3 - Inoffizieller Patch <<VERSION>>
=====================================

1. Überblick
------------
Dieser Patch behebt Programmfehler in ANSTOSS 3, Version 1.40. Die optischen Änderungen lassen den Spielverlauf
unverändert; die Berechnungskorrekturen und -änderungen greifen in ihn ein und können abgewählt werden (Abschnitt 4).
Die Optionen "Ansprache vor dem Spiel", "Spielerinfo-Optimierungen" und "Auf- und Abwertungen" sind eigene Wahlen
und nicht vorausgewählt (Abschnitte 5 bis 7).
Der Patch ist ein Fanprojekt und steht in keiner Verbindung zu den Rechteinhabern des Spiels. Er enthält keine
Dateien des Spiels: Das Installationsprogramm ändert ausschließlich einzelne Stellen vorhandener Dateien
(anstoss3.exe, deb\\MeineDialoge.rch, texte\\Ereignis.saq und wahlweise ddraw.dll) und prüft jede Stelle vor der
Änderung. Die Verwendung
erfolgt auf eigene Verantwortung; eine Gewähr wird nicht übernommen.

Das Installationsprogramm ist ein Launcher: Es zeigt die wählbaren Module, installiert die Auswahl und startet auf
Wunsch das Spiel. Die Schaltfläche "Änderungen" eines Moduls öffnet die Liste seiner Einträge; zu jedem Eintrag
stehen dort der Fehler, die Korrektur und die Auswirkung, bei Meldungen und Ereignissen außerdem die geschätzte
Häufigkeit. Dieselben Angaben enthält die Datei CHANGELOG.txt.

2. Voraussetzungen
------------------
- ANSTOSS 3 in Version 1.40. Entwickelt und geprüft wurde der Patch mit der Ausgabe von GOG.
- Windows mit Windows PowerShell 5.1 (Bestandteil von Windows 10 und Windows 11).
- Eine vorhandene Installation von Patch 1.41 bis 1.49 wird auf Version <<VERSION>> aktualisiert.
Erkennt das Installationsprogramm eine abweichende Fassung der anstoss3.exe, wird keine Datei verändert. Das gilt
auch für Installationen, deren Programmdatei durch andere Modifikationen an den Stellen des Patches verändert wurde.
Als Ausgangsfassung erkannt wird neben Version 1.40 die Programmdatei der Modifikation "Balancing Patch" in
Version 0.4 (Abschnitt 13); die Verträglichkeit mit weiteren Modifikationen wurde nicht geprüft. Liegt die Textdatei deb\\MeineDialoge.rch in einer abweichenden Fassung
vor, bleibt nur diese Datei unverändert; die Spaltenüberschrift der Liga-Statistik "Tagesform" lautet dann weiterhin
"Form". Dasselbe gilt für die Textdatei texte\\Ereignis.saq: Weicht einer der 20 betroffenen Texte vom ursprünglichen
Wortlaut ab, bleibt die Datei unverändert und die Meldungen behalten ihren bisherigen Text.

3. Installation
---------------
1. Beenden Sie ANSTOSS 3.
2. Entpacken Sie das Archiv vollständig und starten Sie die Datei "Anstoss3-Patch-<<VERSION>>.cmd" per Doppelklick.
   Die Dateien mit den Endungen .cmd und .ps1 müssen im selben Ordner liegen.
3. Der Installationsordner des Spiels wird automatisch ermittelt und vorausgewählt. Über "Durchsuchen ..." kann
   ein anderer Ordner gewählt werden; maßgeblich ist der Ordner, in dem die Datei anstoss3.exe liegt.
4. Wählen Sie die Module (Abschnitte 4 bis 8) und danach "Auswahl installieren". Das Grundpaket mit den optischen
   Änderungen wird immer installiert.
5. "Spiel starten" startet ANSTOSS 3 aus dem gewählten Ordner; der Launcher bleibt geöffnet. "Dateistatus ..."
   nennt den Zustand der einzelnen Dateien.
Befindet sich das Spiel in einem geschützten Ordner (zum Beispiel unter "C:\\Programme"), starten Sie die .cmd-Datei
über das Kontextmenü mit der Option "Als Administrator ausführen". Meldet Windows eine unbekannte Datei, kann die
Ausführung über "Weitere Informationen" und "Trotzdem ausführen" zugelassen werden.

4. Option "Berechnungskorrekturen und -änderungen"
--------------------------------------------------
Die Korrekturen sind in zwei Gruppen geteilt.
- Optische Änderungen: Statistiken, Anzeigen und Texte. Sie werden immer installiert und ändern den Spielverlauf nicht.
- Berechnungskorrekturen und -änderungen: Sie greifen in den Spielverlauf ein. Sie betreffen Funktionen und
  Ereignisse, die im Spiel angelegt sind, wegen eines Programmfehlers aber nie, zu selten oder fehlerhaft gearbeitet
  haben; einige Ereignisse treten dadurch erstmals oder häufiger ein. Diese Gruppe kann abgewählt werden. Bis Version
  1.44 hieß sie "Korrekturen der Spiellogik".
Zur zweiten Gruppe gehören:
- Trainer, Co-Trainer und Torwarttrainer: Übernahme ehemaliger Spieler als Trainer und Torwarttrainer, deren
  Geburtsdatum sowie die jährliche Anhebung der Kompetenz bei niedrigem Landesdurchschnitt.
- Fans und Presse: Fan-Status "verhasst" sowie die Zeitungsmeldungen "... erneut ein Totalausfall" und
  "Goldkettchen und teure Autos".
- Jugendspieler (seit Version 1.46): Vertragslaufzeit von Jugendspielern, die aus der Jugend eines anderen Vereins
  geholt werden.
- Spieltag (seit Version 1.47): Übernahme der Spielweise aus dem Fenster für Auswechslungen und Taktik, wenn das
  Spiel es während einer Partie selbsttätig öffnet.
- Finanzen: Berechnung des Bankguthabens und des aktuellen Vereinsvermögens bei laufenden Geldanlagen.
- Meldungen und Ereignisse (seit Version 1.45): Wirkungen, die eine Meldung nennt, die aber nicht oder falsch
  eintraten (zum Beispiel Dauer einer Verletzung, Trennung, Führerscheinentzug), sowie Ereignisse, die wegen eines
  Fehlers nie oder fast nie ausgelost wurden; seit Version 1.48 auch Ereignisse, die abstürzen konnten, wenn
  kein Spieler ausgelost wurde. Zu jedem Eintrag nennt die Liste "Änderungen" die geschätzte Häufigkeit.
  Die Schätzungen sind aus den Lostabellen des Programms berechnet und nicht im Spiel gemessen; sie gelten unter der
  jeweils genannten Voraussetzung. Die täglichen Ereignisse betreffen nur Vereine menschlicher Manager.
Die Option ist vorausgewählt. Die Auswahl kann jederzeit geändert werden: Starten Sie das Installationsprogramm
erneut, setzen oder entfernen Sie die Option und wählen Sie "Auswahl installieren". Ohne die Option werden die Korrekturen
dieser Gruppe auf den ursprünglichen Stand zurückgesetzt; das gilt auch für die Korrekturen zu Trainern aus den
Versionen 1.41 und 1.42. Wurde die Gruppe bei einer früheren Installation abgewählt, bleibt sie bei der
Aktualisierung abgewählt, solange Sie die Option nicht selbst setzen.

5. Option "Ansprache vor dem Spiel"
-----------------------------------
Für jede Ansprache vor dem Spiel ist im Programm hinterlegt, um wie viel Prozent sie Abwehr und Angriff der
Mannschaft verändert. Die Routine, die diese Werte anwendet, war im Spiel enthalten, wurde aber nie aufgerufen. Mit
der Option wird nach einer passenden Ansprache diese Wirkung angewendet, meist 3 bis 5 Prozent, bei einzelnen
Ansprachen bis zu 15 Prozent; einige Ansprachen verschieben das Gewicht zwischen Abwehr und Angriff. Unpassende
Ansprachen bleiben ohne Abzug. Die Option verändert die Spielstärke spürbar und ist deshalb eine eigene Wahl.
Sie ist nicht vorausgewählt; ist sie bereits installiert, bleibt sie gesetzt. Sie kann jederzeit gesetzt oder
wieder entfernt werden (Installationsprogramm erneut starten, Option ändern, "Auswahl installieren"). Ohne Fenster wird
sie mit dem Schalter -MitAnsprachen installiert; ohne den Schalter wird sie zurückgesetzt.

6. Option "Spielerinfo-Optimierungen"
-------------------------------------
Die Option ändert zwei Anzeigen der Spielerinfo. Sie ist keine Fehlerkorrektur, sondern eine Erweiterung.
- Seite "Saison", Feld "Einsätze": Das Feld zeigt die Einsätze der Saison in Liga, Pokal und Europapokal zusammen und
  dahinter die Ligaspiele, zum Beispiel "30 (Liga 23)". Dafür wird das Feld in der Datei deb\\MeineDialoge.rch
  verbreitert. Ohne die Option zeigt das Feld nur die Ligaspiele.
- Tabelle "Bisherige Vereine": Einsätze und Tore zählen beim aktuellen Verein auch Pokal- und Europapokalspiele.
  Gezählt wird ab der Installation; frühere Vereine und bisherige Spiele behalten ihre Ligazahlen.
Für die Saisonzahl setzt die Option die Europapokal-Einsätze der Saison zum Saisonwechsel zurück (Korrektur eines
Zählers, der nie zurückgesetzt wurde). Das wirkt auch auf die einsatzbedingte Aufwertung schwacher Spieler, die
diesen Zähler verwendet. In laufenden Spielständen stimmt die Zahl ab dem nächsten Saisonwechsel.
Die Option ist nicht vorausgewählt; ist sie bereits installiert, bleibt sie gesetzt. Ohne Fenster wird sie mit dem
Schalter -MitSpielerinfo installiert; ohne den Schalter wird sie zurückgesetzt.

7. Option "Auf- und Abwertungen"
--------------------------------
Die Option betrifft die Bewertung der Spieler zum Saisonende und enthält zwei Teile.
- Korrektur: Die einsatzbedingte Aufwertung zählt die Europapokal-Einsätze der Saison. Der Zähler wurde aber nie
  zurückgesetzt und enthielt die Einsätze der ganzen Laufbahn. Er wird jetzt zum Saisonwechsel zurückgesetzt.
- Anpassung der Spielregel: Die Abwertung "keine Spielpraxis" zählte nur Ligaspiele (bei Spielern unter Stärke 11
  Liga und Pokal). Mit der Option zählen Liga-, Pokal- und Europapokal-Einsätze der Saison. Die Schwellen bleiben
  unverändert; es gibt dadurch weniger Abwertungen, nie mehr. Das ist keine Fehlerkorrektur.
Beide Teile betreffen nur Vereine menschlicher Manager. Alle anderen Auf- und Abwertungen (Alter, Form, Tore, Boni)
bleiben unverändert.
Die Option ist nicht vorausgewählt; ist sie bereits installiert, bleibt sie gesetzt. Ohne Fenster wird sie mit dem
Schalter -MitAufAbwertung installiert; ohne den Schalter wird sie zurückgesetzt.

8. Option "Angepasste ddraw.dll"
--------------------------------
Die Komponente steht nur für die GOG-Ausgabe zur Verfügung. Sie behebt eine Eingabeverzögerung von 2 bis 3 Sekunden
nach Mausklicks, die mit aktuellen Grafikkarten auftreten kann (festgestellt mit einer Radeon RX 6800 XT). Auf
Systemen ohne dieses Verhalten bleibt die Anpassung ohne Wirkung. Geprüft wurde sie in der 2D-Oberfläche des Spiels.
Seit Version 1.47.1 ist die Option nicht mehr vorausgewählt; ist die Anpassung bereits installiert, bleibt sie gesetzt.
Die Komponente ist nicht mit der HD-Modifikation "Anstoss 3 HD + UI Update" verträglich und sollte nicht zusammen
mit ihr verwendet werden. Wer die HD-Modifikation einrichten möchte, wählt die Option ab; die Datei ddraw.dll wird
dann auf ihren ursprünglichen Stand zurückgesetzt.
Treten nach der Installation Darstellungsfehler auf, deaktivieren Sie die Option und wählen Sie erneut "Auswahl installieren";
die Datei ddraw.dll wird dann auf ihren ursprünglichen Stand zurückgesetzt.

9. Deinstallation
-----------------
Starten Sie das Installationsprogramm und wählen Sie "Deinstallieren". Alle Änderungen an den vier Dateien werden
zurückgenommen. Zusätzlich legt das Installationsprogramm vor der ersten Änderung einer Datei eine Sicherungskopie
im selben Ordner an (Endung ".vor-patch" beziehungsweise ".vor-1.41" bei einer Installation von Patch 1.41).

10. Liga-Statistik "Tagesform"
------------------------------
Die Statistik zeigt je Mannschaft die Durchschnittsnote im letzten Spiel mit einer Nachkommastelle (Spalte "Note").
- Ein niedrigerer Wert ist besser; die Mannschaft mit der besten Durchschnittsnote steht auf Platz 1.
- Berücksichtigt werden nur Spieler, die in diesem Spiel eine Note erhalten haben. Spieler ohne Note, zum Beispiel
  nach einer späten Einwechslung, gehen nicht in den Durchschnitt ein.
- Die Statistik wird nach jedem Spieltag neu berechnet. Der Name der Seite ("Tagesform") ist unverändert.

11. Bilanz: Bankguthaben und Geldanlagen (Gruppe "Berechnung")
--------------------------------------------------------------
Ohne die Korrektur zieht das Spiel vom Bankguthaben den aktuellen Wert der Geldanlagen ab, obwohl im Vereinsvermögen
nur die eingezahlten Beträge stehen. Mit jedem Wertzuwachs einer Anlage sinkt dadurch das angezeigte Bankguthaben;
beim Auflösen steigt es um die Auszahlung und zusätzlich um den gesamten Zuwachs.
- Mit der Korrektur steht der bisher abgezogene Zuwachs sofort im Bankguthaben. Beim Auflösen einer Anlage steigt
  das Bankguthaben nur noch um die Auszahlung.
- "Aktuelles Vereinsvermögen" ist das Bankguthaben zuzüglich des aktuellen Werts der Anlagen, abzüglich der Kredite.
- Es entsteht und verschwindet kein Geld; gespeicherte Werte, Einnahmen, Ausgaben und Steuern bleiben unverändert.
- Die Zeile "Vereinsvermögen am Anfang der Saison" ist unverändert und enthält den Zuwachs der Anlagen nicht.

12. Hinweise zu Spielständen
----------------------------
- Vorhandene Spielstände bleiben verwendbar. Die Korrekturen wirken ab dem jeweils nächsten Ereignis, überwiegend
  ab dem nächsten Saisonwechsel. Wann eine Korrektur im Einzelnen wirkt, steht in der Liste "Änderungen" beziehungsweise
  in der Datei CHANGELOG.txt beim jeweiligen Eintrag.
- Bereits fehlerhaft gespeicherte Statistikwerte werden nicht nachträglich berichtigt.
- Die installierte Fassung ist an der Versionsangabe des Spiels (<<EXE_VERSION>>) erkennbar.

13. Installation zusammen mit "Balancing Patch" 0.4
---------------------------------------------------
"Balancing Patch" und "Anstoss 3 HD + UI Update" sind Modifikationen von Seeler1234 aus dem Forum der
Anstoss-Jünger. "Balancing Patch" ändert Spielregeln; beide sind kein Teil dieses Patches und wurden nicht mit ihrem
Autor abgestimmt. Das Installationsprogramm erkennt die Programmdatei von "Balancing Patch" in Version 0.4.
- Reihenfolge: zuerst "Balancing Patch" einrichten, danach diesen Patch installieren.
- Die Deinstallation dieses Patches stellt die Programmdatei von "Balancing Patch" wieder her.
- Die Stellen beider Änderungssätze überschneiden sich nicht. Die Kombinationen mit "Balancing Patch", mit der
  HD-Modifikation "Anstoss 3 HD + UI Update" 1.0.12 und mit beiden wurden mit Version 1.47.1 im Spiel getestet; die
  Korrekturen aus den Versionen 1.48 bis 1.50 sind in diesen Kombinationen nicht im Spiel geprüft. Tests über viele
  Saisons stehen aus.
- "Balancing Patch" schaltet die Abnutzung bei zu häufigen Ansprachen ab; mit der Option "Ansprache vor dem
  Spiel" ist daher jede passende Ansprache wirksam.
- "Balancing Patch" ändert die Routine der Auf- und Abwertungen an anderer Stelle als die Option "Auf- und
  Abwertungen" (644 Bytes entfernt); das Zusammenspiel beider Änderungen wurde nicht geprüft.
- Das Fenster zeigt unter dem Installationsordner, welche der beiden Modifikationen im gewählten Ordner erkannt wurde.
- Bei anderen Versionen der Modifikation prüft das Installationsprogramm jede Stelle einzeln; es ändert nichts,
  wenn eine Stelle einen unbekannten Inhalt hat, und meldet andernfalls eine abweichende Prüfsumme.
'''


def main():
    exe_ids = [pid for e in EINTRAEGE for pid in e['ids'] if pid not in RCH_IDS and e.get('ziel') not in ('ddraw', 'saq')]
    assert sorted(exe_ids) == sorted(set(a3patch.TARGETS[EXE_SHA]) - KANDIDATEN), 'EINTRAEGE und a3patch.py passen nicht zusammen'
    assert sorted(RCH_IDS) == sorted(a3patch.TARGETS[RCH_SHA]) and sorted(DDRAW_IDS) == sorted(a3patch.TARGETS[DDRAW_SHA])
    exe = sites(EXE_SHA, exe_ids)
    rch = sites(RCH_SHA, RCH_IDS)
    dd = sites(DDRAW_SHA, DDRAW_IDS, lambda pid: 'B')
    assert {g for _, g, *_ in rch} == {'B', 'S'}
    assert {g for _, g, *_ in exe} == set(EXE_GRUPPEN)
    # checksum of anstoss3.exe for every choice of the options L, A, S, W (B always, E with S or W)
    exe_data = {(l, a, s_, w): patched('anstoss3.exe', EXE_SHA, exe, letters(l, a, s_, w))
                for l in (0, 1) for a in (0, 1) for s_ in (0, 1) for w in (0, 1)}
    exe_sums = [('', EXE_SHA)] + [(letters(*k), sha256(d)) for k, d in sorted(exe_data.items())]
    assert len({sha for _, sha in exe_sums}) == 17
    exe_voll, exe_ohne = exe_data[1, 0, 0, 0], exe_data[0, 0, 0, 0]     # preselected: B and L
    exe_voll_a, exe_ohne_a = exe_data[1, 1, 0, 0], exe_data[0, 1, 0, 0]
    if os.path.exists(BAL_EXE):             # optional check: every site has its original content in the mod's file
        bal = open(BAL_EXE, 'rb').read()
        assert sha256(bal) == BAL_SHA, 'build/balancing-0.4/anstoss3.exe ist nicht die erwartete Fassung'
        for pid, _, off, alt, _, new in exe:
            assert bal[off:off + len(new) // 2] == bytes.fromhex(alt[0]), ('Balancing', pid, hex(off))
        print(f'  {BAL_NAME}: alle {len(exe)} Stellen im Originalzustand')
    else:
        print(f'  {BAL_NAME}: nicht geprüft (build/balancing-0.4/anstoss3.exe fehlt)')
    rch_neu = patched(os.path.join('deb', 'MeineDialoge.rch'), RCH_SHA, rch, 'B')
    rch_neu_s = patched(os.path.join('deb', 'MeineDialoge.rch'), RCH_SHA, rch, 'BS')
    dd_neu = patched('ddraw.dll', DDRAW_SHA, dd)
    saq_alt, saq_neu, saq_texte = saq_build()
    ps = (TEMPLATE
          .replace('<<VERSION>>', VERSION)
          .replace('<<EXE_ORIGINAL>>', EXE_SHA).replace('<<EXE_STELLEN>>', ps_sites(exe))
          .replace('<<EXE_SUMMEN>>', ps_sums(EXE_GRUPPEN, exe_sums))
          .replace('<<RCH_SUMMEN>>', ps_sums('BS', [('', RCH_SHA), ('B', sha256(rch_neu)), ('BS', sha256(rch_neu_s))]))
          .replace('<<MODULE>>', window_modules())
          .replace('<<BAL_NAME>>', BAL_NAME).replace('<<EXE_BALANCING>>', BAL_SHA)
          .replace('<<HD_SHA>>', HD_SHA).replace('<<HD_VERSION>>', HD_VERSION).replace('<<MOD_AUTOR>>', MOD_AUTOR)
          .replace('<<RCH_STELLEN>>', ps_sites(rch))
          .replace('<<DD_ORIGINAL>>', DDRAW_SHA).replace('<<DD_FERTIG>>', sha256(dd_neu))
          .replace('<<DD_STELLEN>>', ps_sites(dd))
          .replace('<<SAQ_ORIGINAL>>', sha256(saq_alt)).replace('<<SAQ_FERTIG>>', sha256(saq_neu))
          .replace('<<SAQ_TEXTE>>', ps_texte(saq_texte))
          .replace('<<EINTRAEGE>>', window_entries()))
    assert '<<' not in ps
    for bad in '„“‚‘’':                     # would end or start a string in Windows PowerShell
        assert bad not in ps, bad
    os.makedirs(OUT, exist_ok=True)
    name = f'Anstoss3-Patch-{VERSION}'
    with open(os.path.join(OUT, name + '.ps1'), 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write(ps)                         # BOM: Windows PowerShell 5.1 reads umlauts correctly only with it
    with open(os.path.join(OUT, name + '.cmd'), 'w', encoding='ascii', newline='\r\n') as f:
        f.write('@echo off\n'
                f'rem ANSTOSS 3 - Inoffizieller Patch {VERSION}: startet das Installationsprogramm\n'
                f'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0{name}.ps1" %*\n'
                'if errorlevel 1 pause\n')
    with open(os.path.join(OUT, 'LIESMICH.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write(LIESMICH.replace('<<VERSION>>', VERSION).replace('<<EXE_VERSION>>', EXE_VERSION))
    with open(os.path.join(OUT, 'CHANGELOG.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write(changelog())
    files = [name + '.cmd', name + '.ps1', 'LIESMICH.txt', 'CHANGELOG.txt']
    with zipfile.ZipFile(os.path.join(OUT, name + '.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in files:
            z.write(os.path.join(OUT, fn), fn)
    # reference files for tools/patch_test.ps1 (build/ is not part of the repository)
    os.makedirs(REF, exist_ok=True)
    for fn, data in (('anstoss3.exe', exe_voll), ('anstoss3-ohne-spiellogik.exe', exe_ohne),
                     ('anstoss3-mit-ansprache.exe', exe_voll_a),
                     ('anstoss3-ohne-spiellogik-mit-ansprache.exe', exe_ohne_a),
                     ('anstoss3-mit-spielerinfo.exe', exe_data[1, 0, 1, 0]),
                     ('anstoss3-mit-aufabwertung.exe', exe_data[1, 0, 0, 1]),
                     ('anstoss3-mit-allem.exe', exe_data[1, 1, 1, 1]),
                     ('MeineDialoge-spielerinfo.rch', rch_neu_s),
                     ('MeineDialoge.rch', rch_neu), ('ddraw.dll', dd_neu), ('Ereignis.saq', saq_neu)):
        with open(os.path.join(REF, fn), 'wb') as f:
            f.write(data)
    n_l = len({pid for pid, g, *_ in exe if g == 'L'})
    n_a = len({pid for pid, g, *_ in exe if g in 'ASWE'})
    print(f'Patch {VERSION}: {len(exe)} Stellen in anstoss3.exe ({len(exe_ids)} Korrekturen, davon {n_l} Berechnung, '
          f'{n_a} in eigenen Optionen), '
          f'{len(rch)} in deb\\MeineDialoge.rch, {len(dd)} in ddraw.dll -> {OUT}')
    print(f'  mit Ansprache: mit Spiellogik {sha256(exe_voll_a)[:8]}, ohne {sha256(exe_ohne_a)[:8]}; mit Spielerinfo '
          f'{sha256(exe_data[1, 0, 1, 0])[:8]}, mit Auf-/Abwertung {sha256(exe_data[1, 0, 0, 1])[:8]}, mit allem '
          f'{sha256(exe_data[1, 1, 1, 1])[:8]}; MeineDialoge.rch mit Spielerinfo {sha256(rch_neu_s)[:8]}')
    print(f'  anstoss3.exe mit Spiellogik {sha256(exe_voll)[:8]}, ohne {sha256(exe_ohne)[:8]}; '
          f'MeineDialoge.rch {sha256(rch_neu)[:8]}; ddraw.dll {sha256(dd_neu)[:8]}; '
          f'Ereignis.saq {sha256(saq_neu)[:8]} ({len(saq_texte)} Texte, {len(EINTRAEGE)} Einträge)')


TEMPLATE = r'''# ANSTOSS 3 - Inoffizieller Patch <<VERSION>>
# Erzeugt von tools/patch_bauen.py - nicht von Hand ändern.
# Enthält keine Spieldateien: Es werden nur einzelne Stellen der vorhandenen Dateien geändert (mit Prüfung des alten Inhalts).
#   Fenster:       Anstoss3-Patch-<<VERSION>>.cmd starten
#   ohne Fenster:  -Still -Ordner "<Installationsordner>" [-OhneSpiellogik] [-MitAnsprachen] [-MitSpielerinfo]
#                  [-MitAufAbwertung] [-Ddraw] [-Entfernen]
#   Prüfhilfe:     -Probe "<bild.png>" baut das Fenster unsichtbar, meldet den erkannten Zustand und ändert nichts;
#                  mit -ProbeEintrag <Nr> wird stattdessen die Liste der Änderungen dieses Moduls (ab 0) als Bild gespeichert
param([string]$Ordner = '', [switch]$Still, [switch]$Ddraw, [switch]$OhneSpiellogik, [switch]$MitAnsprachen, [switch]$MitSpielerinfo, [switch]$MitAufAbwertung, [switch]$Entfernen, [string]$Probe = '', [int]$ProbeEintrag = -1)
$ErrorActionPreference = 'Stop'
$Version = '<<VERSION>>'
$GogId = '1886141726'

# Gruppe einer Stelle: B = optische Änderungen (immer), L = Berechnungskorrekturen und -änderungen (abwählbar),
# eigene Optionen (nicht vorausgewählt): A = »Ansprache vor dem Spiel«, S = »Spielerinfo-Optimierungen«,
# W = »Auf- und Abwertungen«; E = gemeinsame Stellen von S und W (installiert, sobald eine der beiden gewählt ist).
# Alt: zulässige bisherige Inhalte einer Stelle; der erste ist der Originalzustand (Version 1.40), AltName nennt die Fassungen.
# Summen: Prüfsumme der Datei je Sollzustand der Gruppen (in der Reihenfolge von Gruppen).
$Exe = @{
    Datei = 'anstoss3.exe'; Sicherungen = @('anstoss3.exe.vor-patch', 'anstoss3.exe.vor-1.41')
    Gruppen = @('B', 'L', 'A', 'S', 'W', 'E')
    Summen = @{
<<EXE_SUMMEN>>
    }
    # Bekannte Ausgangsfassungen: Prüfsumme der Datei, wenn alle Stellen im Originalzustand sind. Name leer = Version 1.40.
    Basen = @(
        @{ Name = ''; Summe = '<<EXE_ORIGINAL>>' }
        @{ Name = '<<BAL_NAME>>'; Summe = '<<EXE_BALANCING>>' }
    )
    Stellen = @(
<<EXE_STELLEN>>
    )
}
$Rch = @{
    Datei = 'deb\MeineDialoge.rch'; Sicherungen = @('deb\MeineDialoge.rch.vor-patch')
    Gruppen = @('B', 'S')
    Summen = @{
<<RCH_SUMMEN>>
    }
    Stellen = @(
<<RCH_STELLEN>>
    )
}
$Dd = @{
    Datei = 'ddraw.dll'; Sicherungen = @('ddraw.dll.vor-patch', 'ddraw.dll.vor-1.41')
    Gruppen = @('B')
    Summen = @{
        'original' = '<<DD_ORIGINAL>>'
        'neu' = '<<DD_FERTIG>>'
    }
    Stellen = @(
<<DD_STELLEN>>
    )
}
# Bekannte Fassungen der HD-Modifikation »Anstoss 3 HD + UI Update«: Prüfsumme ihrer Datei A3HD.dll -> Version.
$HdVersionen = @{
    '<<HD_SHA>>' = '<<HD_VERSION>>'
}
# Textdatei der Ereignisse: 20 Texte mit altem und neuem Wortlaut (Bytes in Windows-1252, hexadezimal).
# Das Spiel lädt die Datei nur mit unveränderter Länge; die neuen Texte sind zusammen genauso lang wie die alten.
$Saq = @{
    Datei = 'texte\Ereignis.saq'; Sicherungen = @('texte\Ereignis.saq.vor-patch')
    Summen = @{
        'original' = '<<SAQ_ORIGINAL>>'
        'neu' = '<<SAQ_FERTIG>>'
    }
    Texte = @(
<<SAQ_TEXTE>>
    )
}
# Module des Fensters: Key = Gruppe der Stellen (D = ddraw.dll); B ist das Grundpaket und nicht abwählbar.
$Module = @(
<<MODULE>>
)
# Einträge für die Listen der Änderungen, in der Reihenfolge der Fehlerarten. Modul: Schlüssel der Module, die den
# Eintrag zeigen.
$Eintraege = @(
<<EINTRAEGE>>
)

function HexZuBytes([string]$h) {
    $b = New-Object byte[] ($h.Length / 2)
    for ($i = 0; $i -lt $b.Length; $i++) { $b[$i] = [Convert]::ToByte($h.Substring(2 * $i, 2), 16) }
    return ,$b
}
function Gleich([byte[]]$b, [int]$off, [byte[]]$x) {
    if ($off + $x.Length -gt $b.Length) { return $false }
    for ($i = 0; $i -lt $x.Length; $i++) { if ($b[$off + $i] -ne $x[$i]) { return $false } }
    return $true
}
function Pruefsumme([string]$pfad) { return (Get-FileHash -LiteralPath $pfad -Algorithm SHA256).Hash.ToUpper() }

# Inhalt einer Stelle: -1 = neu, 0 = original, 1.. = früherer Inhalt (Index in Alt), -2 = fremd
function StandNr([byte[]]$b, $s) {
    if (Gleich $b $s.Offset (HexZuBytes $s.Neu)) { return -1 }
    for ($i = 0; $i -lt $s.Alt.Count; $i++) { if (Gleich $b $s.Offset (HexZuBytes $s.Alt[$i])) { return $i } }
    return -2
}
# Ausgangsfassung einer Datei: alle Stellen im Speicher auf den Originalzustand setzen und die Prüfsumme mit den
# bekannten Ausgangsfassungen vergleichen. Stimmt sie, besteht die Datei genau aus dieser Fassung und den Stellen des Patches.
function Grundlage([byte[]]$b, $def) {
    if (-not $def.Basen) { return $null }
    $u = New-Object byte[] $b.Length
    [Array]::Copy($b, 0, $u, 0, $b.Length)
    foreach ($s in $def.Stellen) { $x = HexZuBytes $s.Alt[0]; if (($s.Offset + $x.Length) -le $u.Length) { [Array]::Copy($x, 0, $u, $s.Offset, $x.Length) } }
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $h = [BitConverter]::ToString($sha.ComputeHash($u)).Replace('-', '') } finally { $sha.Dispose() }
    foreach ($ba in $def.Basen) { if ($ba.Summe -eq $h) { return $ba } }
    return $null
}
function Einordnen($z) {
    if ($z.Original -eq $z.Gesamt) { return 'original' }
    if ($z.Neu -eq $z.Gesamt) { return 'fertig' }
    return 'teilweise'
}

# Zustand einer Datei und ihrer Gruppen: fehlt | original | fertig | teilweise | fremd
# Vorversion: Fassung des Patches, die an einem früheren Inhalt erkannt wurde (zum Beispiel 1.42).
function Zustand([string]$ordner, $def) {
    $r = @{ Status = 'fehlt'; Original = 0; Neu = 0; Frueher = 0; Gesamt = 0; Vorversion = ''; Mod = ''; Gruppe = @{} }
    foreach ($g in $def.Gruppen) { $r.Gruppe[$g] = @{ Status = 'fehlt'; Original = 0; Neu = 0; Frueher = 0; Gesamt = 0 } }
    if (-not $ordner) { return $r }
    $pfad = Join-Path $ordner $def.Datei
    if (-not (Test-Path -LiteralPath $pfad -PathType Leaf)) { return $r }
    $b = [IO.File]::ReadAllBytes($pfad)
    $fremd = 0
    foreach ($s in $def.Stellen) {
        $g = $r.Gruppe[$s.Gruppe]
        $g.Gesamt++; $r.Gesamt++
        $nr = StandNr $b $s
        if ($nr -eq -1) { $g.Neu++; $r.Neu++ }
        elseif ($nr -eq 0) { $g.Original++; $r.Original++ }
        elseif ($nr -gt 0) { $g.Frueher++; $r.Frueher++; if ($s.AltName) { $r.Vorversion = $s.AltName[$nr] } }
        else { $fremd++ }
    }
    if ($fremd -gt 0) {
        $r.Status = 'fremd'
        foreach ($g in $def.Gruppen) { $r.Gruppe[$g].Status = 'fremd' }
        return $r
    }
    $r.Status = Einordnen $r
    foreach ($g in $def.Gruppen) { $r.Gruppe[$g].Status = Einordnen $r.Gruppe[$g] }
    $ba = Grundlage $b $def
    if ($ba) { $r.Mod = $ba.Name }
    return $r
}

# Setzt die Stellen jeder Gruppe auf den Sollzustand ($soll: Gruppe -> 'neu' oder 'original').
# Gibt eine Meldung zurück, wirft bei Fehlern. $sichern: vor der ersten Änderung eine Sicherungskopie anlegen.
function Anwenden([string]$ordner, $def, $soll, [bool]$sichern) {
    $pfad = Join-Path $ordner $def.Datei
    $b = [IO.File]::ReadAllBytes($pfad)
    $hin = 0; $weg = 0
    foreach ($s in $def.Stellen) {
        $nr = StandNr $b $s
        if ($nr -eq -2) { throw "$($def.Datei): Unerwarteter Inhalt an Position 0x$('{0:X}' -f $s.Offset) ($($s.Name)). Die Datei wurde nicht verändert." }
        if ($soll[$s.Gruppe] -eq 'neu') {
            if ($nr -eq -1) { continue }
            $nach = HexZuBytes $s.Neu; $hin++
        } else {
            if ($nr -eq 0) { continue }
            $nach = HexZuBytes $s.Alt[0]; $weg++
        }
        [Array]::Copy($nach, 0, $b, $s.Offset, $nach.Length)
    }
    if (($hin + $weg) -eq 0) { return "$($def.Datei): Keine Änderung erforderlich." }
    $vorhanden = $false
    foreach ($name in $def.Sicherungen) { if (Test-Path -LiteralPath (Join-Path $ordner $name)) { $vorhanden = $true } }
    if ($sichern -and -not $vorhanden) { Copy-Item -LiteralPath $pfad -Destination (Join-Path $ordner $def.Sicherungen[0]) }
    $attr = [IO.File]::GetAttributes($pfad)                      # schreibgeschützte Datei: Schutz für das Schreiben aufheben
    $schutz = [bool]($attr -band [IO.FileAttributes]::ReadOnly)
    if ($schutz) { [IO.File]::SetAttributes($pfad, ($attr -band (-bnot [IO.FileAttributes]::ReadOnly))) }
    try { [IO.File]::WriteAllBytes($pfad, $b) } finally { if ($schutz) { [IO.File]::SetAttributes($pfad, $attr) } }
    $teile = @()
    if ($hin -gt 0) { $teile += "$hin Änderungen übernommen" }
    if ($weg -gt 0) { $teile += "$weg Änderungen zurückgenommen" }
    $was = $teile -join ', '
    $schluessel = @(foreach ($g in $def.Gruppen) { $soll[$g] }) -join '/'
    if ((Pruefsumme $pfad) -eq $def.Summen[$schluessel]) { return "$($def.Datei): $was, Prüfsumme bestätigt." }
    $ba = Grundlage ([IO.File]::ReadAllBytes($pfad)) $def
    if ($ba -and $ba.Name) { return "$($def.Datei): $was, Prüfsumme bestätigt (Ausgangsfassung: $($ba.Name))." }
    return "$($def.Datei): $was. Die Prüfsumme der Datei weicht vom Referenzwert ab (abweichende Ausgabe); die geänderten Stellen wurden einzeln geprüft."
}

# ---------- Textdatei texte\Ereignis.saq ----------
# Aufbau: 4 Bytes Länge, 4 Bytes Anzahl, dann die Texte (durch 0 getrennt); jedes Byte ist mit dem vorigen gespeicherten
# Byte verknüpft (XOR), das erste mit dem unteren Byte der Länge.
function SaqLesen([string]$pfad) {
    $d = [IO.File]::ReadAllBytes($pfad)
    if ($d.Length -lt 8) { return $null }
    $n = [BitConverter]::ToInt32($d, 0)
    if ($n -le 0 -or (8 + $n) -gt $d.Length) { return $null }
    $p = New-Object byte[] $n
    $key = $n -band 0xFF
    for ($i = 0; $i -lt $n; $i++) { $c = $d[8 + $i]; $p[$i] = $c -bxor $key; $key = $c }
    $anf = New-Object 'System.Collections.Generic.List[int]'
    $anf.Add(0)
    for ($i = 0; $i -lt $n; $i++) { if ($p[$i] -eq 0) { $anf.Add($i + 1) } }
    return @{ Roh = $d; Klar = $p; Anfang = $anf; Laenge = $n }
}
# Stand eines Textes: -1 = neu, 0 = original, -2 = fremd
function SaqStandNr($s, $t) {
    if ($t.Nr -ge $s.Anfang.Count) { return -2 }
    $a = $s.Anfang[$t.Nr - 1]; $l = $s.Anfang[$t.Nr] - 1 - $a
    foreach ($paar in @(@(-1, $t.Neu), @(0, $t.Alt))) {
        $x = HexZuBytes $paar[1]
        if ($x.Length -eq $l -and (Gleich $s.Klar $a $x)) { return $paar[0] }
    }
    return -2
}
function SaqZustand([string]$ordner) {
    $r = @{ Status = 'fehlt'; Original = 0; Neu = 0; Gesamt = $Saq.Texte.Count }
    if (-not $ordner) { return $r }
    $pfad = Join-Path $ordner $Saq.Datei
    if (-not (Test-Path -LiteralPath $pfad -PathType Leaf)) { return $r }
    $summe = Pruefsumme $pfad
    if ($summe -eq $Saq.Summen['original']) { $r.Status = 'original'; $r.Original = $r.Gesamt; return $r }
    if ($summe -eq $Saq.Summen['neu']) { $r.Status = 'fertig'; $r.Neu = $r.Gesamt; return $r }
    $s = SaqLesen $pfad
    if ($null -eq $s) { $r.Status = 'fremd'; return $r }
    foreach ($t in $Saq.Texte) {
        $nr = SaqStandNr $s $t
        if ($nr -eq -1) { $r.Neu++ } elseif ($nr -eq 0) { $r.Original++ } else { $r.Status = 'fremd'; return $r }
    }
    $r.Status = Einordnen $r
    return $r
}
# Setzt alle 20 Texte auf den Sollzustand ('neu' oder 'original'). Gibt eine Meldung zurück, wirft bei Fehlern.
function SaqAnwenden([string]$ordner, [string]$soll, [bool]$sichern) {
    $pfad = Join-Path $ordner $Saq.Datei
    $s = SaqLesen $pfad
    if ($null -eq $s) { throw "$($Saq.Datei): Unerwarteter Aufbau. Die Datei wurde nicht verändert." }
    $aus = New-Object System.IO.MemoryStream
    $pos = 0; $n = 0
    foreach ($t in ($Saq.Texte | Sort-Object { $_.Nr })) {
        $nr = SaqStandNr $s $t
        if ($nr -eq -2) { throw "$($Saq.Datei): Text $($t.Nr) hat einen unerwarteten Wortlaut. Die Datei wurde nicht verändert." }
        $a = $s.Anfang[$t.Nr - 1]; $e = $s.Anfang[$t.Nr] - 1
        $aus.Write($s.Klar, $pos, $a - $pos)
        if ($soll -eq 'neu') { $x = HexZuBytes $t.Neu; if ($nr -ne -1) { $n++ } } else { $x = HexZuBytes $t.Alt; if ($nr -ne 0) { $n++ } }
        $aus.Write($x, 0, $x.Length)
        $pos = $e
    }
    $aus.Write($s.Klar, $pos, $s.Laenge - $pos)
    if ($n -eq 0) { return "$($Saq.Datei): Keine Änderung erforderlich." }
    $p = $aus.ToArray()
    if ($p.Length -ne $s.Laenge) { throw "$($Saq.Datei): Die Länge der Texte würde sich ändern. Die Datei wurde nicht verändert." }
    $b = New-Object byte[] $s.Roh.Length
    [Array]::Copy($s.Roh, 0, $b, 0, $s.Roh.Length)
    $key = $s.Laenge -band 0xFF
    for ($i = 0; $i -lt $p.Length; $i++) { $key = $p[$i] -bxor $key; $b[8 + $i] = $key }
    $vorhanden = $false
    foreach ($name in $Saq.Sicherungen) { if (Test-Path -LiteralPath (Join-Path $ordner $name)) { $vorhanden = $true } }
    if ($sichern -and -not $vorhanden) { Copy-Item -LiteralPath $pfad -Destination (Join-Path $ordner $Saq.Sicherungen[0]) }
    $attr = [IO.File]::GetAttributes($pfad)
    $schutz = [bool]($attr -band [IO.FileAttributes]::ReadOnly)
    if ($schutz) { [IO.File]::SetAttributes($pfad, ($attr -band (-bnot [IO.FileAttributes]::ReadOnly))) }
    try { [IO.File]::WriteAllBytes($pfad, $b) } finally { if ($schutz) { [IO.File]::SetAttributes($pfad, $attr) } }
    if ($soll -eq 'neu') { $was = "$n Texte berichtigt" } else { $was = "$n Texte zurückgesetzt" }
    if ((Pruefsumme $pfad) -eq $Saq.Summen[$soll]) { return "$($Saq.Datei): $was, Prüfsumme bestätigt." }
    return "$($Saq.Datei): $was. Die Prüfsumme der Datei weicht vom Referenzwert ab (abweichende Ausgabe); die Texte wurden einzeln geprüft."
}
function SaqText($z) {
    switch ($z.Status) {
        'fehlt'     { 'texte\Ereignis.saq: Nicht vorhanden. Die Meldungstexte bleiben unverändert.' }
        'original'  { 'texte\Ereignis.saq: Originalfassung.' }
        'fertig'    { 'texte\Ereignis.saq: Die 20 berichtigten Meldungstexte sind installiert.' }
        'teilweise' { 'texte\Ereignis.saq: Die berichtigten Meldungstexte sind unvollständig installiert.' }
        default     { 'texte\Ereignis.saq: Abweichende Fassung, wird nicht verändert. Die Meldungstexte bleiben unverändert.' }
    }
}

$KeinZugriff = "Auf den Installationsordner kann nicht schreibend zugegriffen werden. Bitte starten Sie die Datei Anstoss3-Patch-$Version.cmd über das Kontextmenü mit der Option »Als Administrator ausführen«."
$OptionName = @{ A = 'Ansprache vor dem Spiel'; S = 'Spielerinfo-Optimierungen'; W = 'Auf- und Abwertungen' }
function FehlerText($fehler) {
    $e = $fehler.Exception
    while ($e.InnerException) { $e = $e.InnerException }
    if ($e -is [System.UnauthorizedAccessException]) { return $KeinZugriff }
    return "Fehler: $($e.Message)"
}

function SpielLaeuft { return [bool](Get-Process -Name 'anstoss3' -ErrorAction SilentlyContinue) }

function SpielSuchen {
    $k = New-Object System.Collections.ArrayList
    foreach ($key in "HKLM:\SOFTWARE\WOW6432Node\GOG.com\Games\$GogId", "HKLM:\SOFTWARE\GOG.com\Games\$GogId") {
        try { $p = (Get-ItemProperty -LiteralPath $key -ErrorAction Stop).path; if ($p) { [void]$k.Add($p) } } catch {}
    }
    foreach ($root in 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall') {
        try {
            foreach ($e in Get-ChildItem -LiteralPath $root -ErrorAction Stop) {
                $v = Get-ItemProperty -LiteralPath $e.PSPath -ErrorAction SilentlyContinue
                if ($v -and $v.DisplayName -match 'ANSTOSS 3' -and $v.InstallLocation) { [void]$k.Add($v.InstallLocation) }
            }
        } catch {}
    }
    if ($PSScriptRoot) { [void]$k.Add($PSScriptRoot); [void]$k.Add((Split-Path -Parent $PSScriptRoot)) }
    $unter = 'GOG Games\ANSTOSS 3', 'GOG Galaxy\Games\ANSTOSS 3', 'Program Files (x86)\GOG Galaxy\Games\ANSTOSS 3', 'Program Files (x86)\GOG.com\ANSTOSS 3',
             'Games\ANSTOSS 3', 'Spiele\ANSTOSS 3', 'Program Files (x86)\Ascaron\Anstoss 3', 'Ascaron\Anstoss 3', 'Anstoss 3'
    foreach ($d in [IO.DriveInfo]::GetDrives()) {
        if ($d.DriveType -ne 'Fixed' -or -not $d.IsReady) { continue }
        foreach ($u in $unter) { [void]$k.Add((Join-Path $d.Name $u)) }
    }
    foreach ($p in $k) {
        $p = "$p".Trim().TrimEnd('\')
        if ($p -and (Test-Path -LiteralPath (Join-Path $p 'anstoss3.exe') -PathType Leaf)) { return $p }
    }
    return ''
}

# Eigene Zeilen für die beiden Modifikationen anderer Autoren. Balancing Patch: an der Ausgangsfassung der anstoss3.exe
# erkannt. HD-Modifikation: an ihrer Datei A3HD.dll erkannt (Version an der Prüfsumme der Datei).
function BalText($z) {
    if ($z.Mod) { return "Erkannter Balancing Patch (von <<MOD_AUTOR>>): Version $($z.Mod.Replace('Balancing Patch ', ''))" }
    return 'Erkannter Balancing Patch (von <<MOD_AUTOR>>): keiner'
}
function HdText([string]$ordner) {
    if (-not $ordner) { return 'Erkannte HD-Mod (von <<MOD_AUTOR>>): keine' }
    $pfad = Join-Path $ordner 'A3HD.dll'
    if (-not (Test-Path -LiteralPath $pfad -PathType Leaf)) { return 'Erkannte HD-Mod (von <<MOD_AUTOR>>): keine' }
    $v = $HdVersionen[(Pruefsumme $pfad)]
    if ($v) { return "Erkannte HD-Mod (von <<MOD_AUTOR>>): Version $v" }
    return 'Erkannte HD-Mod (von <<MOD_AUTOR>>): vorhanden, Version nicht bekannt'
}
function ExeText($z) {
    if ($z.Status -eq 'fehlt') { return 'anstoss3.exe: Die Datei wurde im angegebenen Ordner nicht gefunden.' }
    if ($z.Status -eq 'fremd') { return 'anstoss3.exe: Unbekannte Dateifassung. Der Patch setzt Version 1.40 voraus; die Datei wird nicht verändert.' }
    if ($z.Status -eq 'original') { return 'anstoss3.exe: Version 1.40, Fehler-Patch nicht installiert.' }
    $l = $z.Gruppe['L']
    $mitA = ''
    $da = @(foreach ($g in 'A', 'S', 'W') { if ($z.Gruppe[$g].Status -eq 'fertig') { "»$($OptionName[$g])«" } })
    $halb = @(foreach ($g in 'A', 'S', 'W') { if ($z.Gruppe[$g].Status -eq 'teilweise') { "»$($OptionName[$g])«" } })
    if ($da.Count -gt 0) { $mitA += " Installierte Optionen: $($da -join ', ')." }
    if ($halb.Count -gt 0) { $mitA += " Unvollständig installiert: $($halb -join ', ')." }
    if ($z.Gruppe['B'].Status -eq 'fertig') {
        if ($l.Status -eq 'fertig') { return "anstoss3.exe: Patch $Version ist installiert, einschließlich der Berechnungskorrekturen und -änderungen.$mitA" }
        if ($l.Status -eq 'original') { return "anstoss3.exe: Patch $Version ist installiert, ohne die Berechnungskorrekturen und -änderungen.$mitA" }
        return "anstoss3.exe: Patch $Version ist installiert; die Berechnungskorrekturen und -änderungen sind unvollständig ($($l.Neu) von $($l.Gesamt) Änderungen).$mitA"
    }
    if ($z.Vorversion) { return "anstoss3.exe: Patch $($z.Vorversion) ist installiert ($($z.Neu) von $($z.Gesamt) Änderungen der Version $Version). »Auswahl installieren« aktualisiert auf Version $Version." }
    return "anstoss3.exe: Der Patch ist unvollständig installiert ($($z.Neu) von $($z.Gesamt) Änderungen). Mit »Auswahl installieren« wird Version $Version vollständig installiert."
}
function RchText($z) {
    switch ($z.Status) {
        'fehlt'     { 'deb\MeineDialoge.rch: Nicht vorhanden. Die Spaltenüberschrift der Tagesform bleibt »Form«.' }
        'original'  { 'deb\MeineDialoge.rch: Originalfassung.' }
        'fertig'    { 'deb\MeineDialoge.rch: Alle Anpassungen sind installiert (Überschrift der Tagesform, Feld »Einsätze« der Spielerinfo).' }
        'teilweise' { 'deb\MeineDialoge.rch: Angepasst (ohne das breitere Feld »Einsätze« der Option »Spielerinfo-Optimierungen« oder unvollständig).' }
        default     { 'deb\MeineDialoge.rch: Unbekannte Fassung, wird nicht verändert. Die Spaltenüberschrift der Tagesform bleibt »Form«.' }
    }
}
function DdText($z) {
    switch ($z.Status) {
        'fehlt'     { 'ddraw.dll: Nicht vorhanden. Die Komponente steht nur für die GOG-Ausgabe zur Verfügung.' }
        'original'  { 'ddraw.dll: Originalfassung der GOG-Ausgabe.' }
        'fertig'    { 'ddraw.dll: Die Anpassung ist installiert.' }
        'teilweise' { 'ddraw.dll: Die Anpassung ist unvollständig installiert.' }
        default     { 'ddraw.dll: Unbekannte Dateifassung; die Datei wird nicht verändert.' }
    }
}
function Geaendert($z) { return ($z.Status -eq 'fertig' -or $z.Status -eq 'teilweise') }
# Spiellogik bei einer früheren Installation abgewählt: Patch vorhanden, Gruppe vollständig im Originalzustand
function LogikAbgewaehlt($z) {
    if ($z.Status -ne 'teilweise' -and $z.Status -ne 'fertig') { return $false }
    $b = $z.Gruppe['B']
    return (($b.Neu + $b.Frueher) -gt 0 -and $z.Gruppe['L'].Status -eq 'original')
}

# Führt Installation oder Deinstallation aus und gibt die Meldungen zurück.
# $wahl: gewählte Module (L, A, S, W, D -> $true / $false).
function Ausfuehren([string]$ordner, $wahl, [bool]$entfernen) {
    $m = New-Object System.Collections.ArrayList
    if (SpielLaeuft) { throw 'ANSTOSS 3 wird derzeit ausgeführt. Bitte beenden Sie das Spiel und wiederholen Sie den Vorgang.' }
    $ze = Zustand $ordner $Exe; $zr = Zustand $ordner $Rch; $zd = Zustand $ordner $Dd; $zs = SaqZustand $ordner
    if ($ze.Status -eq 'fehlt') { throw 'Im angegebenen Ordner wurde keine anstoss3.exe gefunden.' }
    if ($ze.Status -eq 'fremd') { throw 'Die Datei anstoss3.exe entspricht nicht Version 1.40 oder wurde anderweitig verändert. Es wurden keine Änderungen vorgenommen.' }
    $an = @{ B = 'neu' }
    $aus = @{ B = 'original'; L = 'original'; A = 'original'; S = 'original'; W = 'original'; E = 'original' }
    if ($entfernen) {
        [void]$m.Add((Anwenden $ordner $Exe $aus $false))
        if (Geaendert $zr) { [void]$m.Add((Anwenden $ordner $Rch $aus $false)) }
        if (Geaendert $zd) { [void]$m.Add((Anwenden $ordner $Dd $aus $false)) }
        if (Geaendert $zs) { [void]$m.Add((SaqAnwenden $ordner 'original' $false)) }
        [void]$m.Add('Die Deinstallation ist abgeschlossen.')
    } else {
        $sollExe = @{ B = 'neu' }
        foreach ($g in 'L', 'A', 'S', 'W') { if ($wahl[$g]) { $sollExe[$g] = 'neu' } else { $sollExe[$g] = 'original' } }
        # gemeinsame Stellen von »Spielerinfo-Optimierungen« und »Auf- und Abwertungen«
        if ($wahl['S'] -or $wahl['W']) { $sollExe['E'] = 'neu' } else { $sollExe['E'] = 'original' }
        [void]$m.Add((Anwenden $ordner $Exe $sollExe $true))
        if ($zr.Status -eq 'fehlt' -or $zr.Status -eq 'fremd') {
            [void]$m.Add((RchText $zr))
            if ($wahl['S']) { [void]$m.Add('deb\MeineDialoge.rch: Das Feld »Einsätze« der Spielerinfo wurde nicht verbreitert; sein Text kann abgeschnitten erscheinen.') }
        } else { [void]$m.Add((Anwenden $ordner $Rch @{ B = 'neu'; S = $sollExe['S'] } $true)) }
        if ($zs.Status -eq 'fehlt' -or $zs.Status -eq 'fremd') { [void]$m.Add((SaqText $zs)) }
        else { [void]$m.Add((SaqAnwenden $ordner 'neu' $true)) }
        if ($zd.Status -eq 'fehlt' -or $zd.Status -eq 'fremd') {
            if ($wahl['D']) { [void]$m.Add((DdText $zd)) }
        } elseif ($wahl['D']) {
            [void]$m.Add((Anwenden $ordner $Dd $an $true))
        } elseif ($zd.Status -ne 'original') {
            [void]$m.Add((Anwenden $ordner $Dd $aus $false))
        }
        if ($wahl['L']) { $was = 'einschließlich der Berechnungskorrekturen und -änderungen' } else { $was = 'ohne die Berechnungskorrekturen und -änderungen' }
        $mit = @(foreach ($g in 'A', 'S', 'W') { if ($wahl[$g]) { "»$($OptionName[$g])«" } })
        if ($mit.Count -gt 0) { $was += "; Optionen: $($mit -join ', ')" } else { $was += '; ohne weitere Optionen' }
        [void]$m.Add("Die Installation von Patch $Version ist abgeschlossen ($was).")
    }
    return $m
}

# ---------- ohne Fenster ----------
if ($Still) {
    try {
        if (-not $Ordner) { $Ordner = SpielSuchen }
        if (-not $Ordner) { throw 'Der Installationsordner wurde nicht gefunden. Bitte geben Sie ihn mit -Ordner an.' }
        "Installationsordner: $Ordner"
        $wahl = @{ L = (-not [bool]$OhneSpiellogik); A = [bool]$MitAnsprachen; S = [bool]$MitSpielerinfo; W = [bool]$MitAufAbwertung; D = [bool]$Ddraw }
        Ausfuehren $Ordner $wahl ([bool]$Entfernen)
        exit 0
    } catch {
        FehlerText $_
        exit 1
    }
}

# ---------- Fenster (Launcher) ----------
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

function Farbe([int]$r, [int]$g, [int]$b) { return [System.Drawing.Color]::FromArgb($r, $g, $b) }
$Gruen = Farbe 0 122 61; $GruenDunkel = Farbe 0 92 46; $GruenHell = Farbe 232 245 236; $GruenText = Farbe 214 240 224
$Weiss = [System.Drawing.Color]::White; $Dunkel = Farbe 33 37 41; $Grau = Farbe 108 117 125
$Linie = Farbe 222 226 230; $Flaeche = Farbe 248 249 250; $Warnung = Farbe 176 96 0

$Schrift = New-Object System.Drawing.Font('Segoe UI', 9)
$Fett = New-Object System.Drawing.Font('Segoe UI', 9.75, [System.Drawing.FontStyle]::Bold)
$Gross = New-Object System.Drawing.Font('Segoe UI', 12, [System.Drawing.FontStyle]::Bold)
$Titel = New-Object System.Drawing.Font('Segoe UI', 20, [System.Drawing.FontStyle]::Bold)
$Unter = New-Object System.Drawing.Font('Segoe UI', 10)

$Breite = 1000                                                    # Breite der Fensterfläche
$f = New-Object System.Windows.Forms.Form
$f.Text = "ANSTOSS 3 Launcher - Inoffizieller Patch $Version"
$f.StartPosition = 'CenterScreen'
$f.FormBorderStyle = 'FixedSingle'; $f.MaximizeBox = $false
$f.Font = $Schrift; $f.BackColor = $Weiss; $f.ForeColor = $Dunkel

function Neu($typ, $x, $y, $w, $h, $text, $eltern = $f) {
    $c = New-Object "System.Windows.Forms.$typ"
    $c.Location = New-Object System.Drawing.Point($x, $y)
    $c.Size = New-Object System.Drawing.Size($w, $h)
    if ($null -ne $text) { $c.Text = $text }
    $eltern.Controls.Add($c)
    return $c
}
# Flache Schaltfläche: $haupt = grün gefüllt, sonst weiß mit grünem Rand
function Knopf($b, [bool]$haupt) {
    $b.FlatStyle = 'Flat'; $b.Cursor = [System.Windows.Forms.Cursors]::Hand
    if ($haupt) {
        $b.BackColor = $Gruen; $b.ForeColor = $Weiss; $b.Font = $Fett
        $b.FlatAppearance.BorderColor = $GruenDunkel; $b.FlatAppearance.MouseOverBackColor = $GruenDunkel
    } else {
        $b.BackColor = $Weiss; $b.ForeColor = $GruenDunkel
        $b.FlatAppearance.BorderColor = $Gruen; $b.FlatAppearance.MouseOverBackColor = $GruenHell
    }
}

# Kopf: Titel und Spielstart
$kopf = Neu 'Panel' 0 0 $Breite 88 $null
$kopf.BackColor = $Gruen
$t1 = Neu 'Label' 20 8 560 42 'ANSTOSS 3' $kopf
$t1.Font = $Titel; $t1.ForeColor = $Weiss
$t2 = Neu 'Label' 25 54 640 22 "Launcher  |  Inoffizieller Patch $Version" $kopf
$t2.Font = $Unter; $t2.ForeColor = $GruenText
$start = Neu 'Button' ($Breite - 24 - 210) 22 210 44 'Spiel starten' $kopf
$start.FlatStyle = 'Flat'; $start.Cursor = [System.Windows.Forms.Cursors]::Hand; $start.Font = $Gross
$start.BackColor = $Weiss; $start.ForeColor = $GruenDunkel
$start.FlatAppearance.BorderSize = 0; $start.FlatAppearance.MouseOverBackColor = $GruenHell

# Ordner und Zustand
$l = Neu 'Label' 24 100 400 18 'Installationsordner'
$l.ForeColor = $Grau
$tb = Neu 'TextBox' 24 120 ($Breite - 48 - 252) 24 ''
$suche = Neu 'Button' ($Breite - 24 - 244) 118 120 28 'Durchsuchen ...'
Knopf $suche $false
$stat = Neu 'Button' ($Breite - 24 - 118) 118 118 28 'Dateistatus ...'
Knopf $stat $false
$lblExe = Neu 'Label' 24 156 ($Breite - 48) 18 ''
$lblExe.AutoEllipsis = $true
$lblMod = Neu 'Label' 24 176 ($Breite - 48) 18 ''
$lblMod.ForeColor = $Grau
$tr = Neu 'Label' 24 202 ($Breite - 48) 1 ''
$tr.BackColor = $Linie

# Module: je Zeile Auswahl, Beschreibung, Zustand und die Liste der Änderungen
$lm = Neu 'Label' 24 212 400 24 'Module'
$lm.Font = $Gross; $lm.ForeColor = $GruenDunkel
$cbs = @{}; $lblStatus = @{}
$y = 244
$breiteText = $Breite - 48 - 19 - 280
foreach ($mo in $Module) {
    $cbm = Neu 'CheckBox' 24 $y ($Breite - 48 - 280) 22 $mo.Titel
    $cbm.Font = $Fett; $cbm.Tag = $mo.Key
    if ($mo.Key -eq 'B') { $cbm.AutoCheck = $false; $cbm.Checked = $true }
    else { $cbm.Add_Click({ $script:gesetzt[[string]$this.Tag] = $true }) }
    $d = Neu 'Label' 43 ($y + 24) $breiteText 18 $mo.Text
    $d.ForeColor = $Grau; $d.UseMnemonic = $false
    $h = $d.GetPreferredSize((New-Object System.Drawing.Size($breiteText, 0))).Height
    $d.Height = $h
    $s = Neu 'Label' ($Breite - 24 - 268) ($y + 3) 130 20 ''
    $s.TextAlign = 'MiddleRight'
    $anzahl = @($Eintraege | Where-Object { $_.Modul.Contains($mo.Key) }).Count
    $k = Neu 'Button' ($Breite - 24 - 128) $y 128 28 "Änderungen ($anzahl)"
    Knopf $k $false
    $k.Tag = $mo.Key
    $k.Add_Click({ ModulZeigen ([string]$this.Tag) })
    $cbs[$mo.Key] = $cbm; $lblStatus[$mo.Key] = $s
    $y += 24 + $h + 14
    $tr = Neu 'Label' 24 ($y - 6) ($Breite - 48) 1 ''
    $tr.BackColor = $Linie
    $y += 4
}

$y += 6
$ok = Neu 'Button' 24 $y 220 38 'Auswahl installieren'
Knopf $ok $true
$weg = Neu 'Button' 254 $y 150 38 'Deinstallieren'
Knopf $weg $false
$zu = Neu 'Button' ($Breite - 24 - 130) $y 130 38 'Schließen'
Knopf $zu $false
$y += 50
$log = Neu 'TextBox' 24 $y ($Breite - 48) 78 ''
$log.Multiline = $true; $log.ReadOnly = $true; $log.ScrollBars = 'Vertical'; $log.TabStop = $false
$log.BackColor = $Flaeche; $log.BorderStyle = 'FixedSingle'
$y += 78 + 16
$f.ClientSize = New-Object System.Drawing.Size($Breite, $y)

# Ein Textabsatz in der Detailfläche; gibt die nächste freie Höhe zurück.
function Absatz($flaeche, [int]$py, [string]$text, $schrift, [int]$breite, [int]$abstand, $farbe) {
    $ab = New-Object System.Windows.Forms.Label
    $ab.UseMnemonic = $false; $ab.AutoSize = $false; $ab.Font = $schrift; $ab.Text = $text; $ab.ForeColor = $farbe
    $hoehe = $ab.GetPreferredSize((New-Object System.Drawing.Size($breite, 0))).Height
    $ab.Location = New-Object System.Drawing.Point(2, $py)
    $ab.Size = New-Object System.Drawing.Size($breite, $hoehe)
    $flaeche.Controls.Add($ab)
    return ($py + $hoehe + $abstand)
}
# Änderungen eines Moduls: Liste nach Fehlerart, darunter Fehler, Korrektur und Auswirkung des gewählten Eintrags.
# Mit $bild wird der Dialog nur als Bild gespeichert.
function ModulZeigen([string]$key, [string]$bild = '') {
    $mo = $Module | Where-Object { $_.Key -eq $key }
    $liste = @($Eintraege | Where-Object { $_.Modul.Contains($key) })
    $d = New-Object System.Windows.Forms.Form
    $d.Text = "Änderungen: $($mo.Titel)"
    $d.ClientSize = New-Object System.Drawing.Size(900, 680)
    $d.StartPosition = 'CenterParent'; $d.FormBorderStyle = 'FixedDialog'
    $d.MaximizeBox = $false; $d.MinimizeBox = $false; $d.ShowInTaskbar = $false
    $d.Font = $Schrift; $d.BackColor = $Weiss; $d.ForeColor = $Dunkel
    $k = Neu 'Panel' 0 0 900 60 $null $d
    $k.BackColor = $Gruen
    $t = Neu 'Label' 18 8 864 26 $mo.Titel $k
    $t.Font = $Gross; $t.ForeColor = $Weiss
    $u = Neu 'Label' 20 34 864 18 "$($liste.Count) Einträge" $k
    $u.ForeColor = $GruenText
    $v = Neu 'ListView' 20 72 860 222 $null $d
    $v.View = 'Details'; $v.FullRowSelect = $true; $v.MultiSelect = $false; $v.HideSelection = $false
    $v.ShowGroups = $true; $v.HeaderStyle = 'Nonclickable'; $v.BorderStyle = 'FixedSingle'; $v.ShowItemToolTips = $true
    [void]$v.Columns.Add('Änderung', 860 - 96 - 4 - [System.Windows.Forms.SystemInformation]::VerticalScrollBarWidth)
    [void]$v.Columns.Add('Seit Version', 96)
    $bereiche = @{}
    for ($i = 0; $i -lt $liste.Count; $i++) {
        $e = $liste[$i]
        if (-not $bereiche.ContainsKey($e.Bereich)) {
            $g = New-Object System.Windows.Forms.ListViewGroup($e.Bereich)
            [void]$v.Groups.Add($g)
            $bereiche[$e.Bereich] = $g
        }
        $it = New-Object System.Windows.Forms.ListViewItem($e.Titel)
        [void]$it.SubItems.Add($e.Seit)
        $it.Tag = $i
        $it.Group = $bereiche[$e.Bereich]
        [void]$v.Items.Add($it)
    }
    $fl = Neu 'Panel' 20 306 860 316 $null $d
    $fl.AutoScroll = $true; $fl.BackColor = $Weiss
    $breite = 860 - 12 - [System.Windows.Forms.SystemInformation]::VerticalScrollBarWidth
    $zeige = {
        if ($v.SelectedItems.Count -eq 0) { return }
        $e = $liste[[int]$v.SelectedItems[0].Tag]
        $fl.SuspendLayout()
        foreach ($alt in @($fl.Controls)) { $fl.Controls.Remove($alt); $alt.Dispose() }
        $fl.AutoScrollPosition = New-Object System.Drawing.Point(0, 0)
        $py = Absatz $fl 4 $e.Titel $Gross $breite 2 $GruenDunkel
        $py = Absatz $fl $py "$($e.Bereich)  |  $($e.Art)  |  seit Version $($e.Seit)" $Schrift $breite 14 $Grau
        foreach ($teil in @(@($e.LFehler, $e.Fehler), @($e.LKorrektur, $e.Korrektur), @('Auswirkung', $e.Auswirkung), @('Geschätzte Häufigkeit', $e.Haeufigkeit))) {
            if (-not $teil[1]) { continue }
            $py = Absatz $fl $py $teil[0] $Fett $breite 2 $Dunkel
            $py = Absatz $fl $py $teil[1] $Schrift $breite 14 $Dunkel
        }
        $fl.ResumeLayout()
    }
    $v.Add_SelectedIndexChanged({ & $zeige })
    $zuD = Neu 'Button' (900 - 20 - 130) 632 130 36 'Schließen' $d
    Knopf $zuD $false
    $zuD.DialogResult = 'Cancel'
    $d.AcceptButton = $zuD; $d.CancelButton = $zuD
    if ($liste.Count -gt 0) { $v.Items[0].Selected = $true; & $zeige }
    if ($bild) {
        $d.StartPosition = 'Manual'; $d.Location = New-Object System.Drawing.Point(-4000, -4000)
        $d.Show(); [System.Windows.Forms.Application]::DoEvents()
        $b = New-Object System.Drawing.Bitmap($d.Width, $d.Height)
        $d.DrawToBitmap($b, (New-Object System.Drawing.Rectangle(0, 0, $d.Width, $d.Height)))
        $b.Save($bild); $d.Close()
        return
    }
    [void]$d.ShowDialog($f)
    $d.Dispose()
}

# gesetzt: Module, die der Benutzer selbst gewählt hat; sie werden dann nicht mehr vorbelegt.
$gesetzt = @{}
$dateien = @()
function StatusText($z) {
    switch ($z.Status) { 'fertig' { 'installiert' } 'teilweise' { 'unvollständig' } 'original' { 'nicht installiert' } default { '' } }
}
function StatusSetzen([string]$key, [string]$text) {
    $s = $lblStatus[$key]
    $s.Text = $text
    if ($text -eq 'installiert') { $s.ForeColor = $Gruen } elseif ($text -eq 'unvollständig') { $s.ForeColor = $Warnung } else { $s.ForeColor = $Grau }
}
function Auffrischen {
    $o = $tb.Text.Trim().TrimEnd('\')
    $ze = Zustand $o $Exe; $zr = Zustand $o $Rch; $zd = Zustand $o $Dd; $zs = SaqZustand $o
    # die Optionen stehen in den Zeilen der Module; die vollständige Angabe zeigt »Dateistatus ...«
    $lblExe.Text = (ExeText $ze) -replace ' (Installierte Optionen|Unvollständig installiert):.*$', ''
    $lblMod.Text = (BalText $ze) + '   |   ' + (HdText $o)
    $script:dateien = @((ExeText $ze), (RchText $zr), (SaqText $zs), (DdText $zd), (BalText $ze), (HdText $o))
    $geht = $ze.Status -eq 'original' -or $ze.Status -eq 'teilweise' -or $ze.Status -eq 'fertig'
    $ok.Enabled = $geht
    if ($geht) { $ok.BackColor = $Gruen } else { $ok.BackColor = $Linie }
    $weg.Enabled = $geht -and ($ze.Status -ne 'original' -or (Geaendert $zr) -or (Geaendert $zd) -or (Geaendert $zs))
    $start.Enabled = ($ze.Status -ne 'fehlt')
    foreach ($key in 'B', 'L', 'A', 'S', 'W') {
        if ($geht) { StatusSetzen $key (StatusText $ze.Gruppe[$key]) } else { StatusSetzen $key '' }
    }
    # Grundpaket einer früheren Fassung des Patches: Version nennen statt »unvollständig«
    if ($geht -and $ze.Vorversion -and $ze.Gruppe['B'].Status -ne 'fertig') { StatusSetzen 'B' "Version $($ze.Vorversion)" }
    if ($zd.Status -eq 'fehlt') { StatusSetzen 'D' 'nicht vorhanden' } elseif ($zd.Status -eq 'fremd') { StatusSetzen 'D' 'unbekannte Fassung' } else { StatusSetzen 'D' (StatusText $zd) }
    # Berechnung: vorausgewählt, außer sie wurde bei einer früheren Installation abgewählt.
    # Eigene Optionen: nicht vorausgewählt; sie bleiben gesetzt, wenn sie bereits installiert sind.
    $vor = @{ L = -not (LogikAbgewaehlt $ze) }
    foreach ($key in 'A', 'S', 'W') { $vor[$key] = ($ze.Gruppe[$key].Status -eq 'fertig' -or $ze.Gruppe[$key].Status -eq 'teilweise') }
    foreach ($key in 'L', 'A', 'S', 'W') {
        $c = $cbs[$key]
        $c.Enabled = $geht
        if (-not $geht) { $c.Checked = $false } elseif (-not $script:gesetzt[$key]) { $c.Checked = [bool]$vor[$key] }
    }
    $ddGeht = $geht -and ($zd.Status -eq 'original' -or (Geaendert $zd))
    $cbs['D'].Enabled = $ddGeht
    if (-not $ddGeht) { $cbs['D'].Checked = $false } elseif (-not $script:gesetzt['D']) { $cbs['D'].Checked = (Geaendert $zd) }
}
$tb.Add_TextChanged({ $script:gesetzt = @{}; Auffrischen })
$suche.Add_Click({
    $d = New-Object System.Windows.Forms.FolderBrowserDialog
    $d.Description = 'Bitte wählen Sie den Ordner, in dem die Datei anstoss3.exe liegt.'
    if ($tb.Text -and (Test-Path -LiteralPath $tb.Text)) { $d.SelectedPath = $tb.Text }
    if ($d.ShowDialog() -eq 'OK') { $tb.Text = $d.SelectedPath }
})
$stat.Add_Click({
    [void][System.Windows.Forms.MessageBox]::Show($f, ($script:dateien -join "`r`n`r`n"), 'Dateistatus', 'OK', 'Information')
})
function Los([bool]$entfernen) {
    $o = $tb.Text.Trim().TrimEnd('\')
    try {
        $wahl = @{ L = $cbs['L'].Checked; A = $cbs['A'].Checked; S = $cbs['S'].Checked; W = $cbs['W'].Checked; D = $cbs['D'].Checked }
        $m = Ausfuehren $o $wahl $entfernen
        $log.AppendText(($m -join "`r`n") + "`r`n")
    } catch {
        $log.AppendText((FehlerText $_) + "`r`n")
    }
    # nach einer Installation bleibt die Auswahl stehen; nach einer Deinstallation gilt wieder die Vorbelegung
    $script:gesetzt = @{}
    if (-not $entfernen) { foreach ($key in 'L', 'A', 'S', 'W', 'D') { $script:gesetzt[$key] = $true } }
    Auffrischen
}
$ok.Add_Click({ Los $false })
$weg.Add_Click({ Los $true })
$zu.Add_Click({ $f.Close() })
# Spielstart: startet anstoss3.exe im gewählten Ordner; der Launcher bleibt geöffnet.
$start.Add_Click({
    $o = $tb.Text.Trim().TrimEnd('\')
    $exe = Join-Path $o 'anstoss3.exe'
    try {
        if (-not $o -or -not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Im angegebenen Ordner wurde keine anstoss3.exe gefunden.' }
        if (SpielLaeuft) { throw 'ANSTOSS 3 wird bereits ausgeführt.' }
        Start-Process -FilePath $exe -WorkingDirectory $o
        $log.AppendText("ANSTOSS 3 wurde gestartet.`r`n")
    } catch {
        $log.AppendText((FehlerText $_) + "`r`n")
    }
})

# Fenster nie höher als der nutzbare Bildschirm: dann mit Bildlauf
$platz = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
if ($f.Height -gt $platz.Height) {
    $f.AutoScroll = $true
    $f.Width = $f.Width + [System.Windows.Forms.SystemInformation]::VerticalScrollBarWidth
    $f.Height = $platz.Height
}

if ($Ordner) { $tb.Text = $Ordner } else { $tb.Text = SpielSuchen }
if (-not $tb.Text) { $log.AppendText("Der Installationsordner wurde nicht automatisch ermittelt. Bitte wählen Sie ihn über »Durchsuchen ...« aus.`r`n") }
Auffrischen
if ($Probe) {
    if ($ProbeEintrag -ge 0) {
        ModulZeigen $Module[$ProbeEintrag].Key $Probe
        "Änderungen des Moduls $ProbeEintrag ($($Module[$ProbeEintrag].Titel))"
        exit 0
    }
    $f.StartPosition = 'Manual'; $f.Location = New-Object System.Drawing.Point(-4000, -4000); $f.ShowInTaskbar = $false
    $f.Show(); [System.Windows.Forms.Application]::DoEvents()
    $bild = New-Object System.Drawing.Bitmap($f.Width, $f.Height)
    $f.DrawToBitmap($bild, (New-Object System.Drawing.Rectangle(0, 0, $f.Width, $f.Height)))
    $bild.Save($Probe)
    "Ordner: $($tb.Text)"; $script:dateien
    "Spiellogik-Option: gesetzt=$($cbs['L'].Checked) wählbar=$($cbs['L'].Enabled) | Ansprache-Option: gesetzt=$($cbs['A'].Checked) wählbar=$($cbs['A'].Enabled) | ddraw-Option: gesetzt=$($cbs['D'].Checked) wählbar=$($cbs['D'].Enabled) | Installieren=$($ok.Enabled) Deinstallieren=$($weg.Enabled)"
    "Spielerinfo-Option: gesetzt=$($cbs['S'].Checked) wählbar=$($cbs['S'].Enabled) | Aufabwertung-Option: gesetzt=$($cbs['W'].Checked) wählbar=$($cbs['W'].Enabled) | Spielstart=$($start.Enabled)"
    "Liste: $($Eintraege.Count) Einträge in $($Module.Count) Modulen | Fenster $($f.Width)x$($f.Height)"
    $f.Close()
    exit 0
}
[void]$f.ShowDialog()
'''

if __name__ == '__main__':
    main()
