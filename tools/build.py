"""Build the English ROM:  python -X utf8 tools/build.py [--engine-only]"""
import sys
from hashlib import sha1
from pathlib import Path
import check_rom, engine, objects

ROOT = Path(__file__).resolve().parents[1]
FREE = [*range(0x1c, 0x1e), *range(0xb7, 0xbe), *range(0xc0, 0xc7), *range(0xd2, 0xf5)]  # blank banks
OUT = ROOT / 'build/Animal Breeder 3 EN.gbc'


class Image:
    """ROM image that refuses overlapping writes and checks the bytes it replaces."""
    def __init__(self, src):
        self.src = src; self.data = bytearray(src); self.spans = []
        self.banks = [[b, 0] for b in FREE]

    def put(self, o, b, old=None):
        end = o + len(b)
        assert 0 <= o <= end <= len(self.data), hex(o)
        if old is not None and self.src[o:o + len(old)] != old:
            raise ValueError(f'{o:06x}: expected {old.hex()}, found {self.src[o:o+len(old)].hex()}')
        for a, z in self.spans:
            if o < z and a < end: raise ValueError(f'{o:06x}-{end:06x} overlaps {a:06x}-{z:06x}')
        self.spans.append((o, end)); self.data[o:end] = b

    def store(self, data, align=1):
        """place data in the first blank bank with room; returns (bank, address).
        Tiles need align=16: they are copied by VRAM DMA, which ignores the low four address bits."""
        up = lambda n: -(-n // align) * align
        slot = next(s for s in self.banks if up(s[1]) + len(data) <= 0x4000)
        slot[1] = up(slot[1])
        bank, pos = slot
        o = bank * 0x4000 + pos
        if len(set(self.src[o:o + len(data)])) != 1: raise ValueError(f'bank {bank:02x} is not empty')
        self.put(o, data); slot[1] += len(data)
        return bank, 0x4000 + pos

    def finish(self):
        d = self.data
        d[0x14d] = (-sum(d[0x134:0x14d]) - 25) & 255
        d[0x14e:0x150] = bytes(2)
        d[0x14e:0x150] = (sum(d) & 0xffff).to_bytes(2, 'big')
        return bytes(d)


def build(engine_only=False, out=OUT):
    check_rom.check()
    im = Image(objects.ROM)
    engine.install(im.put, im.src)
    if not engine_only:
        import text, graphics, lettering, printer
        text.install(im)
        graphics.install(im)
        lettering.install(im)
        printer.install(im, objects.ROM); printer.progress(im)
    print('new banks:', ' '.join(f'{b:02x}:{n}' for b, n in im.banks if n))
    data = im.finish()
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(data)
    print(out, sha1(data).hexdigest())
    return data


if __name__ == '__main__':
    build('--engine-only' in sys.argv, ROOT / 'work/engine.gbc' if '--engine-only' in sys.argv else OUT)
