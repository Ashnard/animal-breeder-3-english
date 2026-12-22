"""Paint on a decoded BG screen, then write its map and tiles back.

Colours are matched per cell palette, so one label list serves the colour and the monochrome copy.
"""
from collections import Counter
import font, objects, screens

NARROW = {k: v for k, v in zip(
    'ABDEHMPRSTWabcdefghiklmnopqrstuy', """3e053e 3f251a 3f211e 3f2521 3f043f 3f020c023f 3f0906 3f0936 222519 013f01 3f4038403f
    18243c 3f2418 182424 18243f 183428 043f05 48543c 3f0438 3d 3f1824 3f 3c043c0438 3c0438 182418 7c2418 18247c 3c04 282c14
    1f24 1c203c 4c503c""".split(), strict=True)}


def columns(s, room, tight=None):
    """list of column bytes for s, narrowing letters only as far as needed to fit room pixels"""
    normal = [font.COLUMNS[c] for c in s]
    size = lambda g: sum(len(x) // 2 + 1 for x in g) - 1
    g = normal
    if tight or size(g) > room:  # narrow the space first, then letters from the widest saving
        g = ['00' if c == ' ' else x for c, x in zip(s, normal)]
        order = sorted((i for i, c in enumerate(s) if c in NARROW), key=lambda i: (s[i].isupper(), len(NARROW[s[i]]) - len(g[i]), i))
        done = set()
        for i in order:
            if size(g) <= room and not tight: break
            if s[i] in done: continue
            done.add(s[i]); g = [NARROW[c] if c == s[i] else x for c, x in zip(s, g)]
    if size(g) > room: raise ValueError(f'{s!r} needs {size(g)}px, room {room}')
    out = []
    for x in g: out += [*bytes.fromhex(x), 0]
    return out[:-1]


lum = lambda c: (c & 31) * 3 + (c >> 5 & 31) * 6 + (c >> 10 & 31)


class Canvas:
    def __init__(self, src, at):
        s = self.s = screens.read(at, src)
        self.src = src; self.at = at; self.w = 8 * s.w; self.h = 8 * s.h
        self.px = [[0] * self.w for _ in range(self.h)]
        for i, (t, a) in enumerate(zip(s.tiles, s.attrs)):
            if t >= len(s.tileset): continue
            d = font.decode(src[s.tileset[t]:s.tileset[t] + 16])
            for y in range(8):
                for x in range(8):
                    self.px[8 * (i // s.w) + (7 - y if a & 64 else y)][8 * (i % s.w) + (7 - x if a & 32 else x)] = d[8 * y + x]
        self.orig = [r[:] for r in self.px]
        self.attrs = bytearray(s.attrs)

    def pal(self, x, y): return self.s.palettes[self.attrs[y // 8 * self.s.w + x // 8] & 7]
    def color(self, x, y): return self.pal(x, y)[self.px[y][x]]

    def put(self, x, y, c):
        p = self.pal(x, y); d = lambda v: sum(abs((v >> n & 31) - (c >> n & 31)) for n in (0, 5, 10))
        self.px[y][x] = min(range(4), key=lambda i: (d(p[i]), i))

    def inks(self, r):
        n = Counter(self.color(x, y) for y in range(r[1], r[3]) for x in range(r[0], r[2]))
        paper = n.most_common(1)[0][0]
        return paper, max(n, key=lambda c: abs(lum(c) - lum(paper)))

    def recolor(self, r, ink):
        """give cells of r that lack the ink colour a palette that has it and all colours they show"""
        for cy in range(r[1] // 8, (r[3] + 7) // 8):
            for cx in range(r[0] // 8, (r[2] + 7) // 8):
                cell = [(x, y) for y in range(8 * cy, 8 * cy + 8) for x in range(8 * cx, 8 * cx + 8)]
                if ink in self.pal(*cell[0]): continue
                shown = {q: self.color(*q) for q in cell}; i = cy * self.s.w + cx
                for n, p in enumerate(self.s.palettes):
                    if {ink, *shown.values()} <= set(p):
                        self.attrs[i] = self.attrs[i] & 0xf8 | n
                        for (x, y), c in shown.items(): self.px[y][x] = p.index(c)
                        break

    def fill(self, r, c):
        for y in range(r[1], r[3]):
            for x in range(r[0], r[2]): self.put(x, y, c)

    def move(self, r, x0, y0, paper):
        """move a rectangle of artwork, clearing where it was"""
        d = [[self.color(x, y) for x in range(r[0], r[2])] for y in range(r[1], r[3])]
        self.fill(r, paper)
        for j, row in enumerate(d):
            for i, c in enumerate(row): self.put(x0 + i, y0 + j, c)

    def text(self, x, y, s, ink, room=999, sx=1, sy=1, outline=None, tight=None):
        """draw s with its capital tops on row y; letter gaps stay one pixel at any scale; returns its width"""
        cols = columns(s, room, tight)
        left = []; pen = 0
        for v in cols: left.append(pen); pen += sx if v else 1
        dots = {(x + left[i] + k, y + sy * j + m) for i, v in enumerate(cols) for j in range(8) if v >> j & 1 for k in range(sx) for m in range(sy)}
        if outline is not None:
            for a, b in {(a + i, b + j) for a, b in dots for i in (-1, 0, 1) for j in (-1, 0, 1)} - dots: self.put(a, b, outline)
        for a, b in dots: self.put(a, b, ink)
        return pen

    def label(self, r, s, align='l', y=None, room=None, ink=None, clear=None, ref=None, **kw):
        """replace the lettering in rectangle r=(x0,y0,x1,y1) by s in the same two colours"""
        paper, dark = self.inks(ref or r)
        self.fill(clear or r, paper)
        if ink is None: self.recolor(r, dark)
        w = r[2] - r[0]; n = len(columns(s, room or w, kw.get('tight'))) * kw.get('sx', 1)
        x = r[0] + {'l': 0, 'c': (w - n + 1) // 2, 'r': w - n}[align]
        self.text(x, r[1] if y is None else y, s, dark if ink is None else ink, room or w, **kw)

    def commit(self, im, store, limit=256, own={}, reserve=(), release=()):
        """rewrite changed cells; tiles they alone used are recycled, further ones are appended.
        Direct printing writes into the tile a cell shows, so the maps reserve a blank tile per text cell; those stay
        unshared. reserve: further cells to treat so; release: cells to share again. own: {cell: tile id} the same with a fixed tile."""
        s = self.s; w = s.w
        ids = list(s.tiles); at = list(s.tileset)
        for t in own.values():                                  # move whatever else shows such a tile to a label tile
            if any(v == t for i, v in enumerate(ids) if i not in own):
                u = next(v for i, v in enumerate(ids) if i in own and v not in own.values())
                ids = [u if v == t else t if v == u else v for v in ids]; at[t], at[u] = at[u], at[t]
        s = s._replace(tiles=ids, tileset=at)
        uses = Counter(ids); blank = lambda t: len({p for p in font.decode(self.src[at[t]:at[t] + 16])}) == 1
        own = {i: t for i, t in enumerate(ids) if t < len(at) and uses[t] == 1 and i not in release and (i in reserve or blank(t))} | own
        cells = [i for i in range(w * s.h) if i in release or self.attrs[i] != s.attrs[i] or any(self.px[8 * (i // w) + y][8 * (i % w):][:8] != self.orig[8 * (i // w) + y][8 * (i % w):][:8] for y in range(8))]
        cells = [i for i in cells if i not in own and i not in reserve]
        kept = {t for i, t in enumerate(s.tiles) if i not in cells and i not in own and i not in reserve} | set(own.values())
        free = sorted({s.tiles[i] for i in [*cells, *reserve]} - kept)
        tiles = [bytes(self.src[o:o + 16]) for o in s.tileset]
        have = {d: t for t, d in reversed(list(enumerate(tiles))) if t not in free and t not in own.values()}
        out = {}
        for i in [*own, *cells, *(i for i in reserve if i not in own)]:
            a = s.attrs[i]; p = []
            for y in range(8):
                row = self.px[8 * (i // w) + (7 - y if a & 64 else y)][8 * (i % w):][:8]
                p += row[::-1] if a & 32 else row
            d = font.encode(p)
            if i in own: out[i] = own[i]; tiles[own[i]] = d; continue
            if i in reserve:
                if free: out[i] = free.pop(0); tiles[out[i]] = d
                else: out[i] = len(tiles); tiles.append(d)
                continue
            if d not in have:
                if free: have[d] = free.pop(0); tiles[have[d]] = d
                else: have[d] = len(tiles); tiles.append(d)
            out[i] = have[d]
        new = [out.get(i, t) for i, t in enumerate(s.tiles)]
        while free:                                            # give unused slots back: window text shares this pool
            last = len(tiles) - 1
            if last in free: free.remove(last)
            elif last in s.tiles or last in new:
                t = free.pop(0); tiles[t] = tiles[last]; new = [t if v == last else v for v in new]
            else: break
            tiles.pop()
        for i in [*cells, *own]:
            if self.attrs[i] != s.attrs[i]: im.put(s.map + 2 + 2 * w * (i // w) + i % w, self.attrs[i:i + 1])
        if len(tiles) > limit: raise ValueError(f'{self.at:06x}: {len(tiles)} tiles')
        grow = len(tiles) - len(s.tileset)
        for i, t in enumerate(new):
            if t != self.s.tiles[i]: im.put(s.map + 2 + 2 * w * (i // w) + w + i % w, bytes([t]))
        if grow:
            n, q = [], s.sets
            while self.src[q]: n.append(q); q += 4
            if len(n) != 1: raise ValueError(f'{self.at:06x}: {len(n)} tile sets')
        if grow < 0: im.put(n[0], bytes([len(tiles)]))
        if grow > 0:
            bank, a = store(b''.join(tiles), 16); im.put(n[0], bytes([len(tiles), bank]) + a.to_bytes(2, 'little'))
        else:
            for t, d in enumerate(tiles):
                o = self.s.tileset[t]
                if d != self.src[o:o + 16]: im.put(o, d)
        return grow
