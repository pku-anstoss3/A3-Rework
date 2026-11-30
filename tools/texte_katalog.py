"""Build the catalogue of the game texts for texteditor/Texteditor.html.

Usage: python tools/texte_katalog.py        (writes texteditor/katalog.json and embeds it into Texteditor.html)

The catalogue holds no game text, only numbers, links and effects. Sources:
  original/anstoss3.exe            question records 0x0088F090 (80 x 44 bytes), speeches 0x00884C90 (55 x 24 bytes),
                                   speech groups 0x008851B8 (4 x 46 bytes), reaction texts 0x00885270
  original/deb/ListeDerTexte.rh    names of the interface texts
  analyse/meldungen/*.tsv, *.txt   sites of the texts in the code (local analysis files, not in the repository)
  analyse/meldungen/katalog/P*.md  condition and effect per text as far as the reading packages got
  texteditor/wirkungen.json        effects read by hand (answers of questions, talks, speeches)
"""
import collections
import glob
import json
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import a3texte

M = os.path.join(ROOT, 'analyse', 'meldungen')
EXE = open(os.path.join(ROOT, 'original', 'anstoss3.exe'), 'rb').read()
BASE = 0x400000


def u32(va, n=1):
    return struct.unpack_from(f'<{n}I', EXE, va - BASE)


def i32(va, n=1):
    return struct.unpack_from(f'<{n}i', EXE, va - BASE)


def lines(name):
    p = os.path.join(M, name)
    return open(p, encoding='utf-8').read().split('\n') if os.path.exists(p) else []


def fragen():
    """80 question records: flags, question, 3 answers, 3 result texts, 3 routines; plus the sites that use them."""
    used = {}
    for b in '\n'.join(lines('fragen.txt')).split('## Datensatz ')[1:]:
        head = b.split('\n')[0]
        m = re.search(r'benutzt von (.*)', head)
        used[int(head.split(' ')[0])] = re.findall(r'([0-9A-F]{8}) \(Routine ([0-9A-F]{8})\)', m.group(1)) if m else []
    out = []
    for n in range(80):
        v = i32(0x0088F090 + n * 44, 11)
        out.append({'nr': n, 'kennz': v[0], 'frage': v[1], 'antworten': [x for x in v[2:5] if x > 0],
                    'ergebnisse': list(v[5:8]), 'routinen': [f'{x:08X}' if x else '' for x in v[8:11]],
                    'benutzt': [f'{a} (Routine {r})' for a, r in used.get(n, [])]})
    return out


def ansprachen():
    gruppen = {}
    for g, name in enumerate(('Gegner', 'Taktik', 'Kritik', 'Motivation')):
        v = struct.unpack_from('<23H', EXE, 0x008851B8 - BASE + g * 46)
        for e in v[1:1 + v[0]]:
            gruppen[e] = name
    out = []
    for n in range(1, 55):
        r = EXE[0x00884C90 - BASE + n * 24:0x00884C90 - BASE + n * 24 + 24]
        nr, kennz, text = struct.unpack_from('<HHI', r, 4)
        abwehr, angriff = struct.unpack_from('<bb', r, 12)
        out.append({'nr': n, 'gruppe': gruppen.get(n, '?'), 'kennz': kennz,
                    'datei': 'ereignis' if text >> 31 else 'rch', 'text': text & 0x7FFFFFFF,
                    'abwehr': abwehr, 'angriff': angriff, 'wert': struct.unpack_from('<h', r, 14)[0],
                    'merker': struct.unpack_from('<I', r, 16)[0]})
    reakt = {}
    for va, name, n in ((0x00885290, 'passend', 4), (0x00885280, 'unpassend', 4), (0x00885270, 'abgenutzt', 4),
                        (0x008852A0, 'Motivationsfähigkeit zu gering', 2)):
        for t in u32(va, n):
            reakt[t] = name
    return out, reakt


def katalog_pakete():
    """{text: [{q, stelle, urteil, b, w}]} from the reading packages (condition B, effect W)."""
    out = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(M, 'katalog', 'P*.md'))):
        cur = None
        for l in open(f, encoding='utf-8'):
            m = re.match(r'### T (\d+) \| (.*?) \| (.*)', l)
            if m:
                cur = {'q': os.path.basename(f)[:-3], 'stelle': m.group(2), 'urteil': m.group(3).strip(), 'b': '',
                       'w': ''}
                out[int(m.group(1))].append(cur)
            elif l.startswith('#'):
                cur = None
            elif cur and l[:2] in ('B:', 'W:'):
                cur[l[0].lower()] = l[2:].strip()
    return out


def main():
    files = a3texte.load(os.path.join(ROOT, 'original'))
    E = [''] + files['ereignis']['c']['texts']
    ds = fragen()
    anspr, reakt = ansprachen()
    pakete = katalog_pakete()

    info = collections.defaultdict(dict)                  # ereignis: number -> metadata
    for d in ds:
        aktiv = bool(d['benutzt'])
        for rolle, nummern in (('frage', [d['frage']]), ('antwort', d['antworten']), ('ergebnis', d['ergebnisse'])):
            for i, t in enumerate(nummern):
                if 0 < t <= 2483 and not (rolle == 'ergebnis' and t == 2 and d['nr'] >= 60):
                    info[t].setdefault('ds', []).append([d['nr'], rolle, i, aktiv])
    for l in lines('aufrufe.tsv')[1:]:
        p = l.split('\t')
        if len(p) > 6 and p[2] == 'Zeitung' and p[4].isdigit():
            info[int(p[4])].setdefault('zeitung', []).append({'stelle': p[0], 'rang': p[3], 'kennz': p[5],
                                                             'namen': p[6]})
    for l in lines('stellen2.tsv'):
        p = l.split('\t')
        if len(p) > 3 and p[0].isdigit():
            info[int(p[0])].setdefault('stellen', []).append(f'{p[1]} (Routine {p[2]})')
    tsv, on = lines('tabellen_aufgeloest.md'), False
    for l in tsv:
        on = (on or l == 'BEGIN-TSV') and l != 'END-TSV'
        p = l.split('\t')
        if on and len(p) > 4 and p[0].isdigit():
            info[int(p[0])].setdefault('stellen', []).append(f'{p[1]} (Routine {p[2]}; {p[3]}; {p[4]})')
            if p[3].startswith('nie'):
                info[int(p[0])].setdefault('nie', []).append(p[4])
    tot = collections.defaultdict(set)
    for l in lines('tot2.txt'):
        m = re.match(r'\s+([0-9A-F]{8}) Text (\d+):', l)
        if m:
            tot[int(m.group(2))].add(m.group(1))
    for t, sites in tot.items():                          # only texts that occur nowhere else
        alle = {s.split(' ')[0] for s in info[t].get('stellen', [])}
        if alle and alle <= sites and 'ds' not in info[t]:
            info[t]['tot'] = True
    for a in anspr:
        if a['datei'] == 'ereignis':
            info[a['text']]['ansprache'] = a['nr']
    for t, eintraege in pakete.items():
        info[t]['paket'] = eintraege

    def kategorie(n):
        i, t = info.get(n, {}), E[n]
        rollen = {r for _, r, _, _ in i.get('ds', [])}
        if 'ansprache' in i:
            return 'Ansprache vor dem Spiel'
        if 'zeitung' in i:
            return 'Zeitungsmeldung'
        if 'frage' in rollen:
            return 'Frage mit Antworten'
        if 'antwort' in rollen:
            return 'Antwort'
        if 'ergebnis' in rollen:
            return 'Ergebnis nach Antwort'
        if 2001 <= n <= 2045:
            return 'Halbzeit: Einzelgespräch'
        if n >= 2057:
            return 'Stadion und Fangesänge'
        if i.get('tot'):
            return 'Nie angezeigt (stillgelegte Routine)'
        if len(t) <= 40 and t[-1:] not in '.!?"':
            return 'Kurztext und Textbaustein'
        return 'Meldung'

    ereignis = {}
    for n in range(1, 2484):
        e = dict(info.get(n, {}))
        e['k'] = kategorie(n)
        ereignis[str(n)] = e

    namen = {}
    for m in re.finditer(r'#define (ID\w+)\s+(\d+)', open(os.path.join(ROOT, 'original', 'deb', 'ListeDerTexte.rh'),
                                                         encoding='cp1252').read()):
        namen[m.group(2)] = m.group(1)
    rch = {}
    for a in anspr:
        if a['datei'] == 'rch':
            rch[str(a['text'])] = {'k': 'Ansprache vor dem Spiel', 'ansprache': a['nr']}
    for t, name in reakt.items():
        rch[str(t)] = {'k': 'Ansprache: Reaktion der Mannschaft', 'reaktion': name}

    hand_pfad = os.path.join(ROOT, 'texteditor', 'wirkungen.json')
    hand = json.load(open(hand_pfad, encoding='utf-8')) if os.path.exists(hand_pfad) else {}
    for i, t in enumerate(struct.unpack_from('<13H', EXE, 0x00881A14 - BASE)):      # list of the half-time speeches
        rch[str(t)] = {'k': 'Halbzeitansprache', 'nr': i + 1, 'wirkung': hand.get('halbzeit', {}).get(str(t), ''),
                       'beleg': hand.get('halbzeit', {}).get('_beleg', '')}
    for t, name in namen.items():
        if name.startswith('IDS_FORTB_'):
            rch[t] = {'k': 'Trainertest: Frage zum eigenen Verein',
                      'wirkung': 'Diese Frage erzeugt das Spiel selbst aus dem Spielstand; die Antworten stehen nicht '
                                 'in einer Datei. Nur der Wortlaut der Frage ist änderbar, ihr Sinn muss bleiben.'}
    kat = {'stand': 'anstoss3.exe 1.40', 'ereignis': ereignis, 'datensaetze': ds, 'ansprachen': anspr, 'rch': rch,
           'rchNamen': namen, 'hand': hand,
           'grenzen': {'ereignisGroesse': a3texte.EREIGNIS_SIZE, 'intervMax': a3texte.INTERV_MAX,
                       'maxLaenge': {k: max(len(a3texte.enc(t)) for t in a3texte.flat(k, f['c']).values())
                                     for k, f in files.items()}}}
    os.makedirs(os.path.join(ROOT, 'texteditor'), exist_ok=True)
    js = json.dumps(kat, ensure_ascii=False, separators=(',', ':'))
    voll = os.path.join(M, 'katalog_voll.json')                # with code sites and reading packages, local only
    if os.path.isdir(M):
        open(voll, 'w', encoding='utf-8').write(js)
    html = os.path.join(ROOT, 'texteditor', 'Texteditor.html')
    if os.path.exists(html):
        s = open(html, encoding='utf-8').read()
        a, b = s.index('/*KATALOG-ANFANG*/'), s.index('/*KATALOG-ENDE*/')
        # the embedded copy leaves out the internal notes (code sites, reading packages, raw records of the routines)
        schlank = dict(kat, ereignis={n: {k: v for k, v in e.items() if k not in ('stellen', 'paket')}
                                      for n, e in ereignis.items()})
        schlank['datensaetze'] = [dict(x, benutzt=['ja'] if x['benutzt'] else [], routinen=[]) for x in ds]
        js = json.dumps(schlank, ensure_ascii=False, separators=(',', ':'))
        open(os.path.join(ROOT, 'texteditor', 'katalog.json'), 'w', encoding='utf-8').write(js)
        s = s[:a] + '/*KATALOG-ANFANG*/\nconst KATALOG = ' + js.replace('</', '<\\/') + ';\n' + s[b:]
        open(html, 'w', encoding='utf-8', newline='\n').write(s)
    zahl = collections.Counter(e['k'] for e in ereignis.values())
    for k, v in zahl.most_common():
        print(f'{v:5}  {k}')
    print(len(js), 'Bytes Katalog;', len(rch), 'Oberflächentexte zugeordnet')


if __name__ == '__main__':
    main()
