"""Sprite frames: count, tiles (8x8), far tile address, 2 unknown bytes, palettes (count + 8 each), then y x tile attr per sprite.

Sprites are 8x16 and tiles go to VRAM in order; a frame's lettering is redrawn over the area its sprites cover."""
from collections import namedtuple
import font, objects

Frame = namedtuple('Frame', 'at n tiles gfx pals oam end')


def read(at, rom=objects.ROM):
    n, tiles, bank, lo, hi = rom[at:at + 5]
    p = at + 8 + 8 * rom[at + 7]
    s = lambda v: v - 256 if v > 127 else v
    oam = [(s(rom[p + 4 * i]), s(rom[p + 4 * i + 1]), rom[p + 4 * i + 2], rom[p + 4 * i + 3]) for i in range(n)]
    pals = [[int.from_bytes(rom[at + 8 + 8 * k + 2 * c:][:2], 'little') for c in range(4)] for k in range(rom[at + 7])]
    return Frame(at, n, tiles, (bank * 0x4000) + (lo | hi << 8) - 0x4000, pals, oam, p + 4 * n)


def grid(f, rom=objects.ROM):
    """{(x, y): (ink, palette)} of every covered pixel, first sprite on top"""
    out = {}
    for y, x, t, a in f.oam:
        d = rom[f.gfx + 16 * (t & 0xfe):][:32]
        for j in range(16):
            for i in range(8):
                jj, ii = 15 - j if a & 0x40 else j, 7 - i if a & 0x20 else i
                v = (d[2 * jj] >> (7 - ii) & 1) | (d[2 * jj + 1] >> (7 - ii) & 1) << 1
                if out.get((x + i, y + j), (0, 0))[0] == 0: out[x + i, y + j] = v, a & 7
    return out
