"""Readable listing of one or all script objects:  python -X utf8 tools/listing.py [B3.66 ...]"""
import sys
from script import *
from codec import decode


def val(p):
    t = p[0]
    if len(p) == 1 and (t < 5 or t > 0x8a): return '#%02x' % t
    if t in (0, 1): return str(p[1])
    if t in (2, 3): return '$%04x' % int.from_bytes(p[1:], 'little')
    if t == 4: return '$%08x' % int.from_bytes(p[1:], 'little')
    if 5 <= t <= 0x15: return str(t - 6)
    if t < 0x30: return f'v{t-0x16}'
    return 'x' + p.hex()


def show(ins):
    lab = sorted({p.target for x in ins for p in x.parts if isinstance(p, Jump)})
    for x in ins:
        s = f'L{x.off:04x}:' if x.off in lab else ''
        if x.kind == 'text':
            yield f'{s:7}{x.off:04x} "{decode(x.parts[0])}"'.replace('<0A>', '|')
        else:
            a = []
            for p in x.parts[1:]:
                if isinstance(p, Jump): a.append(('!' if p.flag else '') + f'L{p.target:04x}')
                elif x.kind in ('0B', '0D', '0E', '0C', '1D10', '1D16', '1D30', '18') and p is x.parts[1] and len(p) == 1: a.append(p.hex())
                elif x.kind in ('0D', '0E', '0F', '18', '19', '1A', '1B', '10', '11', '12', '13', '14', '15', '16', '17'): a.append(p.hex())
                else: a.append(val(p))
            yield f'{s:7}{x.off:04x} {x.kind} {" ".join(a)}'


if __name__ == '__main__':
    want = sys.argv[1:]
    for (r, e, i), o, d in load():
        name = f'{r}{e}.{i}'
        if want and name not in want and f'{r}{e}' not in want: continue
        print(f'## {name} @{o:06x} len {len(d)}')
        print('\n'.join(show(parse(d))))
