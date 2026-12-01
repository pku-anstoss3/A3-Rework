"""Read and write the text files of Anstoss 3 (reference implementation for texteditor/Texteditor.html).

Usage:
  python a3texte.py pruefen <Spielordner>            round trip: read every file, write it to memory, compare bytes
  python a3texte.py export  <Spielordner> <out.json> all texts as JSON {container: {key: text}}
  python a3texte.py import  <Spielordner> <in.json> <Zielordner>   apply texts from JSON, write changed files only

Containers (all texts cp1252):
  ereignis  texte/Ereignis.saq      int32 size (must be 273692), int32 count (must be 2483), then `size` bytes, each
                                    XORed with the previous stored byte (first with size & 0xFF); zero-terminated
                                    strings numbered from 1. Loader 0x005EF298 refuses any other size or count, so the
                                    strings are padded with zero bytes behind the last one (never read).
  interv    texte/Interv.saq        int32 count, records [int32 length][head up to +0x5C][6 strings]: 2 variants of
                                    the question, 4 answers. Effects of answer a: head +0x24 + a*8 = 2 x (kind, value)
                                    int16. Loader 0x0065F0B8 reads at most 0x80000 bytes.
  fort      texte/fort.saq          3 x int32 questions per level, int32 number of strings, int32 text size, offsets,
                                    text bytes stored inverted (255 - b). String 2k = question, 2k+1 = four answers
                                    separated by commas; the FIRST answer is the correct one (0x004A7599).
  rch       deb/MeineDialoge.rch    "V10", dialog table (offset, id), graphics, sounds, texts [id int16][text 0],
                                    dialogs. Dialog offsets are absolute and are shifted when the texts change length.
  praesid, vorstint, gegint, sukint   texte/*.txt, one text per line (CRLF); the number of lines must not change.
  textmodus texte/textmodus.bin     commentary of the text mode. int32 1, int32 5858, then nodes in pre-order:
                                    [int32 level][head 0x2A bytes][5 x int16 number of variants per language]
                                    [per language: first text 0, then the variants 0 ...], padded with 0 to a
                                    multiple of 4. Loader 0x007345DA / 0x007344F0 / 0x0073417D: a node with a lower
                                    level ends the children of the current one; language 0 is German, 1 English.
                                    The loader reads at most 0x200000 bytes. A text that starts with "KEIN T" marks
                                    the end of a chain (0x007370F8, 0x007385ED). Head +4 (word) is the number of a
                                    heading (0 for sentences), head +6 (word) a weight.
"""
import json
import os
import struct
import sys

CP = 'cp1252'
EREIGNIS_SIZE, EREIGNIS_COUNT = 273692, 2483
INTERV_MAX = 0x80000
TEXTMODUS_MAX = 0x200000
TXT = {'praesid': 'Praesid.txt', 'vorstint': 'VorstInt.txt', 'gegint': 'gegint.txt', 'sukint': 'sukint.txt'}
FILES = {'ereignis': ('texte', 'Ereignis.saq'), 'interv': ('texte', 'Interv.saq'), 'fort': ('texte', 'fort.saq'),
         'rch': ('deb', 'MeineDialoge.rch'), 'textmodus': ('texte', 'textmodus.bin')}
FILES.update({k: ('texte', v) for k, v in TXT.items()})


class Fehler(Exception):
    pass


_UNDEF = {0x81, 0x8D, 0x8F, 0x90, 0x9D}                   # bytes without a character in cp1252 (kept as U+0081 ...)


def dec(b):
    try:
        return b.decode(CP)
    except UnicodeDecodeError:
        return ''.join(chr(x) if x in _UNDEF else bytes([x]).decode(CP) for x in b)


def enc(t):
    try:
        return t.encode(CP)
    except UnicodeEncodeError:
        out = bytearray()
        for ch in t:
            if ord(ch) in _UNDEF:
                out.append(ord(ch))
            else:
                try:
                    out += ch.encode(CP)
                except UnicodeEncodeError:
                    raise Fehler(f'Zeichen {ch!r} gibt es im Zeichensatz des Spiels (Windows-1252) nicht')
        return bytes(out)


def find(folder, sub, name):
    """Path of a game file, ignoring upper and lower case (the game does the same)."""
    d = os.path.join(folder, sub)
    for f in os.listdir(d):
        if f.lower() == name.lower():
            return os.path.join(d, f)
    raise Fehler(f'{sub}\\{name} fehlt in {folder}')


# ---------------------------------------------------------------- Ereignis.saq
def ereignis_read(data):
    size, count = struct.unpack_from('<ii', data, 0)
    if size != EREIGNIS_SIZE or count != EREIGNIS_COUNT or len(data) < 8 + size:
        raise Fehler('Ereignis.saq: unerwartete Größe oder Anzahl')
    key, out = size & 0xFF, bytearray()
    for b in data[8:8 + size]:
        out.append(b ^ key)
        key = b
    parts = bytes(out).split(b'\0')
    return {'texts': [dec(p) for p in parts[:count]], 'tail': data[8 + size:]}


def ereignis_write(c):
    raw = b''.join(enc(t) + b'\0' for t in c['texts'])
    if len(c['texts']) != EREIGNIS_COUNT:
        raise Fehler('Ereignis.saq: Anzahl der Texte geändert')
    if len(raw) > EREIGNIS_SIZE:
        raise Fehler(f'Ereignis.saq: {len(raw) - EREIGNIS_SIZE} Bytes zu lang (Gesamtlänge ist fest)')
    raw += b'\0' * (EREIGNIS_SIZE - len(raw))
    key, out = EREIGNIS_SIZE & 0xFF, bytearray()
    for b in raw:
        key ^= b
        out.append(key)
    return struct.pack('<ii', EREIGNIS_SIZE, EREIGNIS_COUNT) + bytes(out) + c['tail']


# ---------------------------------------------------------------- Interv.saq
def interv_read(data):
    n, = struct.unpack_from('<i', data, 0)
    p, recs = 4, []
    for _ in range(n):
        length, = struct.unpack_from('<i', data, p)
        r = data[p:p + length]
        parts = r[0x5C:].split(b'\0')
        if len(parts) != 7 or parts[6] != b'':
            raise Fehler('Interv.saq: Datensatz ohne sechs Texte')
        recs.append({'head': r[4:0x5C], 'texts': [dec(t) for t in parts[:6]]})
        p += length
    return {'recs': recs, 'tail': data[p:]}


def interv_write(c):
    out = bytearray(struct.pack('<i', len(c['recs'])))
    for r in c['recs']:
        body = r['head'] + b''.join(enc(t) + b'\0' for t in r['texts'])
        out += struct.pack('<i', len(body) + 4) + body
    tail = c['tail'][:max(0, INTERV_MAX - len(out))]      # filler bytes behind the last record, never read
    if len(out) > INTERV_MAX:
        raise Fehler(f'Interv.saq: {len(out) - INTERV_MAX} Bytes zu lang (höchstens {INTERV_MAX})')
    return bytes(out) + tail


def interv_effects(head):
    """[[(kind, value), (kind, value)] for each of the 4 answers]; head starts at record offset 4."""
    v = struct.unpack_from('<16h', head, 0x20)
    return [[(v[a * 4], v[a * 4 + 1]), (v[a * 4 + 2], v[a * 4 + 3])] for a in range(4)]


# ---------------------------------------------------------------- fort.saq
def fort_read(data):
    l0, l1, l2, n, size = struct.unpack_from('<5i', data, 0)
    offs = struct.unpack_from(f'<{n}i', data, 20)
    base = 20 + 4 * n
    text = bytes(255 - b for b in data[base:base + size])
    if base + size != len(data) or n != 2 * (l0 + l1 + l2):
        raise Fehler('fort.saq: unerwarteter Aufbau')
    strs = [dec(text[o:text.index(b'\0', o)]) for o in offs]
    return {'levels': [l0, l1, l2], 'texts': strs}


def fort_write(c):
    offs, text = [], bytearray()
    for i, t in enumerate(c['texts']):
        if i % 2 and len(t.split(',')) != 4:
            raise Fehler(f'fort.saq: Frage {i // 2 + 1} braucht genau vier durch Komma getrennte Antworten')
        offs.append(len(text))
        text += enc(t) + b'\0'
    if len(c['texts']) != 2 * sum(c['levels']):
        raise Fehler('fort.saq: Anzahl der Fragen geändert')
    return (struct.pack('<5i', *c['levels'], len(offs), len(text)) + struct.pack(f'<{len(offs)}i', *offs)
            + bytes(255 - b for b in text))


# ---------------------------------------------------------------- MeineDialoge.rch
def rch_read(data):
    if data[:4] != b'V10\0':
        raise Fehler('MeineDialoge.rch: Kennung V10 fehlt')
    nd, = struct.unpack_from('<i', data, 4)
    table = [struct.unpack_from('<iI', data, 16 + 8 * i) for i in range(nd)]
    p = 16 + 8 * nd
    for _ in range(2):                                    # graphics, sounds: [count] then [id][name 0][pad]
        cnt, = struct.unpack_from('<H', data, p)
        p += 2
        for _ in range(cnt):
            p = (data.index(b'\0', p + 2) + 2) & ~1       # entries are padded to an even length
    start = p
    cnt, = struct.unpack_from('<H', data, p)
    p += 2
    ids, texts = [], []
    for _ in range(cnt):
        e = data.index(b'\0', p + 2)
        ids.append(struct.unpack_from('<H', data, p)[0])
        texts.append(dec(data[p + 2:e]))
        p = (e + 2) & ~1                                  # padded with 0xCD to an even length
    first = min(o for o, _ in table)
    if p != first or ids != sorted(set(ids)):
        raise Fehler('MeineDialoge.rch: unerwarteter Aufbau des Textabschnitts')
    return {'head': data[:16], 'table': table, 'mid': data[16 + 8 * nd:start], 'ids': ids, 'texts': texts,
            'dialogs': data[first:], 'first': first}


def rch_write(c):
    sec = bytearray(struct.pack('<H', len(c['ids'])))
    for i, t in zip(c['ids'], c['texts']):
        sec += struct.pack('<H', i) + enc(t) + b'\0'
        if len(sec) % 2:
            sec.append(0xCD)
    delta = 16 + 8 * len(c['table']) + len(c['mid']) + len(sec) - c['first']
    table = b''.join(struct.pack('<iI', o + delta, i) for o, i in c['table'])
    return c['head'] + table + c['mid'] + bytes(sec) + c['dialogs']


# ---------------------------------------------------------------- textmodus.bin
def textmodus_read(data):
    p, nodes = 8, []
    while p < len(data):
        level, = struct.unpack_from('<i', data, p)
        head = data[p + 4:p + 0x2E]
        counts = struct.unpack_from('<5h', data, p + 0x2E)
        q, langs = p + 0x38, []
        for n in counts:
            texts = []
            for _ in range(n + 1):                        # the first text and n variants
                e = data.index(b'\0', q)
                texts.append(data[q:e])
                q = e + 1
            langs.append(texts)
        q += -q % 4
        nodes.append({'level': level, 'head': head, 'texts': [dec(t) for t in langs[0]], 'other': langs[1:]})
        p = q
    if p != len(data):
        raise Fehler('textmodus.bin: unerwartetes Ende')
    return {'kopf': data[:8], 'nodes': nodes}


def textmodus_write(c):
    out = bytearray(c['kopf'])
    for n in c['nodes']:
        langs = [[enc(t) for t in n['texts']]] + n['other']
        out += struct.pack('<i', n['level']) + n['head'] + struct.pack('<5h', *(len(x) - 1 for x in langs))
        for texts in langs:
            for t in texts:
                out += t + b'\0'
        out += b'\0' * (-len(out) % 4)
    if len(out) > TEXTMODUS_MAX:
        raise Fehler(f'textmodus.bin: {len(out) - TEXTMODUS_MAX} Bytes zu lang (höchstens {TEXTMODUS_MAX})')
    return bytes(out)


# ---------------------------------------------------------------- *.txt
def txt_read(data):
    lines = dec(data).split('\r\n')
    return {'texts': lines}


def txt_write(c):
    if any('\n' in t or '\r' in t for t in c['texts']):
        raise Fehler('Textdatei: Zeilenumbruch in einem Text')
    return enc('\r\n'.join(c['texts']))


READ = {'ereignis': ereignis_read, 'interv': interv_read, 'fort': fort_read, 'rch': rch_read,
        'textmodus': textmodus_read}
WRITE = {'ereignis': ereignis_write, 'interv': interv_write, 'fort': fort_write, 'rch': rch_write,
         'textmodus': textmodus_write}
for _k in TXT:
    READ[_k], WRITE[_k] = txt_read, txt_write


def load(folder):
    out = {}
    for k, (sub, name) in FILES.items():
        path = find(folder, sub, name)
        data = open(path, 'rb').read()
        out[k] = {'path': path, 'data': data, 'c': READ[k](data)}
    return out


def flat(k, c):
    """{key: text} of one container; keys are stable and used by the catalogue and by text packages."""
    if k == 'ereignis':
        return {str(i + 1): t for i, t in enumerate(c['texts'])}
    if k == 'interv':
        names = ('F1', 'F2', 'A1', 'A2', 'A3', 'A4')
        return {f'{struct.unpack_from("<i", r["head"], 0)[0]}.{names[j]}': t
                for r in c['recs'] for j, t in enumerate(r['texts'])}
    if k == 'fort':
        return {f'{i // 2 + 1}.{"FA"[i % 2]}': t for i, t in enumerate(c['texts'])}
    if k == 'rch':
        return {str(i): t for i, t in zip(c['ids'], c['texts'])}
    if k == 'textmodus':
        return {f'{i + 1}.{j}': t for i, n in enumerate(c['nodes']) for j, t in enumerate(n['texts'])}
    return {str(i + 1): t for i, t in enumerate(c['texts'])}


def put(k, c, key, text):
    if k == 'interv':
        nr, name = key.split('.')
        r = next(r for r in c['recs'] if struct.unpack_from('<i', r['head'], 0)[0] == int(nr))
        r['texts'][('F1', 'F2', 'A1', 'A2', 'A3', 'A4').index(name)] = text
    elif k == 'fort':
        nr, name = key.split('.')
        c['texts'][(int(nr) - 1) * 2 + 'FA'.index(name)] = text
    elif k == 'rch':
        c['texts'][c['ids'].index(int(key))] = text
    elif k == 'textmodus':
        nr, j = key.split('.')
        c['nodes'][int(nr) - 1]['texts'][int(j)] = text
    else:
        c['texts'][int(key) - 1] = text


def main(a):
    if len(a) >= 2 and a[0] == 'pruefen':
        ok = True
        for k, f in load(a[1]).items():
            same = WRITE[k](f['c']) == f['data']
            ok &= same
            print(f'{k:9} {len(flat(k, f["c"])):5} Texte  {"gleich" if same else "ABWEICHUNG"}  {f["path"]}')
        return 0 if ok else 1
    if len(a) >= 3 and a[0] == 'export':
        json.dump({k: flat(k, f['c']) for k, f in load(a[1]).items()}, open(a[2], 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=0)
        return 0
    if len(a) >= 4 and a[0] == 'import':
        files, new = load(a[1]), json.load(open(a[2], encoding='utf-8'))
        for k, f in files.items():
            old = flat(k, f['c'])
            ch = {key: t for key, t in new.get(k, {}).items() if old.get(key) != t}
            for key, t in ch.items():
                put(k, f['c'], key, t)
            if ch:
                sub, name = FILES[k]
                os.makedirs(os.path.join(a[3], sub), exist_ok=True)
                open(os.path.join(a[3], sub, os.path.basename(f['path'])), 'wb').write(WRITE[k](f['c']))
                print(f'{k}: {len(ch)} Texte geändert')
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
