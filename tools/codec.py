"""Single-byte text encoding: ASCII, JIS X 0201 katakana, and hiragana at 86-9F / E0-FD.

DE (dakuten) or DF (handakuten) comes BEFORE its kana and shares its cell. B0 is the long vowel mark.
Other bytes decode to <XX>.
"""
import unicodedata
CODE = {0x86: 'を'}
for i, c in enumerate('ぁぃぅぇぉゃゅょっ'): CODE[0x87 + i] = c
for i, c in enumerate('あいうえおかきくけこさしすせそ'): CODE[0x91 + i] = c
for i, c in enumerate('。「」、・ヲァィゥェォャュョッーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン'): CODE[0xA1 + i] = c
for i, c in enumerate('たちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわん'): CODE[0xE0 + i] = c
CODE[0xFE] = 'ヵ'; CODE[0xFF] = 'ヶ'
for i in range(0x20, 0x7f): CODE[i] = chr(i)
CODE[0x5C] = '¥'
COMBINE = {0xDE: '\u3099', 0xDF: '\u309a'}
REV = {v: bytes([k]) for k, v in CODE.items()}
PAIR = {}
for _m, _u in COMBINE.items():
    for _k, _c in list(CODE.items()):
        s = unicodedata.normalize('NFC', _c + _u)
        if len(s) == 1:
            PAIR[(_m, _k)] = s
            REV[s] = bytes([_m, _k])

for _k, _c in ((0xEF, '目'), (0xF0, '科')):
    PAIR[(0xDF, _k)] = _c
    REV[_c] = bytes([0xDF, _k])


def decode(b):
    out = []
    i = 0
    while i < len(b):
        c = b[i]
        if c in COMBINE and i + 1 < len(b) and (c, b[i + 1]) in PAIR:
            out.append(PAIR[(c, b[i + 1])]); i += 2; continue
        out.append(CODE.get(c) or f'<{c:02X}>')
        i += 1
    return ''.join(out)


def encode(s):
    out = bytearray()
    i = 0
    while i < len(s):
        if s[i] == '<' and s[i + 3:i + 4] == '>':
            out.append(int(s[i + 1:i + 3], 16)); i += 4
        else:
            out += REV[s[i]]; i += 1
    return bytes(out)
