"""The title logo in English: fat rounded letters with the original's outline, scanline gradient and its own 3."""
import math
from collections import Counter
from PIL import Image, ImageDraw
from canvas import lum

K = 8                                                   # supersampling
BOX = (8, 7, 152, 66)                                   # pixels the old logo uses; its top row is the sky's dither


def arc(cx, cy, rx, ry, a, b, n=24):
    return [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


# strokes in units: x-height 1 (y 0 = baseline, up is negative), capitals and ascenders 1.5
GLYPHS = {
    'A': [[(0, 0), (.5, -1.5), (.62, -1.5), (1.12, 0)], [(.25, -.45), (.87, -.45)]],
    'B': [[(0, 0), (0, -1.45), (.4, -1.45), *arc(.4, -1.12, .36, .33, -90, 90), (0, -.79), (.45, -.79), *arc(.45, -.395, .42, .395, -90, 90), (0, 0)]],
    'n': [[(0, 0), (0, -1)], [(0, -.5), *arc(.38, -.58, .38, .42, 180, 360), (.76, 0)]],
    'i': [[(0, 0), (0, -.88)], [(0, -1.5), (0, -1.47)]],
    'm': [[(0, 0), (0, -1)], [(0, -.5), *arc(.33, -.62, .33, .38, 180, 360), (.66, 0)], [(.66, -.5), *arc(.99, -.62, .33, .38, 180, 360), (1.32, 0)]],
    'a': [arc(.42, -.5, .42, .5, 0, 360), [(.84, -1), (.84, 0)]],
    'l': [[(0, 0), (0, -1.5)]],
    'r': [[(0, 0), (0, -1)], [(0, -.5), *arc(.42, -.5, .42, .5, 180, 285)]],
    'e': [[(.05, -.5), (.84, -.5), *arc(.42, -.5, .42, .5, 0, -305)]],
    'd': [arc(.42, -.5, .42, .5, 0, 360), [(.84, -1.5), (.84, 0)]],
}
# letter, x of its left stroke, baseline, x-height, width scale, pen, tilt
LINES = [
    ('A', 16, 36, 13.5, 1.1, 6, -4), ('n', 41, 36, 13, .95, 6, 3), ('i', 58, 36, 13, 1, 6, -4), ('m', 67, 36, 13, 1.0, 5.6, 2), ('a', 92, 36, 13, .95, 5.6, -3), ('l', 111, 35, 13, 1, 6, 3),
    ('B', 17, 61, 12.2, 1.05, 4.4, -4), ('r', 35, 61, 12.2, .85, 4.4, 3), ('e', 47, 61, 12.2, 1.0, 3.8, -4), ('e', 62, 61, 12.2, 1.0, 3.8, 4), ('d', 77, 61, 12.2, 1.0, 4.4, -2), ('e', 93, 61, 12.2, 1.0, 3.8, 4), ('r', 108, 61, 12.2, .72, 4.4, -3),
]


def letter(ch, x, y, h, sx, pen, tilt, w, hh):
    im = Image.new('L', (w * K, hh * K)); d = ImageDraw.Draw(im); t = math.radians(tilt); r = pen * K / 2
    mid = max(p[0] for s in GLYPHS[ch] for p in s) * h * sx / 2
    for s in GLYPHS[ch]:
        q = []
        for a, b in s:
            a, b = a * h * sx - mid, b * h
            q.append(((x + mid + a * math.cos(t) - b * math.sin(t)) * K, (y - pen / 2 + a * math.sin(t) + b * math.cos(t)) * K))
        d.line(q, 255, round(2 * r))
        for a, b in q: d.ellipse((a - r, b - r, a + r, b + r), 255)
    im = im.resize((w, hh), Image.BOX)
    return {(i, j) for j in range(hh) for i in range(w) if im.getpixel((i, j)) >= 128}


def flood(start, inside):
    seen = set(start); todo = list(seen)
    while todo:
        x, y = todo.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in seen and inside(q): seen.add(q); todo.append(q)
    return seen


def logo(c, down=0):
    """down: pixels (whole cells) the logo sits lower than on the title screen"""
    X0, Y0, X1, Y1 = BOX; Y0 += down; Y1 += down
    area = [(x, y) for y in range(Y0, Y1) for x in range(X0, X1)]; room = set(area)
    old = {q: c.color(*q) for q in area}; dark = min(old.values(), key=lum); paper = max(old.values(), key=lum)
    out = flood([(X0, Y0), (X1 - 1, Y0)], lambda q: q in room and old[q] != dark)
    fills = [q for q in area if old[q] != dark and q not in out]
    flat = len({v for v in old.values() if v not in (dark, paper)}) < 3   # the monochrome copy: no gradient
    ramp = {}
    for y in range(Y0, Y1):                             # colour of each scanline, by column parity for the dither
        for k in (0, 1):
            n = Counter(old[q] for q in fills if q[1] == y and q[0] & 1 == k)
            if n: ramp[y, k] = n.most_common(1)[0][0]
            else: ramp[y, k] = ramp.get((y - 1, k))
    for y in range(Y1 - 1, Y0 - 1, -1):
        for k in (0, 1): ramp[y, k] = ramp[y, k] or ramp[y + 1, k]
    three = flood([(125, 30 + down)], lambda q: q in room and old[q] != dark)
    grow = lambda s: {(x + i, y + j) for x, y in s for i in range(-2, 3) for j in range(-2, 3) if abs(i) + abs(j) < 4}
    ink, edge = set(), set()
    for g in [letter(a[0], a[1], a[2] + down, *a[3:], c.w, c.h) for a in LINES] + [three]:
        e = grow(g); ink -= e; edge |= e; ink |= g      # each letter overlaps the one before, as in the original
    edge -= ink
    left = set(area) - ink - edge
    while left:                                         # specks of background between letters become outline
        s = flood([next(iter(left))], lambda q: q in left); left -= s
        if len(s) < 7: edge |= s
    # wipe the old logo, not the clouds beside it
    for x, y in area:
        if y == Y0: c.put(x, y, old[X0 + (x & 1), y])
        elif flat or (x, y) not in out: c.put(x, y, paper)
    room = {q for q in area if q[1] > Y0}
    assert ink | edge <= room, (min((ink | edge) - room), max((ink | edge) - room))
    rows = {y: Counter(c.attrs[y * c.s.w + x] for x in range(6, 14)).most_common(1)[0][0] for y in range(Y0 // 8, Y1 // 8 + 1)}
    for x, y in {(x // 8, y // 8) for x, y in ink | edge}:
        i = y * c.s.w + x; p = c.s.palettes[rows[y] & 7]
        if c.attrs[i] & 7 != rows[y] & 7:
            shown = {(a, b): c.color(a, b) for a in range(8 * x, 8 * x + 8) for b in range(8 * y, 8 * y + 8)}
            c.attrs[i] = c.attrs[i] & 0xf8 | rows[y] & 7
            for q, v in shown.items(): c.put(*q, v)
    for q in edge: c.put(*q, dark)
    if not flat:
        for q in ink: c.put(*q, ramp[q[1], q[0] & 1])
        return
    light = Counter(old[q] for q in set(fills) - three if old[q] != paper).most_common(1)[0][0]
    soft = Counter(old[q] for q in three).most_common(1)[0][0]                  # the 3's shade, also used to soften corners
    corner = lambda x, y: (((x - 1, y) in edge) ^ ((x + 1, y) in edge)) and (((x, y - 1) in edge) ^ ((x, y + 1) in edge))
    for q in room - edge:
        if q in three: c.put(*q, old[q])
        elif corner(*q): c.put(*q, soft)
        elif q in ink: c.put(*q, light)
