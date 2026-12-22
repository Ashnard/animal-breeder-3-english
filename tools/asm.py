"""Small SM83 assembler whose mnemonics are inverted from dis.py, so both always agree.

One instruction per line, `label:` definitions, `;` comments, `far BB:label|$addr`, `db $xx,...`.
Operands: $hex numbers, NAME equates, labels.
"""
import re
import sm83 as dis

_tab = {}


def _build():
    if _tab: return
    for op in range(256):
        if op in (0xcb, 0xe7): continue
        rom = bytes([op, 0x34, 0x12]) + bytes(2)
        n, s = dis.one(rom, 0, 0)
        if s.startswith('db'): continue
        if n == 2: key = re.sub(r'\$[0-9a-f]{2,4}$|\$34(?=\])|\$34', '#', s, count=1)
        elif n == 3: key = s.replace('$1234', '#')
        else: key = s
        if s.startswith('jr'): key = re.sub(r'\$[0-9a-f]{4}', '#', s)
        _tab.setdefault(key, (op, n))
    for cb in range(256):
        _tab[dis.one(bytes([0xcb, cb, 0]), 0, 0)[1]] = (0xcb, cb, 'cb')


def assemble(src, org, equ=None):
    """returns (bytes, labels)"""
    _build()
    equ = dict(equ or {})
    lines = []
    for ln in src.splitlines():
        ln = ln.split(';')[0].strip()
        while (m := re.match(r'([A-Za-z_.][\w.]*):\s*', ln)):
            lines.append(('label', m[1])); ln = ln[m.end():]
        if ln: lines.append(('ins', re.sub(r'\s+', ' ', ln).replace(', ', ',')))
    labels = {}

    def num(tok, pas):
        m = re.fullmatch(r'(.+?)([+-])(\w+|\$\w+)', tok)
        if m and m[1] not in ('',):
            a, b = num(m[1], pas), num(m[3], pas)
            return a + b if m[2] == '+' else a - b
        if tok.startswith('$'): return int(tok[1:], 16)
        if tok.isdigit(): return int(tok)
        if tok in equ: return equ[tok]
        if tok in labels: return labels[tok]
        if pas == 0: return org
        raise ValueError(f'undefined {tok}')

    def enc(s, pc, pas):
        if s in _tab:
            t = _tab[s]
            return bytes(t[:2]) if len(t) == 3 else bytes([t[0]])
        if s.startswith('db '):
            return bytes(num(t, pas) & 255 for t in s[3:].split(','))
        if s.startswith('far '):
            b, a = s[4:].split(':')
            return bytes([0xe7, int(b, 16)]) + num(a, pas).to_bytes(2, 'little')
        m = re.match(r'(jr|jp|call|ld|ldh|add|adc|sub|sbc|and|xor|or|cp)\b', s)
        if not m: raise ValueError(f'bad instruction {s!r}')
        cands = []
        for t in sorted(set(re.findall(r'(?<=[ ,\[])[\w.$+-]+', s)), key=len, reverse=True):
            key = re.sub(r'(?<=[ ,\[])' + re.escape(t) + r'(?=$|[\],])', '#', s, count=1) if s.count(t) == 1 else \
                s[::-1].replace(t[::-1], '#', 1)[::-1]
            if key in _tab: cands.append((key, t))
        if not cands: raise ValueError(f'bad instruction {s!r}')
        key, t = cands[0]
        op, n = _tab[key]
        v = num(t, pas)
        if m[1] == 'jr':
            d = v - (pc + 2)
            if pas and not -128 <= d < 128: raise ValueError(f'jr range {s} {d}')
            return bytes([op, d & 255])
        return bytes([op, v & 255]) if n == 2 else bytes([op]) + (v & 0xffff).to_bytes(2, 'little')

    for pas in (0, 1):
        pc = org; out = bytearray()
        for k, s in lines:
            if k == 'label': labels[s] = pc
            else:
                b = enc(s, pc, pas); out += b; pc += len(b)
    return bytes(out), labels


if __name__ == '__main__':
    code, lab = assemble('''
    start: ld hl,$1234
    ld a,[hl+]
    .l: srl h
    rr l
    dec a
    jr nz,.l
    ldh a,[$41]
    and $02
    bit 7,[hl]
    ld [$c067],a
    far 02:start
    call z,start
    ld bc,FOO+1
    ld b,$10
    cp $08
    ret nz
    ''', 0x4000, {'FOO': 0x5555})
    print(code.hex(' '), lab)
    a = 0
    while a < len(code):
        n, s = dis.one(code + bytes(3), 0, a); print(s); a += n
