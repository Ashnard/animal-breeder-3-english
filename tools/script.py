"""Decompiler / assembler for the game's script bytecode (interpreter at 01:5310).

An object parses to a list of Ins(off, kind, parts). parts is a list of bytes and Jump objects; `kind` is the
opcode name ('text' for printable runs). Jumps are 15-bit signed, relative to the byte after the operand, with
bit 15 as an independent flag.
"""
from collections import namedtuple
import objects

SIG = {0x00: '', 0x01: 'bVV', 0x02: 'Vb', 0x03: 'VbVV', 0x04: 'VbV', 0x05: 'VV#', 0x06: 'VV#', 0x07: 'V#',
       0x08: '', 0x09: 'J', 0x0A: '', 0x0B: 'bV', 0x0C: 'b', 0x0D: 'bb', 0x0E: 'bb', 0x0F: 'w',
       0x18: 'Jw', 0x19: 'Jw', 0x1A: 'Jw', 0x1B: 'Jw', 0x1C: 'n'}
SIG.update({i: 'b' for i in range(0x10, 0x18)})
EXT = {0x00: 'JV', 0x01: 'JVV', 0x02: 'JV', 0x03: 'JVV', 0x04: 'JV', 0x05: 'JVV', 0x08: 'V', 0x0E: 'VVVVV', 0x0F: '',
       0x10: 'VVVVb', 0x11: 'VVVVVVVVb', 0x12: 'V', 0x13: 'V', 0x14: 'b', 0x15: 'b', 0x16: 'bVVVVVV', 0x17: 'b',
       0x18: 'bVVVV', 0x19: 'VVVVVV', 0x1A: '', 0x1B: 'VVV', 0x1C: 'VVVbbVVV', 0x1D: 'VVV', 0x1E: 'bb', 0x1F: 'VVb',
       0x20: 'VVV', 0x21: '', 0x22: 'V', 0x23: 'b', 0x24: 'bV', 0x25: 'V', 0x26: 'bV', 0x27: 'b', 0x28: 'VVV',
       0x29: 'VVb', 0x2A: 'VVb', 0x2B: 'VVV', 0x2C: 'VV', 0x2D: 'VV', 0x2E: 'VV', 0x2F: 'VVb', 0x30: 'VVb',
       0x31: 'Vb', 0x32: 'VV', 0x33: '', 0x34: 'VVVb', 0x35: 'bb', 0x36: 'VVVV', 0x37: 'VVVVVVV', 0x38: 'V',
       0x39: 'VV', 0x3A: '', 0x3B: 'V', 0x3C: 'V', 0x3D: 'VVb', 0x3E: 'VVVV', 0x3F: 'VVVV', 0x40: '', 0x41: 'V',
       0x42: 'V', 0x43: '', 0x44: 'VV', 0x45: 'Vb', 0x46: 'VV', 0x47: 'V', 0x48: 'b', 0x49: 'VV', 0x4A: 'VVV',
       0x4B: 'VV', 0x4C: 'V', 0x4D: 'V', 0x4E: 'Vb', 0x4F: 'VV', 0x50: 'Vb', 0x51: 'VV', 0x52: 'VV', 0x53: 'VV',
       0x54: 'V', 0x55: 'V', 0x56: 'bb', 0x57: 'V', 0x58: 'V', 0x59: 'V', 0x5A: 'VVVVVV', 0x5B: 'VV', 0x5C: 'V'}
VLEN = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 0x30: 3}
VMAX = 0x8a

Ins = namedtuple('Ins', 'off kind parts')
Jump = namedtuple('Jump', 'flag target')      # target: object-relative offset


class Bad(Exception):
    pass


def parse(data):
    out = []
    i = 0
    n = len(data)

    def take(k):
        nonlocal i
        if i + k > n: raise Bad(f'overrun at {i:04x}')
        i += k
        return data[i - k:i]

    def value(parts):
        t = take(1)
        if t[0] > VMAX: raise Bad(f'value type {t[0]:02x} at {i-1:04x}')
        parts.append(t + take(VLEN.get(t[0], 0)))

    def jump(parts):
        v = int.from_bytes(take(2), 'little')
        d = v & 0x7fff
        if d & 0x4000: d -= 0x8000
        parts.append(Jump(v >> 15, i + d))

    def sig(s, parts):
        for c in s:
            if c == 'b': parts.append(take(1))
            elif c == 'w': parts.append(take(2))
            elif c == 'V': value(parts)
            elif c == 'J': jump(parts)
            elif c == 'n':
                t = take(1); parts.append(t)
                if t[0] > 4: raise Bad(f'name type {t[0]:02x}')
                if t[0] == 3: value(parts)
            elif c == '#':
                while True:
                    k = take(1); parts.append(k)
                    kind = take(1); parts.append(kind)
                    if kind[0]: jump(parts)
                    else: parts.append(take(2))
                    if k[0] == 0xff: break

    while i < n:
        at = i
        c = data[i]
        if c >= 0x20 or c == 0x0A:
            while i < n and (data[i] >= 0x20 or data[i] == 0x0A): i += 1
            out.append(Ins(at, 'text', [data[at:i]]))
            continue
        i += 1
        if c in (0x1D, 0x1E, 0x1F):
            x = take(1)[0]
            if x not in EXT: raise Bad(f'ext {x:02x} at {at:04x}')
            parts = [bytes([c, x])]
            sig(EXT[x], parts)
            out.append(Ins(at, f'1D{x:02X}', parts))
        else:
            parts = [bytes([c])]
            sig(SIG[c], parts)
            out.append(Ins(at, f'{c:02X}', parts))
    # Branches may merge in the middle of a text run: split runs at jump targets.
    cuts = {p.target for x in out for p in x.parts if isinstance(p, Jump)}
    res = []
    for x in out:
        if x.kind == 'text':
            end = x.off + len(x.parts[0])
            for c in sorted(c for c in cuts if x.off < c < end) + [end]:
                res.append(Ins(x.off, 'text', [data[x.off:c]]))
                x = Ins(c, 'text', [])
        else:
            res.append(x)
    return res


def check(ins, size):
    starts = {x.off for x in ins}
    for x in ins:
        for p in x.parts:
            if isinstance(p, Jump) and p.target not in starts:
                raise Bad(f'jump at {x.off:04x} to {p.target:04x} is not an instruction start')


def assemble(ins, text=None):
    """text: {off: replacement bytes} for whole instructions."""
    text = text or {}
    size = lambda x: len(text[x.off]) if x.off in text else sum(2 if isinstance(p, Jump) else len(p) for p in x.parts)
    pos, new = 0, {}
    for x in ins:
        new[x.off] = pos
        pos += size(x)
    out = bytearray()
    for x in ins:
        if x.off in text:
            out += text[x.off]; continue
        for p in x.parts:
            if isinstance(p, Jump):
                d = new[p.target] - (len(out) + 2)
                if not -0x4000 <= d < 0x4000: raise Bad('jump out of range')
                out += ((d & 0x7fff) | p.flag << 15).to_bytes(2, 'little')
            else:
                out += p
    assert len(out) == pos
    return bytes(out)


def load(rom=objects.ROM):
    for r, e, i, o, l in objects.walk(rom):
        yield (r, e, i), o, rom[o:o + l]


if __name__ == '__main__':
    good = bad = 0
    import collections
    ops = collections.Counter()
    for key, o, d in load():
        try:
            ins = parse(d); check(ins, len(d))
            assert assemble(ins) == d, 'roundtrip'
            if ins[-1].kind not in ('00', '09', '0E', '05', '06', '07'): print('odd end', key, ins[-1])
            good += 1
            ops.update(x.kind for x in ins)
        except (Bad, AssertionError) as ex:
            bad += 1
            print(key, hex(o), len(d), ex)
    print(good, 'ok', bad, 'bad')
    print(ops)
