"""Redraws the lettering kept in sprites: speech balloons, "Ready"/"Go!" at the start of a race, "Congrats!"."""
import objects, sprites

# bold letters, 2-pixel strokes: capitals 11 rows, small letters 8, descenders 3 more
GLYPHS = {}
_ART = """
R    | L     | U      | D      | J      | K       | P      | W          | G       | C      
#####. | ##.... | ##..## | #####. | ....## | ##...## | #####. | ##......## | .#####. | .####. 
###### | ##.... | ##..## | ###### | ....## | ##..### | ###### | ##......## | ####### | ###### 
##..## | ##.... | ##..## | ##..## | ....## | ##.###. | ##..## | ##......## | ##...## | ##..## 
##..## | ##.... | ##..## | ##..## | ....## | #####.. | ##..## | ##..##..## | ##..... | ##.... 
##..## | ##.... | ##..## | ##..## | ....## | ####... | ##..## | ##..##..## | ##..... | ##.... 
#####. | ##.... | ##..## | ##..## | ....## | ####... | ###### | ##..##..## | ##.#### | ##.... 
####.. | ##.... | ##..## | ##..## | ....## | #####.. | #####. | ##..##..## | ##.#### | ##.... 
#####. | ##.... | ##..## | ##..## | ##..## | ##.##.. | ##.... | ##..##..## | ##...## | ##.... 
##.### | ##.... | ##..## | ##..## | ##..## | ##.###. | ##.... | ########## | ##...## | ##..## 
##..## | ###### | ###### | ###### | ###### | ##..### | ##.... | .###..###. | ####### | ###### 
##..## | ###### | .####. | #####. | .####. | ##...## | ##.... | .##....##. | .#####. | .####. 

i  | t    | l  | f    | h      | d      | !  
## | .... | ## | .### | ##.... | ....## | ## 
## | .##. | ## | #### | ##.... | ....## | ## 
.. | .##. | ## | ##.. | ##.... | ....## | ## 
## | #### | ## | #### | #####. | .##### | ## 
## | #### | ## | #### | ###### | ###### | ## 
## | .##. | ## | ##.. | ##..## | ##..## | ## 
## | .##. | ## | ##.. | ##..## | ##..## | ## 
## | .##. | ## | ##.. | ##..## | ##..## | ## 
## | .##. | ## | ##.. | ##..## | ##..## | .. 
## | .### | ## | ##.. | ##..## | ###### | ## 
## | ..## | ## | ##.. | ##..## | .##### | ## 

g      | e      | o      | w          | n      | p      | a      | s     | r     | y      
.##### | .####. | .####. | ##..##..## | #####. | #####. | .####. | .#### | ##.## | ##..## 
###### | ###### | ###### | ##..##..## | ###### | ###### | .##### | ##### | ##### | ##..## 
##..## | ##..## | ##..## | ##..##..## | ##..## | ##..## | ....## | ##... | ###.. | ##..## 
##..## | ###### | ##..## | ##..##..## | ##..## | ##..## | .##### | ####. | ##... | ##..## 
##..## | ###### | ##..## | ##..##..## | ##..## | ##..## | ###### | .#### | ##... | ##..## 
##..## | ##.... | ##..## | ##..##..## | ##..## | ##..## | ##..## | ...## | ##... | ##..## 
###### | ###### | ###### | ########## | ##..## | ###### | ###### | ##### | ##... | ###### 
.##### | .####. | .####. | .###..###. | ##..## | #####. | .##### | ####. | ##... | .##### 
....## | ...... | ...... | .......... | ...... | ##.... | ...... | ..... | ..... | ....## 
###### | ...... | ...... | .......... | ...... | ##.... | ...... | ..... | ..... | ###### 
#####. | ...... | ...... | .......... | ...... | ##.... | ...... | ..... | ..... | #####. 
"""
for block in _ART.strip().split('\n\n'):
    head, *rows = [[c.strip() for c in l.split('|')] for l in block.split('\n')]
    for i, c in enumerate(head): GLYPHS[c] = [r[i] for r in rows], 3 if head[0] == 'g' else 0


def width(text): return sum(len(GLYPHS[c][0][0]) + 1 for c in text) - 1


def dots(text, extra=0, num=1, den=1):
    """set of (x, y) of the word, 11 rows above the baseline; extra pixels are spread over the gaps; scaled by num/den"""
    out, x = set(), 0
    for k, c in enumerate(text):
        art, top = GLYPHS[c]
        dx = x + (round(extra * k / (len(text) - 1)) if extra else 0)
        out |= {(dx + i, top + j) for j, r in enumerate(art) for i, v in enumerate(r) if v == '#'}
        x += len(art[0]) + 1
    if num != den:
        w, h = max(x for x, _ in out) + 1, max(y for _, y in out) + 1
        out = {(i, j) for i in range(w * num // den) for j in range(h * num // den) if (i * den // num, j * den // num) in out}
    return out


def edge(d): return {(x + i, y + j) for x, y in d for i in (-1, 0, 1) for j in (-1, 0, 1)} - d


def write(im, f, pix, oam=None):
    """store pixels {(x, y): ink} into the frame's own tiles, after moving its sprites when oam is given"""
    left = dict(pix)
    oam = oam or f.oam
    for k, (y, x, t, a) in enumerate(oam):
        d = bytearray()
        for j in range(16):
            row = [left.pop((x + i, y + j), 0) for i in range(8)]
            d += bytes([sum((v & 1) << (7 - i) for i, v in enumerate(row)), sum((v >> 1) << (7 - i) for i, v in enumerate(row))])
        im.put(f.gfx + 16 * t, bytes(d))
        im.put(f.end - 4 * f.n + 4 * k, bytes([y & 255, x & 255, t, a]))
    left = {p for p, v in left.items() if v}
    if left: raise ValueError(f'frame {f.at:x}: {len(left)} pixels outside its sprites, e.g. {min(left)}')


def balloon(im, at, text, ink, shape):
    """shape: frame of the same form whose lettering stays clear of the outline"""
    f = sprites.read(at)
    pix = {p: v for p, (v, _) in sprites.grid(sprites.read(shape)).items()}
    x0, y0 = min(x for x, _ in pix), min(y for _, y in pix)
    keep, todo = set(), [p for p, v in pix.items() if v == 3 and (p[1] == y0 or p[0] == x0)]
    while todo:                                            # the outline is what hangs together with the top edge
        p = todo.pop()
        if p in keep: continue
        keep.add(p)
        todo += [q for i in (-1, 0, 1) for j in (-1, 0, 1) if pix.get(q := (p[0] + i, p[1] + j)) == 3]
    pix = {p: v if v == 0 or p in keep else 1 for p, v in pix.items()}
    xs = [x for x, y in keep if y < y0 + 28]
    d = dots(text)
    x = (min(xs) + max(xs) + 1 - width(text)) // 2 + (width(text) % 2 == 0)
    y = y0 + (8 if any(c in 'gpy' for c in text) else 9)
    for i, j in d:
        if pix[x + i, y + j] != 1: raise ValueError(f'balloon {text} touches its outline')
        pix[x + i, y + j] = ink
    write(im, f, pix)


def word(im, at, text, fill, line, extra=0, scale=(1, 1), rows=1):
    """a free-standing word centred on the frame's origin, sprites side by side in one or two rows"""
    f = sprites.read(at)
    n = f.n // rows
    d = dots(text, extra, *scale)
    w, top = max(x for x, _ in d) + 1, min(o[0] for o in f.oam)
    x0 = 4 - 4 * n
    oam = [(top + 16 * min(k // n, rows - 1), x0 + 8 * min(k % n if k < n * rows else n - 1, n - 1), o[2], o[3]) for k, o in enumerate(f.oam)]
    x, y = 4 - w // 2, top + 1
    pix = {(x + i, y + j): line for i, j in edge(d)} if line else {}
    write(im, f, pix | {(x + i, y + j): fill for i, j in d}, oam)


SIDES = ['Right', 'Left', 'Up', 'Down']
JANKEN = ['Jan', 'Ken', 'Pon', 'Draw', 'Win', 'Lose']
READY = [0xb151d, 0xb1545, 0xb156d, 0xb1595, 0xb15c1, 0xb15ed, 0xb1619, 0xb1649, 0xb1679, 0xb16a9, 0xb16dd, 0xb1711]
GO = [0xb1745, 0xb176d, 0xb17b1]
MONO = 0x27ff70                                            # the monochrome frames follow in the same order


def install(im):
    for k, t in enumerate(SIDES):
        balloon(im, 0xb1c8c + 0x40 * k, t, 2, 0xb1c8c); balloon(im, 0x331bfc + 0x40 * k, t, 3, 0xb1c8c)
    for k, t in enumerate(JANKEN):
        balloon(im, 0xb1f01 + 0x40 * k, t, 2, 0xb2001); balloon(im, 0x331e71 + 0x40 * k, t, 3, 0xb2001)
    for mono in (0, MONO):
        fill, line = (3, 1) if mono else (1, 3)
        for k, at in enumerate(READY):
            room = 8 * sprites.read(at).n - 2 - width('Ready')
            word(im, at + mono, 'Ready', fill, line, min(room, 2 + 2 * k))
        fill = 3 if mono else 2
        for at, scale, rows in zip(GO, ((1, 1), (4, 3), (3, 2)), (1, 2, 2)): word(im, at + mono, 'Go!', fill, line, 0, scale, rows)
    for at in (0x9cf5c, 0x31c693): word(im, at, 'Congrats!', 3, 0)
