"""Route runner over gbemu-cli.

  python tools/emu.py ROM ROUTE OUT [--from STATE] [--save STATE] [--cols N] [--scale N]

ROUTE is comma separated: "60" waits 60 frames, "a:30" taps A then waits 30,
"a*5:30" repeats, "+" suffix after a step takes a shot ("a:30+").
Without any "+", every step is shot. Shots go to work/OUT/N.png plus sheet.png.
"""
import argparse, base64, io, re, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / 'gbemu-cli/cli/py'))
from gbemu import GBEmu  # noqa: E402

JP = ROOT / 'rom/animalbreeder3.gbc'
EN = ROOT / 'build/Animal Breeder 3 EN.gbc'
EXE = ROOT / 'gbemu-cli/build/gbemu.exe'


class Emu(GBEmu):
    def __init__(self, rom=JP, state=None, sav=None, boot='cgb_boot.bin'):
        super().__init__(str(EXE), bootrom_dir=str(ROOT / 'gbemu-cli/cli/bootroms'))
        self.load_rom(str(rom), model='cgb', boot=boot, seed=42, sav=str(sav) if sav else None)
        self.cmd('turbo')  # no wall-clock pacing; emulation is unchanged
        if state:
            self.cmd('snapshot.load', path=str(state))

    def frames(self, n):
        return self.cmd('run.frames', n=n)

    def press(self, keys, n=4, wait=0):
        self.cmd('input.press', keys=keys, frames=n)
        if wait:
            self.frames(wait)

    def shot(self):
        r = self.cmd('screen.capture')
        return Image.open(io.BytesIO(base64.b64decode(r['png_b64']))).convert('RGB')

    def save(self, path):
        self.cmd('snapshot.save', path=str(path))

    def region(self, name, off=0, n=None):
        size = {'vram': 0x4000, 'wram': 0x8000, 'hram': 0x7f, 'oam': 160, 'cart_ram': 0x8000}
        return self.mem_read(None, n or size[name], region=name, offset=off)

    def rd(self, addr, n=1, bank=None):
        return self.mem_read(addr, n, bank=bank)


STEP = re.compile(r'^(?:([a-z]+)(?:\*(\d+))?:)?(\d+)(\+?)$')


def run(e, route):
    steps = [STEP.match(s.strip()) for s in route.split(',')]
    assert all(steps), route
    every = not any(m[4] for m in steps)
    shots = []
    for m in steps:
        for _ in range(int(m[2] or 1)):
            if m[1]:
                e.press(m[1])
            e.frames(int(m[3]))
            if every:
                shots.append(e.shot())
        if m[4] and not every:
            shots.append(e.shot())
    return shots


def sheet(shots, cols=5, scale=1):
    w, h = shots[0].size
    s = Image.new('RGB', ((w + 4) * cols, (h + 4) * ((len(shots) + cols - 1) // cols)), (255, 0, 255))
    for i, im in enumerate(shots):
        s.paste(im, (i % cols * (w + 4), i // cols * (h + 4)))
    return s.resize((s.width * scale, s.height * scale), 0) if scale > 1 else s


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('rom'); ap.add_argument('route'); ap.add_argument('out')
    ap.add_argument('--from', dest='state'); ap.add_argument('--save'); ap.add_argument('--sav')
    ap.add_argument('--cols', type=int, default=5); ap.add_argument('--scale', type=int, default=1)
    a = ap.parse_args()
    out = ROOT / 'work' / a.out
    out.mkdir(parents=True, exist_ok=True)
    rom = {'jp': JP, 'en': EN}.get(a.rom) or Path(a.rom)
    with Emu(rom, a.state and ROOT / 'work' / a.state, a.sav) as e:
        shots = run(e, a.route)
        for i, im in enumerate(shots):
            im.save(out / f'{i}.png')
        sheet(shots, a.cols, a.scale).save(out / 'sheet.png')
        (out / 'vram.bin').write_bytes(e.region('vram'))
        (out / 'wram.bin').write_bytes(e.region('wram'))
        if a.save:
            e.save(ROOT / 'work' / a.save)
    print(out / 'sheet.png', len(shots))
