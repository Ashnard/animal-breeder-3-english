"""Fit the English script into its windows and rebuild every script object.

script/en*.txt lines are "KEY<TAB>TEXT". KEY is a unit number (tools/units.py lists them with the Japanese) or OBJECT@NUMBER to override
it in one object. TEXT: | newline, ^ page break, @N pen to cell N, {1C00} inline op, <none> removes the unit.
"""
import collections, re, sys
from pathlib import Path
import font, objects, script, units
from codec import encode

ROOT = Path(__file__).resolve().parents[1]
PAGE = bytes.fromhex('0d0043 1d21')
WIDE = 0xA0
TOKEN = re.compile(r'\{([0-9A-F]+)\}|@(\d+)|.', re.S)
RESERVE = {'1C00': 48, '1C01': 88, '1C02': 88, '1C04': 48, '1D082F': 12, '1D082E': 5, '1D082D': 15, '1D081A': 15, '1D0822': 12}

# windows opened by the caller: (columns, rows)
BOX = {'B7.1': (17, 3), 'B10.1': (11, 1), 'B10.2': (17, 3), 'B11.0': (8, 5), 'B11.1': (8, 3), 'B2.2': (14, 3), 'B13.43': (14, 1)}
BOX |= {f'B2.{i}': (18, 3) for i in range(7, 11)}
BOX |= {f'B3.{i}': (14, 3) for i in range(75, 87)}
BOX |= {f'B0.{i}': (6, 1) for i in range(50, 55)}
BOX |= {'B1.7': (14, 3), 'B1.1': (13, 1), 'B1.10': (13, 1)}
SPLIT = {('B', 7, 1): 200}      # too long for one bank in English: entries move to objects of an unused category
def window(x, y, w, h, style=1):
    """op 1D0E with literal operands"""
    return bytes([0x1D, 0x0E]) + b''.join(bytes([v + 6]) if v < 16 else bytes([0, v]) for v in (x, y, w, h, style))


# other instructions to replace: {object: {offset: bytes}}
PATCH = {
    ('B', 7, 0): {0xcc: window(11, 2, 8, 5)},              # encyclopedia entry: the class text now starts with the name
    ('B', 2, 3): {0x4ae: bytes.fromhex('0b180010')},      # ranking: points from cell 13 -> 16, over their old label
    ('B', 10, 0): {0x21: window(8, 3, 11, 14)},            # encyclopedia list: 8 -> 11 cells
}
# operand bytes to change: {object: {instruction offset: {byte position: value}}}; a small literal v is stored as v+6
NUDGE = {
    ('B', 0, 48): {0x7f: {2: 9}, 0x93: {2: 9}}                                   # HUD: month tens 0 -> 3,
        | {o: {2: 11} for o in range(0xd0, 0x171, 16)}                           # month ones 2 -> 5,
        | {o: {2: 16} for o in range(0x198, 0x1d9, 16)},                         # week 7 -> 10, after their labels
    ('B', 2, 0): {0x8f: {2: 14}, 0xc9: {2: 14}, 0x5c: {6: 156}},                             # zoo list: species from cell 9 -> 8; pet names stay
    ('B', 9, 7): {0x4e: {2: 13}},                                                # status: species name from cell 7, without a label
}
SOFT_HYPHEN = {'Palaeobatrachus': 'Palaeo-|batrachus', 'Palaeomastodon': 'Palaeo-|mastodon', 'Aegyptopithecus': 'Aegypto-|pithecus'}


def tsv(name):
    return [l.split('\t') for l in (ROOT / 'script' / name).read_text('utf8').splitlines() if l]


def advance(s, x=0):
    """pen position after s, starting at x"""
    for m in TOKEN.finditer(s):
        if m[1]: x += RESERVE[m[1]]
        elif m[2]: x = max(x, 8 * int(m[2]))
        else: x += font.width(m[0])
    return x


def wrap(s, width):
    """lines of s, broken at spaces so that nothing passes width pixels (the last column of a glyph is blank)"""
    out = []
    for part in s.split('|'):
        line = ''
        for word in part.split(' '):
            new = line + ' ' + word if line else word
            if line and advance(new) - 1 > width:
                out.append(line); new = word
            line = new
        out.append(line)
    return out


def emit(line):
    """bytes of one line; @N becomes 3-pixel spaces and 8-pixel blank cells"""
    out = bytearray(); x = 0
    for m in TOKEN.finditer(line):
        if m[1]:
            out += bytes.fromhex(m[1]); x += RESERVE[m[1]]
        elif m[2]:
            gap = 8 * int(m[2]) - x
            wide, thin = min(((w, (gap - 8 * w) // 3) for w in range(gap // 8 + 1) if (gap - 8 * w) % 3 == 0), key=sum, default=(None, 0))
            if wide is None: raise ValueError(f'cannot align {line!r}: gap {gap}')
            out += b' ' * thin + bytes([WIDE]) * wide; x += gap
        else:
            out += encode(m[0]); x += font.width(m[0])
    return bytes(out)


def translations():
    """(numbered units in order, {key: English})"""
    names = dict(tsv('names.tsv')); taxa = dict(tsv('taxa.tsv'))
    en = {}
    for f in sorted((ROOT / 'script').glob('en*.txt')):
        for row in tsv(f.name):
            if len(row) != 2 or row[0] in en: raise ValueError(f'{f.name}: {row}')
            en[row[0]] = row[1]
    order = []; number = {}
    species = names_by_index(names)
    entry = iter(species)
    for u in units.every():
        if u.jp not in number: number[u.jp] = len(number) + 1; order.append(u)
        k = str(number[u.jp]); o = f'{u.key[0]}{u.key[1]}.{u.key[2]}'
        if o == 'B11.0':
            order_jp, fam = u.jp.rstrip('|').split('|', 1)
            name = next(entry)
            if order_jp.strip() == '-': t = '-|-'
            else:
                t = f"{taxa[order_jp]}|{taxa[fam]}"
                if fam != 'ふめい' and len(wrap(t + ' family', 64)) <= 3: t += ' family'
            head = SOFT_HYPHEN.get(name, name)
            head = '|'.join((wrap(head, 64) + [''])[:2])
            en[f'{o}@{u.off:04x}'] = head + '|' + t
        elif k not in en and u.jp.rstrip('|') in names:
            en[k] = names[u.jp.rstrip('|')]
    return order, number, en


def names_by_index(names):
    """English names in the encyclopedia's order (the order of B10.1)"""
    return [names[u.jp.rstrip('|')] for u in units.units(('B', 10, 1)) if u.jp.rstrip('|') != '--------']


def layout(u, text, warn):
    """replacement bytes for a unit"""
    o = f'{u.key[0]}{u.key[1]}.{u.key[2]}'
    if text == '<none>': return b''
    if not u.jp.strip(' |'):                                  # blank runs erase fields cell by cell
        return b''.join(bytes([WIDE]) if c == ' ' else b'\n' for c in (u.jp if text.strip(' |') else text) if c in ' |')
    box = u.box[2:4] if isinstance(u.box, tuple) else BOX.get(o)
    nl = u.jp.endswith('|')
    if u.box == 'direct' or box is None or None in box or u.key[0] == 'A':
        if '|' in text: raise ValueError(f'{o}: newline in a direct field: {text}')
        return emit(text) + (b'\n' if nl else b'')
    w, h = box
    pages = [wrap(p, 8 * w) for p in text.split('^')]
    for p in pages:
        if len(p) > h: warn(f'{o} {w}x{h} {len(p)} lines: ' + ' / '.join(p))
        for l in p:
            if advance(l) - 1 > 8 * w: warn(f'{o} {w}x{h} too wide ({advance(l) - 1}): {l}')
    return (b'\n' + PAGE).join(b'\n'.join(map(emit, p)) for p in pages) + (b'\n' if nl else b'')


def rebuild(warn):
    """{(root, cat, idx): new object bytes} for every object whose text changed"""
    order, number, en = translations()
    out = {}; missing = {}; used = set()
    for key, off, data in script.load():
        o = f'{key[0]}{key[1]}.{key[2]}'
        rep = dict(PATCH.get(key, {})); moved = []
        for at, change in NUDGE.get(key, {}).items():
            n = next(sum(map(len, x.parts)) for x in script.parse(data) if x.off == at); b = bytearray(data[at:at + n])
            for i, v in change.items(): b[i] = v
            rep[at] = bytes(b)
        for u in units.units(key):
            n = str(number[u.jp])
            k = next((k for k in (f'{o}@{u.off:04x}', f'{o}@{n}', n) if k in en), None)
            used.add(k)
            if k is None:
                if u.jp.strip(' |-?0123456789.'):
                    if key[0] != 'A': missing[n] = u.jp
                    continue
                text = u.jp
            else: text = en[k]
            if text != '<none>' and sorted(re.findall(r'\{\w+\}', text)) != sorted(re.findall(r'\{\w+\}', u.jp)): warn(f'{o} {k}: tokens differ: {u.jp} -> {text}')
            b = layout(u, text, warn)
            if key in SPLIT:
                moved.append(b + b'\0'); b = bytes([0x0D, SPLIT[key], len(moved) - 1])
            for i, x in enumerate(u.ins): rep[x.off] = b if i == 0 else b''
        for i, b in enumerate(moved): out['B', SPLIT[key], i] = b
        if rep:
            new = script.assemble(script.parse(data), rep)
            script.parse(new)
            if new != data: out[key] = new
    for n, jp in missing.items(): warn(f'untranslated {n}: {jp}')
    for k in en.keys() - used: warn(f'unused key {k}')
    return out


RANKERS = ['Riki', 'Paro', 'Jane', 'Maru', 'Taro', 'Jiro', 'Makiyo']    # the game stores pet names of up to 6 letters


def rankers(im):
    """first entries of the appraiser's ranking: species, points (words), name, 0; read in order by 03:403F, moved to the bank's blank end"""
    a = 0xc432; out = b''
    for name in RANKERS:
        z = im.src.index(0, a + 4)
        out += im.src[a:a + 4] + name.encode() + b'\0'; a = z + 1
    im.put(0xeec0, out, bytes(len(out)))
    im.put(0xc03f, bytes.fromhex('11c06e'), bytes.fromhex('113244'))


def install(im, warn=lambda s: print('text:', s, file=sys.stderr)):
    new = rebuild(warn)
    entries = {}
    for name, base in (('A', objects.A), ('B', objects.B)):
        for e in range(objects.w(base)):
            t = objects.ptr(base + 2 + 3 * e)
            if name == 'B' and t == objects.EMPTY: continue
            for i in range(objects.w(t)): entries[name, e, i] = t + 2 + 3 * i
    store = im.store
    far = lambda bank, a: bytes([bank]) + a.to_bytes(2, 'little')
    extra = {c: {} for c in SPLIT.values()}
    for key, data in sorted(new.items(), key=lambda kv: -len(kv[1])):
        index = bytes([key[2]]) if key[1] in extra else im.src[objects.ptr(entries[key]) - 3:][:1]
        bank, a = store(index + len(data).to_bytes(2, 'little') + data)
        if key[1] in extra: extra[key[1]][key[2]] = far(bank, a + 3)
        else: im.put(entries[key], far(bank, a + 3))
    for c, table in extra.items():
        e = objects.B + 2 + 3 * c
        if objects.ptr(e) != objects.EMPTY: raise ValueError(f'category {c} is in use')
        im.put(e, far(*store(len(table).to_bytes(2, 'little') + b''.join(table[i] for i in range(len(table))))))
    rankers(im)
    print('text:', len(new), 'objects')


if __name__ == '__main__':
    log = []
    rebuild(log.append)
    print('\n'.join(log)); print(len(log), 'warnings')
