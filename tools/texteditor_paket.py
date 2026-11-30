"""Build the release package of the text editor: build/texteditor-<version>/Anstoss3-Texteditor-<version>.zip

Usage: python tools/texteditor_paket.py
Contents: Texteditor.html (with the embedded catalogue), Anleitung.pdf (printed from texteditor/anleitung.html with
Microsoft Edge, headless), LIESMICH.txt. The screenshots in texteditor/bilder/ are made by hand (see docs/texteditor.md).
"""
import os
import re
import shutil
import subprocess
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
html = open(os.path.join(ROOT, 'texteditor', 'Texteditor.html'), encoding='utf-8').read()
VERSION = re.search(r'Texteditor <small>([^<]+)</small>', html).group(1)          # e.g. 0.1 Beta
KURZ = VERSION.lower().replace(' ', '-')
OUT = os.path.join(ROOT, 'build', f'texteditor-{KURZ}')
os.makedirs(OUT, exist_ok=True)
LIESMICH = f"""Anstoss 3 - Texteditor {VERSION}
================================

Werkzeug zum Ändern der Texte von Anstoss 3 (Version 1.40): Meldungen, Zeitungsmeldungen, Fragen mit Antworten,
Ansprachen, Interviews, Trainertest und Gespräche.

Inhalt
  Texteditor.html   der Editor; per Doppelklick in Chrome oder Edge öffnen
  Anleitung.pdf     Bedienung, Regeln, Sicherung und Rückweg
  LIESMICH.txt      diese Datei

Kurzfassung
  1. Spiel beenden.
  2. Texteditor.html öffnen, "Spielordner öffnen" wählen (Ordner mit anstoss3.exe).
  3. Texte ändern, "Geänderte Dateien schreiben" wählen.
  Vor dem ersten Schreiben legt der Editor von jeder Datei eine Sicherung *.vor-texteditor an.

Testfassung: im Spiel noch wenig erprobt. Bitte zunächst mit einer Kopie des Spielordners arbeiten.

Der Editor ändert nur Textdateien, nicht das Programm. Er wird nicht installiert und sendet keine Daten.
Inoffizielles Werkzeug, nicht vom Hersteller des Spiels. Verwendung auf eigene Verantwortung.
"""
pdf = os.path.join(OUT, 'Anleitung.pdf')
if os.path.exists(pdf):
    os.remove(pdf)
quelle = 'file:///' + os.path.join(ROOT, 'texteditor', 'anleitung.html').replace('\\', '/').replace(' ', '%20')
subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                '--user-data-dir=' + os.path.join(os.environ['TEMP'], 'a3t-edge'), '--print-to-pdf=' + pdf, quelle],
               check=True, capture_output=True, timeout=120)
shutil.copyfile(os.path.join(ROOT, 'texteditor', 'Texteditor.html'), os.path.join(OUT, 'Texteditor.html'))
open(os.path.join(OUT, 'LIESMICH.txt'), 'w', encoding='utf-8-sig', newline='\r\n').write(LIESMICH)
ziel = os.path.join(OUT, f'Anstoss3-Texteditor-{KURZ}.zip')
with zipfile.ZipFile(ziel, 'w', zipfile.ZIP_DEFLATED) as z:
    for n in ('Texteditor.html', 'Anleitung.pdf', 'LIESMICH.txt'):
        z.write(os.path.join(OUT, n), n)
print(ziel, os.path.getsize(ziel), 'Bytes; PDF', os.path.getsize(pdf), 'Bytes')
