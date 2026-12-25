"""Proportional text renderer. The comments in SRC name the original routine each part replaces."""
import asm
import font

FONT16 = 0x8637          # original 16-byte glyphs, index order of 02:4537
COUNT = 0x108
WIDE = COUNT             # code A0: a blank 8-pixel cell
CODE = 0x6200            # bank 2 free space

SRC = r'''
; ---- glyph lookup: B = prefix byte, C = code -> HL = 8 rows, A = advance (keeps BC, DE)
getglyph:
    push bc
    ld a,c
    cp $a0
    jr nz,.map
    ld bc,WIDE
    jr .idx
.map:
    call $44c1
.idx:
    ld hl,WIDTHS
    add hl,bc
    ld a,[hl]
    ld l,c
    ld h,b
    add hl,hl
    add hl,hl
    add hl,hl
    ld bc,GLYPHS
    add hl,bc
    pop bc
    ret

; ---- prep: BC = char, A = shift -> S = left rows, S+8 = right rows (keeps BC, DE, HL)
prep:
    push bc
    push de
    push hl
    ld [S+16],a
    call getglyph
    ld [S+17],a
    ld de,S
    ld b,$08
.row:
    ld a,[hl+]
    push hl
    ld h,a
    ld l,$00
    ld a,[S+16]
    or a
    jr z,.done
.sh:
    srl h
    rr l
    dec a
    jr nz,.sh
.done:
    ld a,h
    ld [de],a
    ld a,e
    add $08
    ld e,a
    ld a,l
    ld [de],a
    ld a,e
    sub $07
    ld e,a
    pop hl
    dec b
    jr nz,.row
    pop hl
    pop de
    pop bc
    ret

; ---- DE = tile address: OR the left rows in if the pen was mid-tile, else replace the tile
putleft:
    push bc
    push hl
    ld hl,S
    ld b,$08
    ld a,[S+16]
    or a
    jr z,copy
merge:
    di
    ldh a,[$41]
    and $02
    jr nz,mergewait
    ld a,[de]
    or [hl]
    ld [de],a
    inc de
    ld [de],a
    ei
    inc de
    inc hl
    dec b
    jr nz,merge
    pop hl
    pop bc
    ret
mergewait:
    ei
    jr merge
putright:
    push bc
    push hl
    ld hl,S+8
    ld b,$08
copy:
    di
    ldh a,[$41]
    and $02
    jr nz,copywait
    ld a,[hl]
    ld [de],a
    inc de
    ld [de],a
    ei
    inc de
    inc hl
    dec b
    jr nz,copy
    pop hl
    pop bc
    ret
copywait:
    ei
    jr copy

; ---- A = tile number -> DE = its address (keeps BC, HL)
tileaddr:
    push bc
    call $2d7d
    ld e,c
    ld d,b
    pop bc
    sla e
    rl d
    sla e
    rl d
    sla e
    rl d
    sla e
    rl d
    ret

; ---- HL = window, E = column, D = row -> DE = tile address (window tiles rotate when it scrolls)
wintile:
    push bc
    push hl
    push hl
    call $60a4
    push de
    ld e,d
    ld a,c
    call $3157
    pop de
    ld d,$00
    add hl,de
    ld e,l
    pop hl
    push hl
    ld bc,$0002
    add hl,bc
    ld a,[hl]
    ld bc,$000b
    add hl,bc
    ld b,a
    ld a,[hl]
    add e
    cp b
    jr c,.ok
    sub b
.ok:
    pop hl
    inc hl
    add [hl]
    call tileaddr
    pop hl
    pop bc
    ret

; ---- replaces 02:610A. HL = window, BC = char. A = 0 if the window must scroll first (char kept pending)
winprint:
    push bc
    push hl
    call getglyph
    pop hl
    ld e,a
    push hl
    ld bc,$0007
    add hl,bc
    ld a,[hl]
    pop hl
    add e
    ld e,a
    call $60a4
    ld a,c
    add a
    add a
    add a
    dec e                    ; the glyph's last column is blank and may hang over
    cp e
    jr nc,.fits
    call $6032
.fits:
    pop bc
    call $605e
    or a
    jr nz,.draw
    call $613a
    xor a
    ret
.draw:
    push bc
    push hl
    ld de,$0007
    add hl,de
    ld a,[hl]
    pop hl
    and $07
    call prep
    xor a
    call $18bc
    push af
    call $6010
    push de
    call wintile
    call putleft
    pop de
    ld a,[S+16]
    ld b,a
    ld a,[S+17]
    add b
    cp $09
    jr c,.noright
    push de
    inc e
    call $60a4
    ld a,e
    cp c
    jr nc,.clip
    call wintile
    call putright
.clip:
    pop de
.noright:
    pop af
    call $18bc
    push hl
    ld bc,$0007
    add hl,bc
    ld a,[S+17]
    add [hl]
    ld [hl+],a
    srl a
    srl a
    srl a
    inc hl
    ld [hl],a
    pop hl
    ld a,d
    far 02:$42d1
    pop bc
    xor a
    dec a
    ret

; ---- replaces 02:6004 (set cursor to column E, row D): also moves the pixel pen
setcursor:
    push hl
    push de
    ld de,$0007
    add hl,de
    pop de
    ld a,e
    add a
    add a
    add a
    ld [hl+],a
    inc hl
    ld a,e
    ld [hl+],a
    ld [hl],d
    pop hl
    ret

; ---- script print. HL = script thread, A = window number, BC = char.
; Yields a frame only when the pen enters a new tile, so typing speed per pixel is unchanged.
threadprint:
    push hl
    call $41aa
    push hl
    ld de,$0007
    add hl,de
    ld a,[hl]
    pop hl
    push af
    call winprint
    ld d,a
    push de
    ld de,$0007
    add hl,de
    pop de
    pop af
    xor [hl]
    pop hl
    ld e,a
    ld a,d
    or a
    jr z,.yield
    ld a,e
    and $f8
    jr z,.ret
.yield:
    bit 2,[hl]
    jr nz,.ret
    set 6,[hl]
.ret:
    ld a,d
    ret

; ---- replaces the body of 01:612E: print on tiles already on the BG map.
; C067 = sub-pixel in bits 5-7 and column in bits 0-4, C068 = row.
directprint:
    push hl
    push bc
    ld a,[$c067]
    swap a
    srl a
    and $07
    call prep
    ld a,[$c067]
    and $1f
    call .tile
    push af
    call putleft
    pop af
    call $18bc
    ld a,[S+16]
    ld b,a
    ld a,[S+17]
    add b
    ld b,a
    cp $09
    jr c,.adv
    ld a,[$c067]
    inc a
    and $1f
    push bc
    call .tile
    push af
    call putright
    pop af
    call $18bc
    pop bc
.adv:
    ld a,b
    and $07
    swap a
    add a
    ld c,a
    ld a,b
    srl a
    srl a
    srl a
    ld b,a
    ld a,[$c067]
    add b
    and $1f
    or c
    ld [$c067],a
    pop bc
    pop hl
    ret
; A = column -> DE = address of the tile mapped there, its VRAM bank selected, A = old bank
.tile:
    ld e,a
    ld a,[$c068]
    ld d,a
    call $2ed4
    ld hl,$c069
    ld b,$01
    ld c,$00
    call $2c25
    ld a,[$c06a]
    call tileaddr
    ld a,[$c069]
    and $08
    srl a
    srl a
    srl a
    jp $18bc
'''


def tables(src):
    glyphs = bytearray(); widths = bytearray()
    for i in range(COUNT):
        c = chr(0x20 + i)
        if i < 0x5f and c != '\\' and c in font.COLUMNS:
            w, rows = font.glyph(c)
        else:
            w, rows = 8, src[FONT16 + 16 * i:][:16:2]
        glyphs += rows; widths.append(w)
    return bytes(widths) + b'\x08', bytes(glyphs) + bytes(8)


def install(put, src):
    widths, glyphs = tables(src)
    code, lab = asm.assemble(SRC, CODE, dict(S=0xC9E6, WIDE=WIDE, WIDTHS=0, GLYPHS=0))
    wat = CODE + len(code)
    gat = wat + len(widths)
    code, lab = asm.assemble(SRC, CODE, dict(S=0xC9E6, WIDE=WIDE, WIDTHS=wat, GLYPHS=gat))
    blob = code + widths + glyphs
    assert gat + len(glyphs) <= 0x8000
    at = lambda bank, a: bank * 0x4000 + a - 0x4000
    put(at(2, CODE), blob, bytes(len(blob)))
    jp = lambda name: b'\xc3' + lab[name].to_bytes(2, 'little')
    put(at(2, 0x610a), jp('winprint'), bytes.fromhex('cd5e60'))
    put(at(2, 0x6004), jp('setcursor'), bytes.fromhex('e5d511'))
    # 01:5C5C  call 5CE3 / far threadprint / ret
    put(at(1, 0x5c5f), asm.assemble(f'far 02:${lab["threadprint"]:04x}\nret', 0x5c5f)[0], bytes.fromhex('e5211300e7'))
    put(at(1, 0x612e), asm.assemble(f'far 02:${lab["directprint"]:04x}\nld a,$ff\nret', 0x612e)[0], bytes.fromhex('e5c5fa67c05ffa'))
    return lab
