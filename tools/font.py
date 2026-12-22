"""Proportional 7-row type shared with the Animal Breeder 4 translation (same hand-drawn letters).

Each hex pair is one column, bit 0 at the top. Capitals fill rows 0-5, descenders reach row 6.
"""
from functools import lru_cache

COLUMNS = {
    **dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', """
3e0909093e 3f2525251a 1e21212121 3f2121211e 3f252521 3f050501 1e21212939
3f0404043f 213f21 1020201f 3f040c1221 3f202020 3f020c023f 3f0204083f
1e2121211e 3f09090906 1e2129112e 3f09091926 2225252519 01013f0101
1f2020201f 0f1020100f 3f100c103f 21120c1221 0304380403 3129252321
""".split(), strict=True)),
    **dict(zip('abcdefghijklmnopqrstuvwxyz', """
1824243c 3f242418 182424 1824243f 18342c28 043f05 4854543c 3f040438 3d
40403d 3f081824 1f20 3c043c0438 3c040438 18242418 7c242418 1824247c
3c0804 282c3414 041f24 1c20203c 0c1020100c 1c201c201c 24181824 4c50503c
342c2c
""".split(), strict=True)),
    **dict(zip('0123456789', '1e21211e 223f20 39252522 2125251a 0f08083f 27252519 1e252518 01310d03 1a25251a 0629291e'.split(), strict=True)),
    ' ': '0000', '.': '20', ',': '4030', '!': '2f', '?': '012d0502', "'": '03', '"': '030003',
    '-': '080808', ':': '24', '/': '20180601', '(': '1e21', ')': '211e', ';': '34', '%': '310c23',
    '&': '1a251a28', '+': '081c08', '=': '141414', '*': '0a040a', '$': '267f32', '@': '3e49553e', '#': '2a7f2a',
    '[': '3f21', ']': '213f', '<': '081422', '>': '221408', '_': '40404040', '~': '08040804', '|': '7f',
    '{': '083641', '}': '413608', '^': '020102', '`': '0102',
}


@lru_cache(None)
def glyph(c):
    """(advance, 8 row bytes) with the letter one row down, so descenders use the last row."""
    cols = bytes.fromhex(COLUMNS[c])
    return len(cols) + 1, bytes([0] + [sum(((v >> y) & 1) << (7 - x) for x, v in enumerate(cols)) for y in range(7)])


def width(s):
    """Pixels the pen advances over s; kana and other cells are 8."""
    return sum(glyph(c)[0] if c in COLUMNS else 8 for c in s)


def raster(s, color=3):
    """rows of 0/color, 8 high"""
    w = width(s)
    rows = [[0] * w for _ in range(8)]
    x = 0
    for c in s:
        a, bits = glyph(c)
        for y, v in enumerate(bits):
            for i in range(a - 1):
                if v & (128 >> i): rows[y][x + i] = color
        x += a
    return rows


def encode(pixels):
    if len(pixels) != 64 or max(pixels) > 3: raise ValueError('invalid tile')
    return bytes(sum(((pixels[8 * y + x] >> bit) & 1) << (7 - x) for x in range(8)) for y in range(8) for bit in (0, 1))


def decode(data):
    return bytes(((a >> i) & 1) + 2 * ((b >> i) & 1) for a, b in zip(data[::2], data[1::2]) for i in reversed(range(8)))
