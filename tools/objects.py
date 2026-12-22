"""Walk the script/text object directory.

Root A (06:5188) and root B (06:51A2): [count16][bank,lo,hi]*count -> table -> object.
An object pointer addresses the first data byte; its 16-bit length sits at pointer-2 and its index byte at -3.
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ROM = (ROOT / 'rom/animalbreeder3.gbc').read_bytes()
A, B = 0x19188, 0x191a2
EMPTY = 0x40278          # table shared by every unused root-B category


def w(o, rom=ROM): return rom[o] | rom[o + 1] << 8
def ptr(o, rom=ROM):
    b, a = rom[o], w(o + 1, rom)
    return b * 0x4000 + (a - 0x4000) if a >= 0x4000 else a


def walk(rom=ROM):
    """(root, category, index, data offset, length)"""
    for name, base in (('A', A), ('B', B)):
        for e in range(w(base, rom)):
            t = ptr(base + 2 + 3 * e, rom)
            if name == 'B' and t == EMPTY:
                continue
            for i in range(w(t, rom)):
                o = ptr(t + 2 + 3 * i, rom)
                yield name, e, i, o, w(o - 2, rom)


if __name__ == '__main__':
    sys.path.append(str(ROOT / 'tools'))
    from codec import decode
    import collections
    g = collections.defaultdict(list)
    for n, e, i, o, l in walk(): g[n, e].append((i, o, l))
    for (n, e), l in g.items():
        base = ptr((A if n == 'A' else B) + 2 + 3 * e)
        print(f'== {n}{e} table {base:06x} count {len(l)} span {min(o for _,o,_ in l):06x}-{max(o+k for _,o,k in l):06x} bytes {sum(k for *_,k in l)} max {max(k for *_,k in l)}')
        for i, o, k in l[:4]:
            print('  ', i, hex(o), ROM[o - 3], k, decode(ROM[o:o + min(k, 60)]))
