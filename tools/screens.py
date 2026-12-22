"""BG screens: header [far map][far palettes][far tilesets]; map = w,h, then per row w attrs and w tiles;
palettes = count, 8 bytes each; tilesets = count,bank,lo,hi entries ended by 00 00, loaded one after another.
The colour copy (first operand of op 1D10) and the monochrome copy (second) are separate resources."""
import sys
from collections import namedtuple
from pathlib import Path
from PIL import Image
import objects

Screen = namedtuple('Screen', 'at map pal sets w h tiles attrs palettes tileset')


def far(rom, o):
    b, a = rom[o], rom[o + 1] | rom[o + 2] << 8
    return b * 0x4000 + a - 0x4000 if 0x4000 <= a < 0x8000 and b < 0x100 else None


def read(o, rom=objects.ROM):
    m, p, s = (far(rom, o + 3 * i) for i in range(3))
    w, h = rom[m], rom[m + 1]
    pal = [[rom[p + 1 + 8 * i + 2 * j] | rom[p + 2 + 8 * i + 2 * j] << 8 for j in range(4)] for i in range(rom[p])]
    sets = []; q = s
    while rom[q]:
        src = far(rom, q + 1)
        if src is None: break
        sets.append((rom[q], src)); q += 4
    order = [src + 16 * i for c, src in sets for i in range(c)]
    return Screen(o, m, p, s, w, h, b''.join(rom[m + 2 + 2 * w * y + w:m + 2 + 2 * w * (y + 1)] for y in range(h)), b''.join(rom[m + 2 + 2 * w * y:m + 2 + 2 * w * y + w] for y in range(h)), pal, order)


def find(rom=objects.ROM):
    """offsets of all headers (their map directly follows)"""
    for o in range(0x4000, len(rom) - 16):
        b = rom[o]
        if b == o >> 14 and rom[o + 3] == b and rom[o + 6] == b and far(rom, o) == o + 9 and 0 < rom[o + 9] <= 32 and 0 < rom[o + 10] <= 32:
            if far(rom, o + 3) == o + 11 + 2 * rom[o + 9] * rom[o + 10]: yield o


def draw(s, rom=objects.ROM):
    im = Image.new('RGB', (8 * s.w, 8 * s.h), (255, 0, 255)); px = im.load()
    for i, (t, a) in enumerate(zip(s.tiles, s.attrs)):
        if t >= len(s.tileset): continue
        d = s.tileset[t]; pal = s.palettes[(a & 7) % len(s.palettes)] if s.palettes else [0x7fff, 0x5294, 0x294a, 0]
        for y in range(8):
            yy = 7 - y if a & 64 else y
            l, h = rom[d + 2 * yy], rom[d + 2 * yy + 1]
            for x in range(8):
                k = x if a & 32 else 7 - x
                c = pal[(l >> k & 1) | (h >> k & 1) << 1]
                px[8 * (i % s.w) + x, 8 * (i // s.w) + y] = tuple((c >> n & 31) * 255 // 31 for n in (0, 5, 10))
    return im


if __name__ == '__main__':
    seen = list(find())
    print(len(seen))
    for o in seen:
        s = read(o)
        print(f'{o:06x} {o >> 14:02x} {s.w}x{s.h} pal {len(s.palettes)} tiles {len(s.tileset)}')
