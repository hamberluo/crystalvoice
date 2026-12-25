; Draws 12x12 characters and letters into a pool of background tiles.
;
; A character at tile (x, y) covers the lower 12 of the 16 pixel rows of tiles y - 1 and y, and a column and a half.
; Two characters in a row share the middle one of three columns.

DEF ZH_POOL_START EQU 'A'
DEF ZH_POOL_END EQU '<ID>'
DEF ZH_POOL_SIZE EQU ZH_POOL_END - ZH_POOL_START
DEF ZH_LETTER EQU 1
DEF ZH_HALF_EMPTY EQU $ff
DEF ZH_LOWER_F EQU 7

SECTION "Zh Render", ROMX

_ZhPlaceChar::
; in: bc = character, hl = coords
; out: hl = the next free column
	ld a, [wZhHalfChar]
	and a
	jr z, .first
	ld a, [wZhNextCoord]
	cp l
	jr nz, .first
	ld a, [wZhNextCoord + 1]
	cp h
	jr nz, .first
	dec hl
	ld a, [wZhHalfTile]
	cp [hl]
	jr z, .second
	inc hl

.first
	xor a
	ld [wZhFreshTop], a
	ld [wZhFreshBottom], a
	ld de, 0
	call ZhPlaceColumn
	xor a
	ld [wZhFreshTop], a
	ld [wZhFreshBottom], a
	ld de, ZH_HALF_EMPTY << 8
	call ZhPlaceColumn
	dec hl
	ld a, [hli]
	ld [wZhHalfTile], a
	ld a, l
	ld [wZhNextCoord], a
	ld a, h
	ld [wZhNextCoord + 1], a
	ld a, b
	ld [wZhHalfChar], a
	ld a, c
	ld [wZhHalfChar + 1], a
	ret

.second
	push bc
	ld d, b
	ld e, c
	ld a, [wZhHalfChar]
	ld b, a
	ld a, [wZhHalfChar + 1]
	ld c, a
	call ZhPlaceColumn
	pop bc
	xor a
	ld [wZhHalfChar], a
	ld [wZhFreshTop], a
	ld [wZhFreshBottom], a
	res 7, c
	ld de, 0
	; fallthrough

ZhPlaceColumn:
; Draw the two tiles bc:de describe (as in wZhPool0-3, without the row) at hl and above it, and step hl right.
; Preserves bc.
	push hl
	push de
	push bc
	ld a, [wTextboxFlags]
	bit USE_BG_MAP_WIDTH_F, a
	ld bc, -SCREEN_WIDTH
	jr z, .got_width
	ld bc, -TILEMAP_WIDTH
.got_width
	add hl, bc
	pop bc
	pop de
	push bc
	ld a, [wZhFreshTop]
	call .Place
	ld [wZhFreshTop], a
	pop bc
	pop hl
	push bc
	set ZH_LOWER_F, b
	ld a, [wZhFreshBottom]
	call .Place
	ld [wZhFreshBottom], a
	pop bc
	inc hl
	ret

.Place:
	ld [wZhReuse], a
	call ZhGetTile
	ld [hl], a
	ld a, [wZhFresh]
	ret

ZhLetterTile::
; in: a = letter
; out: a = its tile
	push bc
	push de
	ld b, ZH_LETTER
	ld c, a
	ld de, 0
	xor a
	ld [wZhReuse], a
	call ZhGetTile
	pop de
	pop bc
	ret

ZhGetTile:
; in: bcde = what to show
; out: a = a tile that shows it, ' ' if there is nothing to show or no tile left
; Preserves bc, de and hl.
	push hl
	push de
	push bc
	ld hl, wZhKey
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	ld a, d
	ld [hli], a
	ld [hl], e
	xor a
	ld [wZhFresh], a
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a

	ld hl, wZhPool1 + ZH_POOL_START
	lb de, ZH_POOL_SIZE, HIGH(wZhPool1)
.search
	ld a, [hli]
	cp c
	jr z, .check
.next
	dec d
	jr nz, .search

	call ZhDraw
	ld a, ' '
	jr z, .done
	ld a, [wZhReuse]
	and a
	call z, ZhTakeTile
	jr c, .failed
	ld [wZhFresh], a
	ld l, a
	ld h, HIGH(wZhPool0)
	ld de, wZhKey
rept 4
	ld a, [de]
	inc de
	ld [hl], a
	inc h
endr
	ld a, l
	call ZhWriteTile
	ld a, [wZhFresh]
.done
	ld b, a
	pop af
	ldh [rWBK], a
	ld a, b
	pop bc
	pop de
	pop hl
	ret

.check
	push hl
	dec l
	dec h
	ld a, [hl]
	cp b
	jr nz, .different
	inc h
	inc h
	ld a, [wZhKey + 2]
	cp [hl]
	jr nz, .different
	inc h
	ld a, [wZhKey + 3]
	cp [hl]
	jr nz, .different
	ld a, l
	pop hl
	jr .done
.different
	pop hl
	jr .next

.failed
	ld hl, wZhPoolFail
	inc [hl]
	ld a, ' '
	jr .done

ZhTakeTile:
; Find a free tile, going round the pool so that a tile rests as long as it can before it changes.
; out: a = tile, or carry if there is none
	call .Find
	ret nc
	call ZhCollect
.Find:
	ld a, [wZhPoolNext]
	ld l, a
	ld h, HIGH(wZhPool0)
	ld b, ZH_POOL_SIZE
.loop
	ld a, l
	cp ZH_POOL_START
	jr c, .wrap
	cp ZH_POOL_END
	jr c, .in_range
.wrap
	ld l, ZH_POOL_START
.in_range
	ld a, [hl]
	and a
	jr z, .found
	inc l
	dec b
	jr nz, .loop
	scf
	ret
.found
	ld a, l
	inc a
	ld [wZhPoolNext], a
	dec a ; clears no carry, and none is set here
	and a
	ret

ZhCollect:
; Free the pool tiles that neither the screen nor anything it will be restored from shows.
	ld hl, wZhMark
	ld bc, $80
	xor a
	rst ByteFill
	ld de, wTilemap
	ld bc, SCREEN_AREA
	call .Mark

	; Windows covered by others, from the pointer (which moves down) to the bottom. Their attributes and headers are
	; read as tiles too: that can keep a tile too long, not free one too early.
	ld hl, wWindowStackPointer
	ld a, [hli]
	ld e, a
	ld d, [hl]
	inc de
	ld a, LOW(wWindowStackBottom)
	sub e
	ld c, a
	ld a, HIGH(wWindowStackBottom)
	sbc d
	ld b, a
	inc bc
	cp HIGH(SIZEOF("Window Stack"))
	jr nc, .no_windows ; not set up yet
	or c
	jr z, .no_windows
	ld a, BANK(wWindowStack)
	ldh [rWBK], a
	call .Mark
.no_windows

	; Battles keep a copy of the screen. Elsewhere something else is there.
	ld a, [wBattleMode]
	and a
	jr z, .no_copy
	ld a, BANK(wTempTileMap)
	ldh [rWBK], a
	ld de, wTempTileMap
	ld bc, SCREEN_AREA
	call .Mark
.no_copy
	ld a, BANK(wZhPool0)
	ldh [rWBK], a

	ld l, ZH_POOL_START
	ld b, ZH_POOL_SIZE
.sweep
	ld h, HIGH(wZhMark)
	res 7, l
	ld a, [hl]
	set 7, l
	and a
	jr nz, .used
	ld h, HIGH(wZhPool0)
	ld [hl], a
.used
	inc l
	dec b
	jr nz, .sweep
	ret

.Mark:
; Mark the bc tiles from de on.
	ld h, HIGH(wZhMark)
	inc c
	inc b
	jr .next
.loop
	ld a, [de]
	inc de
	sub $80
	jr c, .next
	ld l, a
	ld [hl], h ; not 0
.next
	dec c
	jr nz, .loop
	dec b
	jr nz, .loop
	ret

ZhRedrawPool::
; Put the tiles in use back into VRAM after something else was there.
	ldh a, [hRequestOpaque1bpp]
	ld [wZhOpaque], a
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	call ZhCollect
	ld l, ZH_POOL_START
.loop
	ld h, HIGH(wZhPool0)
	ld a, [hl]
	and a
	jr z, .next
	push hl
	ld de, wZhKey
rept 4
	ld a, [hl]
	inc h
	ld [de], a
	inc de
endr
	call ZhDraw
	pop hl
	push hl
	ld a, l
	call ZhWriteTile
	pop hl
.next
	inc l
	ld a, l
	cp ZH_POOL_END
	jr nz, .loop
	pop af
	ldh [rWBK], a
	ret

ZhDraw:
; Draw what wZhKey describes into wZhTile.
; out: z if it is empty
	ld hl, wZhKey
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	ld a, b
	cp ZH_LETTER
	jr z, .letter
	ld d, [hl]
	inc hl
	ld e, [hl]
	call ZhGlyphRows ; hl = the character's rows for this tile, a = how many
	ld b, a
	ld a, d
	and a
	jr nz, .shared
	bit 7, c
	jr z, .last_column
	call .Start
.first_loop
	ld a, [hli]
	inc hl
	ld [de], a
	inc de
	dec b
	jr nz, .first_loop
	jr .finish

.last_column
	call .Start
.last_loop
	ld a, [hli]
	and $0f
	ld c, a
	ld a, [hli]
	and $f0
	or c
	swap a
	ld [de], a
	inc de
	dec b
	jr nz, .last_loop
	jr .finish

.shared
	push de
	push bc
	call .Start
.left_loop
	inc hl
	ld a, [hli]
	and $f0
	ld [de], a
	inc de
	dec b
	jr nz, .left_loop
	pop bc
	pop de
	ld a, d
	inc a ; ZH_HALF_EMPTY?
	jr z, .finish
	push bc
	ld c, e
	ld a, [wZhKey]
	and 1 << ZH_LOWER_F
	or d
	ld b, a
	call ZhGlyphRows
	pop bc
	ld de, wZhTile
	ld a, b
	cp 8
	jr z, .right_loop
	ld de, wZhTile + 4
.right_loop
	ld a, [hli]
	inc hl
	swap a
	and $0f
	ld c, a
	ld a, [de]
	or c
	ld [de], a
	inc de
	dec b
	jr nz, .right_loop
	jr .finish

.letter
	push bc
	farcall LoadStandardFontPointer
	pop bc
	ld a, c
	sub 'A'
	ld c, a
	ld b, 0
	; TILE_1BPP_SIZE = 8
rept 3
	sla c
	rl b
endr
	add hl, bc
	ld de, wZhTile
	ld bc, TILE_1BPP_SIZE
	ld a, BANK(FontTiles)
	call FarCopyBytes
.finish
	ld hl, wZhTile
	xor a
rept TILE_1BPP_SIZE
	or [hl]
	inc hl
endr
	and a
	ret

.Start:
; de = where the first of b rows goes in wZhTile. An upper tile's 4 rows leave its first 4 empty.
	ld de, wZhTile
	ld a, b
	cp 8
	ret z
	xor a
rept 4
	ld [de], a
	inc de
endr
	ret

ZhGlyphRows:
; in: b = first byte | row, c = second byte, bit 7 ignored
; out: hl = the rows of the character that the row's tile shows, a = how many
; Preserves bc and de.
	push de
	push bc
	push bc
	res ZH_LOWER_F, b
	set 7, c
	; one of the last two?
	ld hl, wZhGlyphs
	call .Is
	ld a, 0
	jr z, .got_slot
	ld hl, wZhGlyphs + 26
	call .Is
	ld a, 1
	jr z, .got_slot

	; read it over the one that was not used last
	ld a, [wZhGlyphSlot]
	xor 1
	ld hl, wZhGlyphs
	jr z, .got_buffer
	ld hl, wZhGlyphs + 26
.got_buffer
	push af
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	push hl
	ld d, h
	ld e, l
	; bank and page
	ld a, b
	sub ZH_FIRST_CODE
	ld b, ZH_FIRST_BANK
.bank_loop
	cp ZH_BANK_PAGES
	jr c, .got_bank
	sub ZH_BANK_PAGES
	inc b
	jr .bank_loop
.got_bank
	; hl = $4000 + page * 128 * 24 + character * 24
	push bc
	add a
	add a
	ld b, a
	add a
	add b ; page * 12
	add HIGH($4000)
	ld h, 0
	push af
	ld a, c
	and $7f
	ld l, a
	ld b, h
	ld c, l
	add hl, hl
	add hl, bc
	add hl, hl
	add hl, hl
	add hl, hl
	pop af
	add h
	ld h, a
	pop bc
	ld a, b
	ld bc, ZH_GLYPH_BYTES
	call FarCopyBytes
	pop hl
	dec hl
	dec hl
	pop af
.got_slot
	ld [wZhGlyphSlot], a
	inc hl
	inc hl
	pop bc
	bit ZH_LOWER_F, b
	ld a, 4
	jr z, .done
	ld bc, 4 * 2
	add hl, bc
	ld a, 8
.done
	pop bc
	pop de
	ret

.Is:
	ld a, [hli]
	cp b
	jr nz, .is_not
	ld a, [hld]
	cp c
	ret
.is_not
	dec hl
	ret

ZhWriteTile:
; Copy wZhTile to tile a, between the lines the LCD is reading.
	swap a
	ld l, a
	and $0f
	or HIGH(STARTOF(VRAM))
	ld h, a
	ld a, l
	and $f0
	ld l, a
	ldh a, [rVBK]
	push af
	xor a
	ldh [rVBK], a
	ld a, [wZhOpaque]
	and a
	ld c, 0
	jr z, .got_plane
	dec c
.got_plane
	ld de, wZhTile
	ld b, TILE_1BPP_SIZE
.loop
	di
.wait
	ldh a, [rSTAT]
	and %10 ; modes 2 and 3; mode 2 starting now leaves time enough
	jr nz, .wait
	ld a, [de]
	or c
	ld [hli], a
	ld a, [de]
	ld [hli], a
	ei
	inc de
	dec b
	jr nz, .loop
	pop af
	ldh [rVBK], a
	ret
