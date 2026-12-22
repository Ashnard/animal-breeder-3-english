"""Linear SM83 disassembler that knows this game's `rst $20` far call (bank, addr inline).

  python tools/sm83.py BANK ADDR [LEN]      python tools/dis.py xref BANK ADDR
"""
import sys
from pathlib import Path
ROM = (Path(__file__).resolve().parents[1] / 'rom/animalbreeder3.gbc').read_bytes()
R = 'b c d e h l [hl] a'.split()
RP = 'bc de hl sp'.split()
RP2 = 'bc de hl af'.split()
CC = 'nz z nc c'.split()
ALU = ['add', 'adc', 'sub', 'sbc', 'and', 'xor', 'or', 'cp']
ROT = 'rlc rrc rl rr sla sra swap srl'.split()


def off(bank, addr):
    return addr if addr < 0x4000 else bank * 0x4000 + addr - 0x4000


def one(rom, bank, a):
    o = off(bank, a)
    op = rom[o]; n = rom[o + 1]; nn = n | rom[o + 2] << 8
    x, y, z = op >> 6, op >> 3 & 7, op & 7
    p, q = y >> 1, y & 1
    rel = f'${(a + 2 + (n - 256 if n > 127 else n)) & 0xffff:04x}'
    if op == 0xe7:
        b, t = rom[o + 1], rom[o + 2] | rom[o + 3] << 8
        return 4, f'far {b:02x}:{t:04x}'
    if x == 1:
        return 1, 'halt' if op == 0x76 else f'ld {R[y]},{R[z]}'
    if x == 2:
        return 1, f'{ALU[y]} {R[z]}'
    if x == 0:
        if z == 0:
            if y == 0: return 1, 'nop'
            if y == 1: return 3, f'ld [${nn:04x}],sp'
            if y == 2: return 2, 'stop'
            return 2, f'jr {rel}' if y == 3 else f'jr {CC[y-4]},{rel}'
        if z == 1:
            return (1, f'add hl,{RP[p]}') if q else (3, f'ld {RP[p]},${nn:04x}')
        if z == 2:
            m = ['[bc]', '[de]', '[hl+]', '[hl-]'][p]
            return 1, f'ld a,{m}' if q else f'ld {m},a'
        if z == 3: return 1, f'{"dec" if q else "inc"} {RP[p]}'
        if z == 4: return 1, f'inc {R[y]}'
        if z == 5: return 1, f'dec {R[y]}'
        if z == 6: return 2, f'ld {R[y]},${n:02x}'
        return 1, 'rlca rrca rla rra daa cpl scf ccf'.split()[y]
    if z == 0:
        if y < 4: return 1, f'ret {CC[y]}'
        return 2, [f'ldh [${n:02x}],a', f'add sp,${n:02x}', f'ldh a,[${n:02x}]', f'ld hl,sp+${n:02x}'][y - 4]
    if z == 1:
        if not q: return 1, f'pop {RP2[p]}'
        return 1, ['ret', 'reti', 'jp hl', 'ld sp,hl'][p]
    if z == 2:
        if y < 4: return 3, f'jp {CC[y]},${nn:04x}'
        return [(1, 'ldh [c],a'), (3, f'ld [${nn:04x}],a'), (1, 'ldh a,[c]'), (3, f'ld a,[${nn:04x}]')][y - 4]
    if z == 3:
        if y == 0: return 3, f'jp ${nn:04x}'
        if y == 1:
            r = R[n & 7]
            return 2, f'{ROT[n >> 3 & 7]} {r}' if n < 64 else f'{["", "bit", "res", "set"][n >> 6]} {n >> 3 & 7},{r}'
        if y == 6: return 1, 'di'
        if y == 7: return 1, 'ei'
    if z == 4 and y < 4: return 3, f'call {CC[y]},${nn:04x}'
    if z == 5:
        if not q: return 1, f'push {RP2[p]}'
        if p == 0: return 3, f'call ${nn:04x}'
    if z == 6: return 2, f'{ALU[y]} ${n:02x}'
    if z == 7: return 1, f'rst ${y * 8:02x}'
    return 1, f'db ${op:02x}'


def dis(bank, a, length, rom=ROM):
    end = a + length
    out = []
    while a < end:
        n, s = one(rom, bank, a)
        out.append(f'{a:04x}: {rom[off(bank, a):off(bank, a) + n].hex():<9}{s}')
        a += n
    return '\n'.join(out)


def xref(bank, addr, rom=ROM):
    """call/jp from the same bank (or anywhere for bank 0) and rst $20 far calls."""
    lo, hi = (0, len(rom)) if addr < 0x4000 else (bank * 0x4000, bank * 0x4000 + 0x4000)
    w = addr.to_bytes(2, 'little')
    res = []
    for op in (0xcd, 0xc3, 0xc4, 0xcc, 0xd4, 0xdc, 0xc2, 0xca, 0xd2, 0xda, 0x21, 0x01, 0x11):
        i = rom.find(bytes([op]) + w, lo, hi)
        while i >= 0:
            res.append((i, f'{op:02x}')); i = rom.find(bytes([op]) + w, i + 1, hi)
    i = rom.find(bytes([0xe7, bank]) + w)
    while i >= 0:
        res.append((i, 'far')); i = rom.find(bytes([0xe7, bank]) + w, i + 1)
    return sorted(res)


if __name__ == '__main__':
    if sys.argv[1] == 'xref':
        for o, k in xref(int(sys.argv[2], 16), int(sys.argv[3], 16)):
            print(f'{o // 0x4000:02x}:{(o % 0x4000 + (0x4000 if o >= 0x4000 else 0)):04x} {k}')
    else:
        print(dis(int(sys.argv[1], 16), int(sys.argv[2], 16), int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x60))
