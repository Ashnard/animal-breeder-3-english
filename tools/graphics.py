"""English lettering for every screen, label strip and sign that holds Japanese artwork."""
import re
from canvas import Canvas, columns
import asm, font, logo, objects, screens, text

# (colour copy, monochrome copy) of each screen; `pairs` finds the second from the scripts.
MONO = {0x56ad2: 0x29e85a, 0x55bea: 0x29da3a, 0x55efc: 0x29dd24, 0x5620e: 0x29e00e}


def pairs():
    """colour screen -> monochrome screen, as loaded together by op 1D10/1D11"""
    out = dict(MONO); R = objects.ROM
    ok = lambda o: R[o] == o >> 14 and screens.far(R, o) == o + 9
    for m in re.finditer(rb'(?=\x30(..)([\x10-\x30])\x30(..)([\xa0-\xb8]))', R, re.S):
        a, b = (int.from_bytes(m[i], 'little') - 0x4000 + m[i + 1][0] * 0x4000 for i in (1, 3))
        if a // 0x4000 == m[2][0] and b // 0x4000 == m[4][0] and ok(a) and ok(b): out.setdefault(a, b)
    return out


def title(c):
    logo.logo(c)
    wood, dark = c.color(60, 98), c.color(48, 90)
    lit = max((c.color(x, y) for y in range(83, 95) for x in range(57, 103)), key=lambda v: (v != wood) * ((v & 31) + (v >> 5 & 31)))
    for s, y in (('New Game', 86), ('Continue', 100), ('Matchmaking', 116)):
        c.fill((52, y - 3, 108, y + 9), wood)
        n = len(columns(s, 54))
        c.text(80 - n // 2, y, s, lit, 54, outline=dark)


def hud(c, demo=False):
    paper = c.color(0, 0); dark = c.inks((35, 2, 48, 16))[1]
    dark = min((c.color(x, y) for y in range(2, 16) for x in range(35, 48)), key=lambda v: (v & 31) + (v >> 5 & 31))
    c.fill((35, 2, 48, 16), paper); c.fill((74, 2, 89, 16), paper)
    if demo:
        c.move((64, 0, 73, 16), 84, 0, paper); c.move((17, 0, 32, 16), 41, 0, paper); c.move((8, 0, 17, 16), 28, 0, paper)
        c.label((104, 1, 152, 8), "Rock's", 'c', 1)
    c.text(1, 9, 'Month', dark, 23); c.text(58, 9, 'Week', dark, 21)
    age(c, 0)
    for s, x in (('Fit', 112), ('Joy', 128), ('Fed', 144)): c.label((x - 7, 24, x + 8, 35), s, 'c', 25, tight=True)


def age(c, dx):
    ref = (112 + dx, 8, 152 + dx, 16)
    c.label((121 + dx, 9, 128 + dx, 16), 'y', y=9, ref=ref); c.label((144 + dx, 9, 152 + dx, 16), 'm', y=9, ref=ref)


def status(c, demo=False):
    dark = c.inks((58, 9, 80, 16))[1]
    c.label((56, 9, 112, 16), 'Sea Lion' if demo else '', y=9)
    for i, s in enumerate(('Name', 'Age', 'Height', 'Weight')): c.label((56, 17 + 8 * i, 96, 24 + 8 * i), s, y=17 + 8 * i)
    c.label((112, 25, 120, 32), 'y', y=25); c.label((136, 25, 144, 32), 'm', y=25, ref=(112, 25, 144, 32))
    c.label((131, 33, 144, 40), 'cm', y=33); c.label((131, 41, 144, 47), 'kg', y=41)
    c.label((8, 50, 46, 59), ' Status', y=52); c.label((12, 125, 38, 132), 'Skills', y=125)
    c.label((12, 65, 64, 72), 'Personality', y=65); c.label((12, 73, 64, 80), 'Condition', y=73)
    for i, s in enumerate(('Stamina', 'Smarts', 'Dexterity', 'Beauty')): c.label((9, 89 + 8 * i, 47, 96 + 8 * i), s, y=89 + 8 * i, room=38)
    if demo:
        c.label((96, 17, 128, 24), 'Ojane', y=17); c.label((64, 65, 104, 72), 'Naughty', y=65); c.label((64, 73, 112, 80), 'Healthy', y=73)
        for i, s in enumerate(('Swimming', 'Jump', 'Balance', 'Drawing', 'Dancing', 'Singing')):
            c.label((9, 137 + 8 * i, 47, 144 + 8 * i), s, y=137 + 8 * i, room=38)


def ranks(c, n, x, y0, step):
    for i in range(n): c.label((x, y0 + step * i, x + 8, y0 + 8 + step * i), ('st', 'nd', 'rd')[i] if i < 3 else 'th', y=y0 + 1 + step * i)


def ranking(c):
    """the points move into the columns of their label, so the species names get 11 cells"""
    c.label((32, 8, 128, 16), 'Animal Ranking (pts)', 'c', 9); ranks(c, 7, 24, 32, 16)
    for i in range(7): c.fill((128, 32 + 16 * i, 151, 40 + 16 * i), c.color(110, 50))


def zoo(c):
    """list of pets in care: 11 cells for the species from cell 8; the bullets go, the page arrow moves under the picture"""
    paper = c.color(100, 40)
    for y in range(24, 120, 24): c.fill((64, y - 8, 71, y + 8), paper)
    c.fill((64, 112, 71, 128), paper)
    c.move((146, 64, 156, 81), 23, 88, paper)
    stretch(c, 130, 143, 14, 10, 138)


def stretch(c, x0, x1, dx, y0, y1):
    """move columns x0..x1 right by dx, repeating column x0 in the gap"""
    for y in range(y0, y1):
        row = [c.color(max(x0, x - dx), y) for x in range(x0, x1 + dx)]
        for i, v in enumerate(row): c.put(x0 + i, y, v)


def save(c):
    for y in (45, 109):
        for x0, x1, s in ((88, 97, 'y'), (112, 122, 'm'), (128, 139, 'w')): c.label((x0, y, x1, y + 11), s, y=y + 4, ref=(88, y, 138, y + 11))


def certificate(c):
    c.fill((112, 80, 136, 81), c.color(100, 80))                   # longer line under the species name
    c.fill((41, 25, 120, 45), c.color(30, 60)); c.fill((33, 46, 128, 64), c.color(30, 60))
    for t, y in (('International', 28), ('Certificate', 49)): center2(c, 80, y, t, 0, tight=True)


def center2(c, x, y, s, ink, tight=None):
    """double-size lettering around x"""
    n = sum(2 if v else 1 for v in columns(s, 60, tight)); c.text(x - n // 2, y, s, ink, 60, 2, 2, tight=tight)


def sign(c):
    """'under construction' notice"""
    paper = c.color(60, 30); ink = c.inks((22, 28, 138, 108))[1]
    ink = max((c.color(x, y) for y in range(28, 108) for x in range(24, 138)), key=lambda v: (v & 31) + (v >> 5 & 31) + (v >> 10 & 31))
    c.fill((24, 28, 138, 108), paper)
    for s, y in (('Under', 42), ('Construction', 68)):
        center2(c, 80, y, s, ink)


def listing(c):
    """encyclopedia list: header, and the species column widened by 6 pixels to hold 11 cells"""
    c.label((50, 9, 146, 16), 'Species', 'c', 9)
    stretch(c, 142, 151, 6, 6, 143)


NAME_CELLS = {2 * 20 + 8 + i: 0x56 + i for i in range(3)}   # first three cells of the species name (tiles are loaded from id 2)
NAMING = {0x55bea: ('Kata', 'ABC', 'END'), 0x55efc: ('Hira', 'ABC', 'END'), 0x5620e: ('Hira', 'Kata', 'END')}


def naming(c, buttons):
    """naming screen: the species box takes the place of its label, 8 -> 11 cells"""
    copy = lambda r, x0, y0: [c.put(x0 + x - r[0], y0 + y - r[1], v) for x, y, v in [(x, y, c.color(x, y)) for y in range(r[1], r[3]) for x in range(r[0], r[2])]]
    copy((80, 8, 88, 28), 56, 8)                                   # left border of the box
    for x in (64, 72, 80): copy((88, 8, 96, 28), x, 8)
    for x in (56, 64, 72): copy((144, 28, 152, 32), x, 28)         # under it, plain frame
    c.fill((54, 8, 61, 28), c.color(58, 5))                        # rest of the old label
    c.label((58, 33, 84, 40), 'Name', 'c', 33)
    for x, s in zip((24, 72, 120), buttons):
        if s in ('Hira', 'Kata'): c.label((x + 1, 121, x + 23, 128), s, 'c', 121)


def species_names(im):
    """the naming screen prints the species from its own table in bank 7: give it 11 ready-made tiles per name"""
    names = text.names_by_index(dict(text.tsv('names.tsv')))
    if len(names) != 337: raise ValueError(len(names))
    table = bytearray()
    for s in names:
        cols = [0, *columns(s, 86)]; cols += [0] * (88 - len(cols))
        data = b''.join(b''.join(bytes([sum((cols[8 * t + x] << 1 >> y & 1) << (7 - x) for x in range(8))]) * 2 for y in range(8)) for t in range(11))
        bank, a = im.store(data); table += bytes([bank]) + a.to_bytes(2, 'little') + bytes(5)
    im.put(7 * 0x4000, bytes(table))
    code, _ = asm.assemble("""
        push bc
        push de
        push hl
        ld hl,$cb02
        ld a,[hl+]
        ld h,[hl]
        ld l,a
        ld de,$9580
        ld c,$0b
    tile:
        push bc
        push hl
        push de
        ld a,[$cb01]
        ld bc,$0010
        ld de,$cb16
        call $3221
        pop hl
        ld de,$cb16
        ld b,$10
    byte:
        ld a,[de]
        ld [hl],a
        cp [hl]
        jr nz,byte
        inc de
        inc hl
        dec b
        jr nz,byte
        ld d,h
        ld e,l
        pop hl
        ld bc,$0010
        add hl,bc
        pop bc
        dec c
        ld a,c
        cp $08
        jr nz,same
        ld de,$8f80
    same:
        or a
        jr nz,tile
        pop hl
        pop de
        pop bc
        jp $7dfe
    """, 0x7e35)
    if set(im.src[0x7e35:0x7e35 + len(code)]) != {im.src[0x7e35]}: raise ValueError('naming: code space in use')
    im.put(0x7e35, code)
    im.put(0x7dc4, bytes([0xc3, 0x35, 0x7e]), bytes.fromhex('c5d5e5'))
    im.put(0x7116, bytes([0x3e, 2]), bytes.fromhex('3e00'))         # open on the ABC page


CREDITS = {  # rectangles are cleared per line; first item of a line: heading square kept when True
    0x592ae: [(8, 24, 80, 'Representative'), (8, 32, 80, 'Producer'), (4, 48, 80, 'Junichi Suzuki'), (8, 88, 80, 'Producer'), (4, 104, 80, 'Hiroshi Kikuchi')],
    0x595c0: [(96, 32, 160, 'Director'), (88, 48, 160, 'Hayato Kumatori'), (96, 88, 160, 'A.D.'), (88, 104, 160, 'Kiyoshi Matsumoto')],
    0x598c2: [(16, 24, 80, 'Graphics'), (16, 64, 80, 'R')],
    0x59bd4: [(96, 24, 160, 'Original Art &'), (96, 32, 160, 'Package Design'), (88, 48, 160, 'Toshizo Morikawa'), (96, 80, 160, 'Sound'), (88, 96, 160, "M's Factory")],
    0x59ee6: [(8, 3, 80, 'Special Thanks')] + [(8, 16 + 16 * i, 80, s) for i, s in enumerate((
        'Mayumi Suzuki', 'Nobuyuki Okuma', 'Tomoko Sahara', 'Kyobi Ueda', 'Shigeru Suzuki', 'Naoki Okumura', 'Sonoko Kai', 'Hideki Sakaguchi'))],
    0x5a1f0: [(91, 16, 160, 'Special Thanks')] + [(88, 40 + 16 * i, 160, s) for i, s in enumerate((
        'Yurie Tanaka', 'Hiroki Matsumoto', 'Koji Kato', 'Seiji Iseda', 'Yoshiyuki Seki'))],
    0x5a4fa: [(11, 16, 80, 'Special Thanks')] + [(4, 40 + 16 * i, 80, s) for i, s in enumerate((
        'Sachiko Umoto', 'Komichi Mushino', 'Tomokatsu Kirino', 'Masami Nakamura', 'Yuko Baba'))],
    0x5a80c: [(96, 8, 160, 'Super Help'), (88, 32, 160, 'Armageddon in'), (96, 80, 160, 'Thanks')],
    0x5ab16: [(16, 24, 80, 'Produced by'), (16, 72, 80, 'Cooperation'), (16, 88, 80, 'Halloween'), (8, 104, 80, "M's Factory")],
}

SKILLS = ['Shake', 'Lie Down', 'Shopping', 'Greeting', 'Repent', 'Fake Nap', 'Play Dead', 'Run Away', 'Dash', 'Jump', 'Flip', 'Fly',
          'Swimming', 'Climbing', 'Ball Ride', 'Ball Catch', 'Fighting', 'Strong', 'Mighty', 'Pose', 'Drawing', 'Style', 'Good Ear', 'Singing',
          'Dancing', 'Balance', 'Diligent', 'Tough', 'Frail', 'Cute', 'Handy', 'Clumsy', 'Forgetful', 'Big Eater', 'Nibbler', 'Surly',
          'Carefree', 'Tidy', 'Charming', 'No Baths', 'Morals', 'Insight', 'Memory', 'Math', 'Direction', 'Shedding', 'Hibernate', 'Webbed']


def credits(c, lines):
    for x, y, x1, s in lines:
        paper, ink = c.inks((x, y, x1, y + 8))
        c.fill((x, y, x1, y + 8 + (y == 3)), paper); c.text(x + 1, y + 1, s, ink, x1 - x - 1)


def points(c):
    """"pt" in the one cell after the score, narrow so that it stays clear of the digits"""
    for i in range(5):
        y = 16 * i; paper, ink = c.inks((0, y, 8, y + 16))
        c.fill((0, y + 7, 8, y + 16), paper)
        for j, r in enumerate(('.....#.', '##..###', '#.#..#.', '##...#.', '#....#.', '#.....#')):
            for x, v in enumerate(r): c.put(1 + x, y + 9 + j, ink if v == '#' else paper)


def screen_edits():
    E = {0x56f06: title, 0x5b132: lambda c: logo.logo(c, 16), 0x558c8: lambda c: hud(c, True), 0x62cde: hud, 0x62fd0: hud, 0x56ad2: status, 0x783cc: lambda c: status(c, True),
         0x54312: lambda c: age(c, -48), 0x5462c: lambda c: age(c, -48), 0x7a1c8: ranking, 0x54000: zoo, 0x84302: lambda c: ranks(c, 5, 24, 32, 16), 0x7bb4a: save,
         0x626e2: certificate, 0x62074: sign, 0x6238e: sign,
         0x626b0: lambda c: (c.label((17, 9, 24, 16), 'y', y=9, ref=(8, 8, 48, 16)), c.label((40, 9, 48, 16), 'm', y=9, ref=(8, 8, 48, 16))),
         0x567e8: lambda c: c.label((44, 128, 116, 137), 'Choose one!', 'c', 130),
         0x845fc: points,
         0x5776a: listing}
    for a in (0x56520, 0x56684): E[a] = lambda c: c.label((4, 1, 43, 8), 'Boy', 'c', 1)
    for a in (0x565ce, 0x5673a): E[a] = lambda c: c.label((4, 1, 43, 8), 'Girl', 'c', 1)
    for a, l in CREDITS.items(): E[a] = lambda c, l=l: credits(c, l)
    E[0x63474] = lambda c: c.move((6, 0, 16, 16), 2, 0, c.color(0, 0))  # the digit 1, now centred in its cell
    for a, b in NAMING.items(): E[a] = lambda c, b=b: naming(c, b)
    for i, s in enumerate(SKILLS): E[0x94000 + 36 * i] = lambda c, s=s: c.label((0, 0, 40, 8), s, y=1, room=39)
    return E


def town(im):
    """shop signs among the town tiles: stadium, appraiser, fortune teller"""
    for bank in (0xd, 0xa5):
        for tiles, x0, x1, y0, y1, s, y in SIGNS:
            at = [bank * 0x4000 + 16 * t for t in tiles]
            px = [[p for o in at for p in font.decode(im.src[o:o + 16])[8 * j:8 * j + 8]] for j in range(8)]
            n = {px[j][i] for j in range(y0, y1) for i in range(x0, x1)}
            paper, ink = (max(n), min(n)) if s == 'Stadium' else (0, 3)
            for j in range(y0, y1): px[j][x0:x1] = [paper] * (x1 - x0)
            cols = columns(s, x1 - x0)
            for i, v in enumerate(cols):
                for j in range(7):
                    if v >> j & 1: px[y + j][x0 + (x1 - x0 - len(cols)) // 2 + i] = ink
            for k, o in enumerate(at): im.put(o, font.encode([p for r in px for p in r[8 * k:8 * k + 8]]))


SIGNS = [(range(0x3e, 0x44), 4, 44, 1, 8, 'Stadium', 1), (range(0x69, 0x6d), 1, 30, 1, 8, 'Appraise', 1), ((0x8f, 0x92, 0x93, 0x96), 1, 28, 1, 8, 'Fortune', 1)]


# text cells that direct printing needs besides the original ones, and reserved ones it no longer uses
row = lambda y, x0, x1: [20 * y + x for x in range(x0, x1)]
RESERVE = {0x56ad2: row(1, 7, 11),
           0x54000: [i for y in range(2, 15, 3) for i in row(y, 8, 19)],
           0x7a1c8: [i for y in range(3, 16, 2) for i in row(y, 5, 16)],
           0x626e2: row(9, 14, 17),
           0x84302: row(1, 15, 16)}
RELEASE = {0x54000: [i for y in range(3, 16, 3) for i in row(y, 15, 17)], 0x7a1c8: [i for y in range(4, 17, 2) for i in row(y, 11, 13)]}


def install(im):
    twin = pairs(); grown = []
    for at, edit in screen_edits().items():
        for a in (at, twin.get(at)):
            if a is None: print(f'graphics: {at:06x} has no monochrome copy'); continue
            c = Canvas(im.src, a); edit(c); g = c.commit(im, im.store, own=NAME_CELLS if at in NAMING else {}, reserve=RESERVE.get(at, ()), release=RELEASE.get(at, ()))
            if g: grown.append(f'{a:06x}+{g}={len(c.s.tileset) + g}')
    town(im); species_names(im)
    print('graphics: grown', ' '.join(grown))
