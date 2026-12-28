; The sign with a place's name. Its row between the borders is 8 pixels high; characters need 11, so the border above
; the text gets tiles of its own, with three pixel rows of the text in them.
; Only the columns with text have such tiles: below $e0 are the steps of people, who may come into view meanwhile.

DEF ZH_SIGN_WIDTH EQU SCREEN_WIDTH - 2
DEF ZH_SIGN_TEXT_Y EQU 5
DEF ZH_SIGN_TEXT_HEIGHT EQU 11 ; the last of the 12 rows is empty
DEF ZH_SIGN_ROWS EQUS "wZhMark" ; what is drawn next: 12 rows of 2 bytes
DEF ZH_SIGN_NAME EQUS "(wZhMark + 24)"
DEF ZH_SIGN_LETTER EQUS "(wZhMark + 48)"
DEF ZH_SIGN_STRIP EQUS "(wDecompressScratch + 8 tiles)" ; the two rows of tiles

SECTION "Zh Sign", ROMX

ZhLoadSign::
; in: wStringBuffer1 = the name, wDecompressScratch = the sign's frame
	ld hl, wStringBuffer1
	ld de, ZH_SIGN_NAME
	ld bc, 24
	rst CopyBytes
	ldh a, [rWBK]
	push af
	ld a, BANK(wDecompressScratch)
	ldh [rWBK], a
	call .DrawFrame

	; from half of what the text leaves
	ld hl, ZH_SIGN_NAME
	ld b, ZH_SIGN_WIDTH * TILE_WIDTH
.width_loop
	ld a, [hli]
	cp '@'
	jr z, .got_width
	cp ' '
	ld a, b
	jr nc, .narrow
	inc hl
	sub 4
.narrow
	sub 8
	ld b, a
	jr .width_loop
.got_width
	ld a, ZH_SIGN_WIDTH * TILE_WIDTH - 1
	srl b
	sbc b ; an odd pixel is left over on the right
	ld c, a ; the last pixel with text
	ld a, b
	ld [wZhKey], a
rept 3
	srl b
	srl c
endr
	ld a, b
	ld [wZhSignLeft], a
	ld a, c
	sub b
	inc a
	ld [wZhSignColumns], a

	ld hl, ZH_SIGN_NAME
.loop
	ld a, [hli]
	cp '@'
	jr z, .drawn
	cp ' '
	jr nc, .letter
	ld b, a
	ld a, [hli]
	ld c, a
	push hl
	ld a, BANK(wZhGlyphs)
	ldh [rWBK], a
	farcall ZhGlyphRows
	ld de, ZH_SIGN_ROWS
	ld bc, 24
	rst CopyBytes
	ld a, BANK(wDecompressScratch)
	ldh [rWBK], a
	ld a, 12
	jr .draw

.letter
	push hl
	push af
	ld hl, ZH_SIGN_ROWS
	ld bc, 24
	xor a
	rst ByteFill
	pop af
	call .ReadLetter
	ld a, 8
.draw
	push af
	call .Draw
	pop af
	ld hl, wZhKey
	add [hl]
	ld [hl], a
	pop hl
	jr .loop

.drawn
	ld hl, ZH_SIGN_STRIP
	call .GetNameTiles
	ld hl, vTiles0 tile ZH_SIGN_TILES
	call Request2bppInWRA6
	ld hl, ZH_SIGN_STRIP + ZH_SIGN_WIDTH tiles
	call .GetNameTiles
	; right behind the others
	ld l, c
	ld h, 0
rept 4
	add hl, hl
endr
	ld a, h
	add HIGH(vTiles0 tile ZH_SIGN_TILES)
	ld h, a
	assert LOW(vTiles0 tile ZH_SIGN_TILES) == 0
	call Request2bppInWRA6
	pop af
	ldh [rWBK], a
	ret

.GetNameTiles:
; in: hl = a row of the strip
; out: de = its first tile with text, c = how many there are
	ld a, [wZhSignLeft]
	swap a ; times the size of a tile
	ld c, a
	and $f
	ld b, a
	ld a, c
	and $f0
	ld c, a
	add hl, bc
	ld d, h
	ld e, l
	ld a, [wZhSignColumns]
	ld c, a
	ret

.DrawFrame:
	ld hl, ZH_SIGN_STRIP
	ld c, 2
	call .Border
	ld b, ZH_SIGN_WIDTH * TILE_HEIGHT
.middle_loop
	ld a, $ff ; the font's opaque background
	ld [hli], a
	xor a
	ld [hli], a
	dec b
	jr nz, .middle_loop
	ret

.Border:
; Tiles c, c, c - 1, c - 1 of the frame, over and over.
	ld b, 0
.border_loop
	ld a, b
	and 2
	ld a, c
	jr z, .got_tile
	dec a
.got_tile
	swap a
	ld e, a
	ld d, HIGH(wDecompressScratch)
	push bc
	ld b, TILE_SIZE
.copy
	ld a, [de]
	inc de
	ld [hli], a
	dec b
	jr nz, .copy
	pop bc
	inc b
	ld a, b
	cp ZH_SIGN_WIDTH
	jr nz, .border_loop
	ret

.ReadLetter:
	cp ' '
	ret z
	cp '¯'
	ret z
	push af
	farcall LoadStandardFontPointer
	pop af
	sub 'A'
	ld c, a
	ld b, 0
rept 3
	sla c
	rl b
endr
	add hl, bc
	ld de, ZH_SIGN_LETTER
	ld bc, TILE_1BPP_SIZE
	ld a, BANK(FontTiles)
	call FarCopyBytes
	ld hl, ZH_SIGN_ROWS + 4 * 2
	ld de, ZH_SIGN_LETTER
	ld b, TILE_1BPP_SIZE
.letter_loop
	ld a, [de]
	inc de
	ld [hli], a
	inc hl
	dec b
	jr nz, .letter_loop
	ret

.Draw:
; The rows, at pixel [wZhKey] of the strip.
	ld de, ZH_SIGN_ROWS
	ld a, ZH_SIGN_TEXT_Y
.row
	ld [wZhKey + 1], a
	; hl = strip + (y / 8 * width + x / 8) tiles + y % 8 * 2
	ld hl, ZH_SIGN_STRIP
	ld bc, ZH_SIGN_WIDTH tiles
	cp 8
	jr c, .got_row
	add hl, bc
.got_row
	and 7
	add a
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [wZhKey]
	and $f8
	ld c, a
	add hl, bc
	add hl, bc
	ld a, [de]
	inc de
	ld b, a
	ld a, [de]
	inc de
	and $f0
	ld c, a
	push de
	ld d, 0
	ld a, [wZhKey]
	and 7
	jr z, .shifted
.shift
	srl b
	rr c
	rr d
	dec a
	jr nz, .shift
.shifted
	ld a, b
	call .Put
	ld a, c
	call .Put
	ld a, d
	call .Put
	pop de
	ld a, [wZhKey + 1]
	inc a
	cp ZH_SIGN_TEXT_Y + ZH_SIGN_TEXT_HEIGHT
	jr nz, .row
	ret

.Put:
; Ink in one tile, and on to the next.
	ld e, a
	or [hl]
	ld [hli], a
	ld a, e
	or [hl]
	ld [hl], a
	ld a, l
	add TILE_SIZE - 1
	ld l, a
	adc h
	sub l
	ld h, a
	ret
