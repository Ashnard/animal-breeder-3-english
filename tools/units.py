"""Translation units: runs of text plus inline tokens, split at control ops and jump targets.

Notation: | newline, {1C00} and similar = inline op kept by the translator, dictionary ops 10-17 are expanded.
"""
import collections, re, sys
import script
from script import parse, load, Jump
from codec import decode

DICT = {f'{i:02X}' for i in range(0x10, 0x18)}
SOFT = {'text', '1C', '1D08'} | DICT
Unit = collections.namedtuple('Unit', 'key off end jp box ins prev next')
OBJ = {k: (o, d) for k, o, d in load()}


def expand(cat, idx, depth=0):
    d = OBJ['A', cat, idx][1]
    out = ''
    for x in parse(d):
        if x.kind == 'text': out += decode(x.parts[0])
        elif x.kind in DICT and depth < 4: out += expand(int(x.kind, 16) - 0x10, x.parts[1][0], depth + 1)
    return out


def imm(p):
    return p[0] - 6 if 5 <= p[0] <= 0x15 else p[1] if p[0] in (0, 1) else None


def render(ins):
    out = ''
    for x in ins:
        if x.kind == 'text': out += decode(x.parts[0]).replace('<0A>', '|')
        elif x.kind in DICT: out += expand(int(x.kind, 16) - 0x10, x.parts[1][0])
        else: out += '{' + b''.join(x.parts).hex().upper() + '}'
    return out


def units(key):
    ins = parse(OBJ[key][1])
    targets = {p.target for x in ins for p in x.parts if isinstance(p, Jump)}
    box = None; cur = []; prev = None
    res = []

    def flush(nxt):
        nonlocal cur
        if any(x.kind == 'text' or x.kind in DICT for x in cur):
            last = cur[-1]
            res.append(Unit(key, cur[0].off, last.off + sum(2 if isinstance(p, Jump) else len(p) for p in last.parts),
                            render(cur), box, tuple(cur), prev, nxt))
        cur = []

    for x in ins:
        if x.off in targets: flush(x.kind)
        if x.kind in SOFT:
            cur.append(x)
        else:
            flush(x.kind)
            if x.kind == '1D0E':
                v = [imm(p) for p in x.parts[1:]]
                box = tuple(v)
            elif x.kind == '1D32': box = 'direct'
            elif x.kind == '1D33': box = None
            prev = b''.join(p if isinstance(p, bytes) else b'' for p in x.parts).hex().upper()
    flush(None)
    return res


def every():
    for key in OBJ:
        yield from units(key)


if __name__ == '__main__':
    seen = {}
    n = 0; chars = 0
    last = None
    for u in every():
        name = f'{u.key[0]}{u.key[1]}.{u.key[2]}'
        if name != last:
            print(f'## {name}'); last = name
        b = u.box if not isinstance(u.box, tuple) else f'{u.box[2]}x{u.box[3]}'
        if u.jp in seen:
            print(f'  ={seen[u.jp]}'); continue
        n += 1; seen[u.jp] = n; chars += len(u.jp)
        print(f'{n}\t[{b or "?"}]{"" if u.next in ("0D","00","09","1D33","1D18") else "<"+str(u.next)+">"} {u.jp}')
    print(n, chars, file=sys.stderr)
