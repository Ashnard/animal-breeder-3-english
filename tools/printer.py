"""The Game Boy Printer module (bank ff, started by Select in town) keeps its own tiles and one 32-wide map per error."""
import font

BANK = 0xff * 0x4000 - 0x4000
TILES = BANK + 0x6090                                   # loaded to $8800-$97ff: tile $80 first, $00 is the blank, $7f the filler
MAPS = {1: 0x4490, 2: 0x4c90, 3: 0x5490, 4: 0x5c90}
LINES = {1: ["The printer's batteries", 'may be low.'],
         2: ['The link cable may not be', 'connected properly, or the', 'printer may be turned off.'],
         3: ['The printer paper', 'may be jammed.'],        # the Japanese shows blank lines for these two
         4: ['Something went wrong.', "See the printer's manual."]}


def install(im, rom):
    free = [t for t in (*range(0x81, 0x100), *range(1, 0x7f))]; have = {bytes(16): 0}; used = {0x7f}
    for n, lines in LINES.items():
        at = BANK + MAPS[n]
        cells = [bytearray(20) for _ in range(18)]
        for y, s in zip((2, 4, 6, 8, 10), ['Printer Error', f'No. {n:02}', *lines]):
            r = font.raster(s); w = len(r[0]); x0 = (160 - w) // 2
            if x0 < 0: raise ValueError(s)
            px = [[0] * x0 + q + [0] * (160 - w - x0) for q in r]
            for x in range(20):
                d = font.encode([v for q in px for v in q[8 * x:8 * x + 8]])
                if d not in have: have[d] = free.pop(0)
                cells[y][x] = have[d]
        for y, row in enumerate(cells):
            old = rom[at + 32 * y:at + 32 * y + 20]
            if 0x7f in old: raise ValueError(f'printer map {n} row {y}')
            im.put(at + 32 * y, bytes(row))
    for d, t in have.items(): im.put(TILES + 16 * ((t - 0x80) & 0xff), d)
    return len(have)


def progress(im):
    """the seven tiles of "printing" shown while the printer runs (03:6754)"""
    r = font.raster('Printing...'); w = len(r[0]); x0 = (56 - w) // 2
    px = [[0] * x0 + q + [0] * (56 - w - x0) for q in r]
    for i in range(7): im.put(0xe754 + 16 * i, font.encode([v for q in px for v in q[8 * i:8 * i + 8]]))
