; Draws 12x12 characters and letters into a pool of background tiles.
;
; A character at tile (x, y) covers the lower 12 of the 16 pixel rows of tiles y - 1 and y, and a column and a half.
; Two characters in a row share the middle one of three columns. A letter or sign that follows such a half column begins
; in it too, and leaves the next one half empty.

DEF ZH_POOL_START EQU 'A'
DEF ZH_POOL_END EQU '<ID>'
DEF ZH_POOL_SIZE EQU ZH_POOL_END - ZH_POOL_START
DEF ZH_LETTER EQU 1
DEF ZH_HALF_EMPTY EQU $ff
DEF ZH_LOWER_F EQU 7
	assert ZH_FIRST_CODE + ZH_GLYPHS / 128 < ' ' ; see ZhDraw
DEF ZH_CELLS EQU 32 ; the most cells of a row that ZhMarkShown reads, in eights
DEF ZH_SEVERAL EQU $ff

SECTION "Zh Render", ROMX

_ZhPlaceLetter::
; in: a = letter or sign, hl = coords
; out: hl = the next free column
	ld b, ZH_LETTER
	ld c, a
	call ZhGoOn
	jr z, .second
	ld a, c
	cp '<ID>'
	jr nc, .got_tile
	cp ':' ; menus write it without PlaceString
	call nz, ZhLetterTile
.got_tile
	ld [hli], a
	ret

.second
	push bc
	call ZhPlaceShared
	pop bc
	jr ZhPlaceHalf

_ZhPlaceChar::
; in: bc = character, hl = coords
; out: hl = the next free column
	call ZhGoOn
	jr z, .second
	xor a
	ld [wZhFreshTop], a
	ld [wZhFreshBottom], a
	ld de, 0
	call ZhPlaceColumn
	; fallthrough
ZhPlaceHalf:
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

_ZhPlaceChar.second
	push bc
	call ZhPlaceShared
	pop bc
	xor a
	ld [wZhHalfChar], a
	ld [wZhFreshTop], a
	ld [wZhFreshBottom], a
	res 7, c
	ld de, 0
	jr ZhPlaceColumn

ZhDrawLastHalf::
; Draw the half-empty column that wZhLateHalf left out, if the text ends in one.
	xor a
	ld [wZhLateHalf], a
	ld hl, wZhHalfChar
	ld a, [hli]
	and a
	ret z
	ld b, a
	ld c, [hl]
	ld hl, wZhNextCoord
	ld a, [hli]
	ld h, [hl]
	ld l, a
	dec hl
	ld de, ZH_HALF_EMPTY << 8
	jr ZhPlaceColumn

ZhGoOn:
; out: z and hl a column back if the text at hl goes on from a half-empty one. Preserves bc.
	ld a, [wZhHalfChar]
	and a
	jr z, .no
	ld a, [wZhNextCoord]
	cp l
	ret nz
	ld a, [wZhNextCoord + 1]
	cp h
	ret nz
	dec hl
	ld a, [wZhHalfTile]
	cp [hl]
	ret z
	inc hl
.no
	or 1
	ret

ZhPlaceShared:
; Fill the half-empty column at hl with bc's first third.
	ld d, b
	ld e, c
	ld a, [wZhHalfChar]
	ld b, a
	ld a, [wZhHalfChar + 1]
	ld c, a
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

ZhNarrowTile::
; in: c, d = two digits, '/' or ' '
; out: a = a tile that shows both
	push bc
	push de
	ld b, ZH_LETTER
	ld e, 0
	xor a
	ld [wZhReuse], a
	call ZhGetTile
	pop de
	pop bc
	ret

ZhTileLetter::
; in: a = tile
; out: a = the letter it shows, or the tile again if it is a sign, whose tile is its character
	ld l, a
	ld e, a
	ld a, [wZhBank1]
	add HIGH(wZhPool0)
	ld h, a
	ldh a, [rWBK]
	ld d, a
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	ld a, [hl]
	cp ZH_LETTER
	jr nz, .sign
	inc h
	ld e, [hl]
.sign
	ld a, d
	ldh [rWBK], a
	ld a, e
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

	call ZhFindTile
	jr z, .done

	call ZhDraw
	ld a, ' '
	jr z, .done
	ld a, [wZhReuse]
	and a
	call z, ZhTakeTile
	jr c, .failed
	ld [wZhFresh], a
	ld l, a
	ld a, [wZhKey + 2]
	cp ZH_HALF_EMPTY
	jr nz, .now
	ld a, [wZhLateHalf]
	and a
	jr nz, .later
.now
	ld a, [wZhBank1]
	add HIGH(wZhPool0)
	ld h, a
	ld de, wZhKey
rept 4
	ld a, [de]
	inc de
	ld [hl], a
	inc h
endr
	ld a, h
	sub 4
	ld h, a
	call ZhIndexTile
	ld a, l
	call ZhWriteTile
.later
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

.failed
	ld hl, wZhPoolFail
	inc [hl]
	ld a, ' '
	jr .done

ZhFindTile:
; in: bc = the first half of wZhKey
; out: z and a = the tile that shows wZhKey, or nz
	ld a, [wZhBank1]
	inc a
	ld hl, wZhIndexed
	cp [hl]
	call nz, ZhMakeIndex
	ld hl, wZhKey
	ld a, [hli]
	swap a
	xor [hl]
	inc hl
	xor [hl]
	inc hl
	xor [hl]
	ld l, a
	ld h, HIGH(wZhIndex)
	ld a, [hl]
	and a
	jr z, .none
	cp ZH_SEVERAL
	jr z, .all
	ld l, a
	ld e, a ; past no end
	inc e
	ld a, [wZhBank1]
	add HIGH(wZhPool1)
	ld h, a
	ld a, [hli]
	cp c
	jr z, .check
	jr .none

.all
	ld a, [wZhBank1]
	add HIGH(wZhPool1)
	ld h, a
	ld l, ZH_POOL_START
	ld e, ZH_POOL_END
	call .Search
	ret z
	ld a, [wZhLowEnd]
	and a
	jr z, .none
	ld e, a
	ld a, [wZhLowStart]
	ld l, a
.Search:
; from l up to e. Most of the time of drawing goes here, so it looks at the end only every few tiles.
rept 8
	ld a, [hli]
	cp c
	jr z, .check
endr
.next
	ld a, l
	cp e
	jr c, .Search
.none
	or 1
	ret

.check
	push hl
	dec l
	ld a, l
	cp e
	jr nc, .different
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
	ret

.different
	pop hl
	jr .next

ZhHash:
; in: hl = a tile in wZhPool0
; out: a = the place in wZhIndex for what it shows, hl = the tile in wZhPool3
	ld a, [hl]
	swap a
	inc h
	xor [hl]
	inc h
	xor [hl]
	inc h
	xor [hl]
	ret

ZhIndexTile:
; Enter the tile hl in wZhPool0. Preserves bc and l.
	push bc
	ld b, h
	ld c, l
	call ZhHash
	ld d, HIGH(wZhIndex)
	ld e, a
	ld a, [de]
	and a
	jr z, .only
	cp ZH_SEVERAL
	jr z, .done
	cp l
	jr z, .done
	; is the one there still what it was?
	ld h, b
	ld l, a
	ld a, [hl]
	and a
	jr z, .only
	call ZhHash
	cp e
	jr nz, .only
	ld a, ZH_SEVERAL
	jr .put
.only
	ld a, c
.put
	ld [de], a
.done
	ld l, c
	pop bc
	ret

ZhMakeIndex:
; Preserves bc.
	push bc
	ld [hl], a
	ld hl, wZhIndex
	ld bc, $100
	xor a
	rst ByteFill
	ld a, [wZhBank1]
	add HIGH(wZhPool0)
	ld b, a
	ld l, ZH_POOL_START
	ld c, ZH_POOL_END
	call .Tiles
	ld a, [wZhLowEnd]
	and a
	jr z, .done
	ld c, a
	ld a, [wZhLowStart]
	ld l, a
	call .Tiles
.done
	pop bc
	ret

.Tiles:
	ld h, b
	ld a, [hl]
	and a
	jr z, .next
	call ZhIndexTile
.next
	inc l
	ld a, l
	cp c
	jr c, .Tiles
	ret

ZhTakeTile:
; Find a free tile, going round the pool so that a tile rests as long as it can before it changes.
; out: a = tile, or carry if there is none
	call .Find
	ret nc
	call ZhCollectHidden
	call .Find
	ret nc
	call ZhCollect
	call .Find
	ret nc
	call ZhForgetMessage
	ret nz
	call ZhCollect
.Find:
	ld a, [wZhPoolNext]
	ld l, a
	ld a, [wZhBank1]
	add HIGH(wZhPool0)
	ld h, a
	ld b, 0
.loop
	ld a, l
	cp ZH_POOL_END
	jr c, .not_past_end
	ld a, [wZhLowStart]
	ld l, a
.not_past_end
	bit 7, l
	jr nz, .high
	ld a, [wZhLowEnd]
	cp l
	jr z, .to_high
	jr nc, .in_range
.to_high
	ld l, ZH_POOL_START
.high
	ld a, [wZhHighStart]
	cp l
	jr c, .in_range
	jr z, .in_range
	ld l, a
.in_range
	ld a, l
	cp ':'
	jr z, .next
	ld a, [hl]
	and a
	jr z, .found
.next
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

ZhForgetMessage:
; The text on the screen can need the tiles of the message in the battle's copy of the screen.
; out: nz and carry if there is no copy
	ld a, [wZhBank1]
	and a
	jr nz, .none
	ld a, BANK(wBattleMode)
	ldh [rWBK], a
	ld a, [wBattleMode]
	and a
	jr z, .no_battle
	ld a, BANK(wTempTileMap)
	ldh [rWBK], a
	hlcoord 1, 13, wTempTileMap
	lb bc, 4, SCREEN_WIDTH - 2
	call ClearBox
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	xor a
	ret

.no_battle
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
.none
	or 1
	scf
	ret

ZhFreeTiles::
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	call ZhCollectHidden
	pop af
	ldh [rWBK], a
	ret

ZhReserveShown::
; Free what is not shown, and take what is from others, such as icons, so that no text is drawn over it.
; Text then begins at tile b.
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	ld a, b
	ld [wZhPoolNext], a
	call ZhCollectHidden
	ld a, [wZhBank1]
	and a
	ld bc, wZhScreenMark + $80
	ld hl, wZhScreenPool + $80
	jr nz, .loop
	ld bc, wZhMark
	ld hl, wZhPool0 + $80
.loop
	ld a, [bc]
	and a
	jr z, .next
	ld a, [hl]
	and a
	jr nz, .next
	ld [hl], ZH_HUD_TAKEN
.next
	inc c
	inc l
	jr nz, .loop
	pop af
	ldh [rWBK], a
	ret

ZhCollectHidden:
; The next screen may be drawn while the last is still there: only what is on neither is free.
	ld a, TRUE
	ld [wZhKeepShown], a
	call ZhCollect
	xor a
	ld [wZhKeepShown], a
	ret

ZhMarkShown:
; Mark the tiles that the LCD shows now, in wZhMark or, for bank 1's text, in wZhScreenMark.
	ld a, [wZhKeepShown]
	and a
	ret z
	ldh a, [rLCDC]
	bit B_LCDC_ENABLE, a
	ret z
	ldh a, [hSCX]
	call .Cells
	ld e, a
	ldh a, [hSCY]
	call .Cells
	ld d, a
	ldh a, [rLCDC]
	bit B_LCDC_BG_MAP, a
	jr z, .got_map
	set 5, d
.got_map
	lb bc, SCREEN_HEIGHT + 1, SCREEN_WIDTH + 1
	call .Area

	ldh a, [rLCDC]
	bit B_LCDC_WINDOW, a
	ret z
	ld de, 0
	bit B_LCDC_WIN_MAP, a
	jr z, .got_window_map
	set 5, d
.got_window_map
	ldh a, [hWX]
	cp SCREEN_WIDTH_PX + 7
	ret nc
	ldh a, [hWY]
	cpl
	add SCREEN_HEIGHT_PX + 7 + 1
	ret nc
	call .Cells
	ret z
	ld b, a
	ld c, SCREEN_WIDTH
.Area:
; b rows of c cells from row d and column e on, both going round; bit 5 of d: in the second map
	push bc
	push de
	ld a, d
	rrca
	rrca
	rrca
	ld h, a
	and -TILEMAP_WIDTH
	or e
	ld l, a
	ld a, h
	and %111
	or HIGH(vBGMap0)
	ld h, a
	call .Row
	pop de
	ld a, d
	inc a
	xor d
	and TILEMAP_HEIGHT - 1
	xor d
	ld d, a
	pop bc
	dec b
	jr nz, .Area
	ret

.Cells:
	rrca
	rrca
	rrca
	and TILEMAP_WIDTH - 1
	ret

.Row:
; Mark the c cells from hl on.
	ld a, l
	and 7
	ld b, a
	push bc
	xor l
	ld l, a ; whole eights, which end where the row goes round
	ld a, b
	add c
	add 7
	rrca
	rrca
	rrca
	and $1f
	ld b, a ; how many
	push bc
	push hl
	ld c, 0
	ld de, wZhCells
	call .Read
	pop hl
	pop bc
	ld c, 1
	ld de, wZhCells + ZH_CELLS
	call .Read
	pop bc
	ld de, wZhCells
	ld a, b
	add e
	ld e, a
	adc d
	sub e
	ld d, a
	ld a, [wZhBank1]
	and a
	ld b, a ; 0: mark bank 0's tiles
	jr z, .cell
	ld b, BG_BANK1
.cell
	ld hl, ZH_CELLS
	add hl, de
	ld a, [hl]
	and BG_BANK1
	cp b
	ld a, [de]
	jr nz, .next
	ld l, a
	inc b
	dec b
	ld h, HIGH(wZhScreenMark)
	jr nz, .got_mark
	sub $80
	jr c, .next
	ld l, a
	ld h, HIGH(wZhMark)
.got_mark
	ld [hl], h ; not 0
.next
	inc de
	dec c
	jr nz, .cell
	ret

.Read:
; Copy b times eight cells from hl on, in a row that goes round, from VRAM bank c to de.
	call ZhAvoidLine
	ldh a, [rVBK]
	push af
.sync
	ei
	nop
	di
	ldh a, [rSTAT]
	cpl
	and %11
	jr nz, .sync ; not mode 3
	ld a, c
	ldh [rVBK], a
.wait
	ldh a, [rSTAT]
	and %11
	jr nz, .wait
rept 8 ; there is time for these when mode 0 has just begun
	ld a, [hli]
	ld [de], a
	inc de
endr
	pop af
	ldh [rVBK], a
	ei
	ld a, l
	and TILEMAP_WIDTH - 1
	jr nz, .same_row
	dec hl
	ld a, l
	and -TILEMAP_WIDTH
	ld l, a
.same_row
	dec b
	jr nz, .Read
	ret

ZhHideBank1Text::
; Take the text in bank 1's tiles off the screen, before others are loaded there.
	ld hl, vBGMap0
	ldh a, [rLCDC]
	bit B_LCDC_BG_MAP, a
	jr z, .got_map
	ld hl, vBGMap1
.got_map
	ld bc, TILEMAP_AREA
.loop
	call ZhAvoidLine
	di
	ld a, 1
	ldh [rVBK], a
.wait
	ldh a, [rSTAT]
	and %10
	jr nz, .wait
	bit B_BG_BANK1, [hl]
	ldh [rVBK], a ; 0
	jr z, .next
	bit 7, [hl]
	jr z, .next
	ld [hl], ' '
	inc a
	ldh [rVBK], a
	res B_BG_BANK1, [hl]
	dec a
	ldh [rVBK], a
.next
	ei
	inc hl
	dec bc
	ld a, b
	or c
	jr nz, .loop
	ret

	assert HIGH(wLCDBillsPC1) <= HIGH(wLCDBillsPC3) && HIGH(wLCDPokedex) < HIGH(wLCDBillsPC1)
	assert LOW(wLCDPokedex) != LOW(wLCDBillsPC2) && LOW(wLCDPokedex) != LOW(wLCDBillsPC3)
ZhAvoidLine:
; The Pokédex and the PC change palettes and scrolling at certain lines, which must not wait for this.
	push hl
.check
	ldh a, [hLCDInterruptFunctionTargetHi]
	cp HIGH(wLCDBillsPC1)
	jr nc, .busy_line
	ld a, [wZhSummary]
	cp ZH_SCREEN_POKEDEX
	jr nz, .free
.busy_line
	ldh a, [rLYC]
	ld l, a
	ldh a, [rLY]
	sub l
	inc a
	cp 2 ; the line before, and the line itself
	jr c, .wait
	; The PC goes on in the two lines after that one. Look at this last: the line may have come just now.
	ldh a, [hLCDInterruptFunctionTargetLo]
	cp LOW(wLCDBillsPC2)
	jr z, .wait
	cp LOW(wLCDBillsPC3)
	jr nz, .free
.wait
	ldh a, [rLCDC]
	add a
	jr c, .check
.free
	pop hl
	ret

ZhCollect:
; Free the pool tiles that neither the screen nor anything it will be restored from shows.
	xor a
	ld [wZhIndexed], a
	ld a, [wZhBank1]
	and a
	jmp nz, .bank_1
	ld hl, wZhMark
	ld bc, $80
	xor a
	rst ByteFill
	ld de, wAttrmap
	ld hl, wTilemap
	ld bc, SCREEN_AREA
	call .MarkBank0
	call ZhMarkShown

	ld a, [wZhSummary]
	cp ZH_SCREEN_POKEDEX
	jmp nc, .swept_bank_0
	and a
	jmp nz, .summary

	; Windows covered by others, from the pointer (which moves down) to the bottom. See _PushWindow: going up, each is
	; the pointer before it, the attributes, as many tiles, and 16 bytes of header.
	ld hl, wWindowStackPointer
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, BANK(wWindowStack)
	ldh [rWBK], a
.next_window
	ld a, l
	sub LOW(wWindowStackBottom)
	ld a, h
	sbc HIGH(wWindowStackBottom)
	jr nc, .no_windows
	ld a, h
	cp HIGH(wWindowStack)
	jr c, .no_windows ; not set up yet
	inc hl
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	ld a, e
	sub l
	ld c, a
	ld a, d
	sbc h
	ld b, a
	jr c, .no_windows
	ld a, c
	sub 15
	ld c, a
	jr nc, .no_borrow
	dec b
.no_borrow
	srl b
	rr c
	push de
	ld d, h
	ld e, l
	add hl, bc
	ld a, b
	or c
	call nz, .MarkBank0
	pop hl
	jr .next_window
.no_windows

	; Battles keep a copy of the screen. Elsewhere something else is there.
	ld a, BANK(wBattleMode)
	ldh [rWBK], a
	ld a, [wBattleMode]
	and a
	jr z, .no_copy
	ld a, BANK(wTempTileMap)
	ldh [rWBK], a
	ld hl, wTempTileMap
	ld de, wAttrmap ; for the names, which have bank 1's tiles
	ld bc, SCREEN_AREA
	call .MarkBank0
.no_copy
	ld a, BANK(wZhPool0)
	ldh [rWBK], a

.swept_bank_0
	ld de, wZhPool0 + $80
	ld hl, wZhMark
	; fallthrough
.sweep
	ld a, [hli]
	and a
	jr nz, .used
	ld [de], a
.used
	inc e
	jr nz, .sweep
	ret

.bank_1
	ld hl, wZhScreenMark
	ld bc, $100
	xor a
	rst ByteFill
	; the screen's tiles from bank 1
	ld de, wTilemap
	ld hl, wAttrmap
	lb bc, HIGH(SCREEN_AREA) + 1, LOW(SCREEN_AREA)
.screen_loop
	bit B_BG_BANK1, [hl]
	inc hl
	ld a, [de]
	inc de
	jr z, .not_text
	push hl
	ld h, HIGH(wZhScreenMark)
	ld l, a
	ld [hl], h ; not 0
	pop hl
.not_text
	dec c
	jr nz, .screen_loop
	dec b
	jr nz, .screen_loop
	call ZhMarkShown
	; and the windows opened since
	ld hl, wWindowStackPointer
	ld a, [hli]
	ld d, [hl]
	ld e, a
	inc de
	ld hl, wZhWindows
	ld a, [hli]
	sub e
	ld c, a
	ld a, [hl]
	sbc d
	ld b, a
	inc bc
	or c
	jr z, .swept_windows
	bit 7, b
	jr nz, .swept_windows
	ld h, HIGH(wZhScreenMark)
	inc c
	inc b
	jr .next_in_window
.window_loop
	ld a, BANK(wWindowStack)
	ldh [rWBK], a
	ld a, [de]
	inc de
	ld l, a
	ld a, BANK(wZhScreenMark)
	ldh [rWBK], a
	ld [hl], h
.next_in_window
	dec c
	jr nz, .window_loop
	dec b
	jr nz, .window_loop
.swept_windows
	ld de, wZhScreenPool
	ld hl, wZhScreenMark
	ld a, [wZhSummary]
	and a
	jr z, .sweep
	ld e, $80 ; the lower half has what ZhSetPoolAside put there
	ld l, e
	jr .sweep

.MarkBank0:
; Mark the bc tiles from hl on whose attributes, from de on, say bank 0.
	dec bc
	inc b
	inc c
.bank_0_loop
	ld a, [de]
	inc de
	and BG_BANK1
	ld a, [hli]
	jr nz, .next_bank_0
	sub $80
	jr c, .next_bank_0
	push hl
	ld h, HIGH(wZhMark)
	ld l, a
	ld [hl], h ; not 0
	pop hl
.next_bank_0
	dec c
	jr nz, .bank_0_loop
	dec b
	jr nz, .bank_0_loop
	ret

.summary
	ld de, wSummaryScreenWindowBuffer + TILEMAP_WIDTH / 2
	ld hl, wSummaryScreenWindowBuffer
	ld a, 10
.summary_row
	push af
	ld bc, TILEMAP_WIDTH / 2
	call .MarkBank0
	ld bc, TILEMAP_WIDTH / 2
	add hl, bc
	ld d, h
	ld e, l
	ld a, e
	add c
	ld e, a
	adc d
	sub e
	ld d, a
	pop af
	dec a
	jr nz, .summary_row
	jmp .swept_bank_0

ZhEnterBank1::
; From here on boxes and text use bank 1's tiles, for screens with more text than the usual tiles can show.
; Boxes drawn with Textbox get the bank's attribute; set it by hand elsewhere, before any text is drawn.
; in: b, c = the first tile below $80 that is free there and the end; d = the first free one from $80 on
	ld hl, wZhLowStart
	ld a, [wZhBank1]
	and a
	jr z, .enter
	; Drawn anew while its text is on the screen: the same text goes into the same tiles.
	ld a, [hli]
	cp b
	jr nz, .enter
	ld a, [hli]
	cp c
	jr nz, .enter
	ld a, [hl]
	cp d
	jr z, .windows
.enter
	xor a
	ld [wZhBank1], a
	ld hl, wZhLowStart
	ld a, b
	ld [hli], a
	ld a, c
	ld [hli], a
	ld [hl], d
.windows
	ld hl, wWindowStackPointer
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld [wZhWindows], a
	ld a, h
	ld [wZhWindows + 1], a
	ld a, [wZhBank1]
	and a
	jr nz, .load
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhScreenPool)
	ldh [rWBK], a
	ld hl, wZhScreenPool
	ld bc, $100
	xor a
	rst ByteFill
	pop af
	ldh [rWBK], a
	ld a, HIGH(wZhScreenPool) - HIGH(wZhPool0)
	ld [wZhBank1], a
.load
	call LoadFrame
	jmp LoadStandardFont

ZhBank1Area::
; Give b rows of c cells at hl (in wAttrmap) the bank's attribute.
	ld de, SCREEN_WIDTH
.row
	push hl
	push bc
.cell
	set B_BG_BANK1, [hl]
	inc hl
	dec c
	jr nz, .cell
	pop bc
	pop hl
	add hl, de
	dec b
	jr nz, .row
	ret

ZhLeaveBank1::
	ld hl, wZhBank1
	xor a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	; the font may have changed
	; fallthrough

ZhRedrawPool::
; Put the tiles in use back into VRAM after something else was there.
	ldh a, [hRequestOpaque1bpp]
	ld [wZhOpaque], a
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	xor a
	ld [wZhGlyphs], a ; the font may be another
	ld [wZhGlyphs + 26], a
	call ZhCollectHidden
	ld l, 0
.loop
	ld a, [wZhBank1]
	add HIGH(wZhPool0)
	ld h, a
	ld a, [hl]
	and a
	jr z, .next
	cp ZH_HUD_TAKEN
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
	jr nz, .loop
	pop af
	ldh [rWBK], a
	ret

ZhSetPoolAside::
; Note what bank 0's tiles show, for ZhBringPoolBack, and take them all as free.
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	ld hl, wZhPool0 + $80
	ld de, wZhScreenPool
	call ZhCopyPool
	ld hl, wZhPool0
	ld bc, $100
	xor a
	rst ByteFill
	pop af
	ldh [rWBK], a
	ret

ZhBringPoolBack::
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPool0)
	ldh [rWBK], a
	ld hl, wZhScreenPool
	ld de, wZhPool0 + $80
	call ZhCopyPool
	pop af
	ldh [rWBK], a
	jmp ZhRedrawPool

ZhCopyPool:
	xor a
	ld [wZhIndexed], a
	ld a, 4
.plane
	push af
	ld bc, $80
	rst CopyBytes
	; on to the same half of the next plane
	ld bc, $80
	add hl, bc
	ld a, e
	add c
	ld e, a
	adc d
	sub e
	ld d, a
	pop af
	dec a
	jr nz, .plane
	ret

ZhDraw:
; Draw what wZhKey describes into wZhTile.
; out: z if it is empty
	ld hl, wZhKey
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	ld a, [hli]
	ld d, a
	ld e, [hl]
	and a
	jr nz, .two
	ld a, b
	cp ZH_LETTER
	jr z, .letter
	jr .character

.two
	; a digit, or what a character's code begins with?
	cp ' '
	jr c, .character
	inc a ; ZH_HALF_EMPTY?
	jr nz, .narrow
.character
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
	ld de, wZhTile
	call ZhCopyLetter
	jr .finish

.narrow
	push de
	call .Digit
.left_digit_loop
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .left_digit_loop
	pop bc
	ld c, b
	call .Digit
.right_digit_loop
	ld a, [hli]
	swap a
	ld c, a
	ld a, [de]
	or c
	ld [de], a
	inc de
	dec b
	jr nz, .right_digit_loop
.finish
	ld hl, wZhTile
	xor a
rept TILE_1BPP_SIZE
	or [hl]
	inc hl
endr
	and a
	ret

.Digit:
; in: c = digit, '/' or ' '
; out: hl = its rows, b = how many, de = wZhTile
	ld a, c
	sub '0'
	jr nc, .got_digit
	cp '/' - '0'
	ld a, 10
	jr z, .got_digit
	inc a
.got_digit
	add a
	add a
	add a
	add LOW(.Digits)
	ld l, a
	adc HIGH(.Digits)
	sub l
	ld h, a
	ld de, wZhTile
	ld b, TILE_1BPP_SIZE
	ret

.Digits:
; three pixels wide
	db $e0, $a0, $a0, $a0, $a0, $a0, $e0, $00 ; 0
	db $40, $c0, $40, $40, $40, $40, $e0, $00 ; 1
	db $e0, $20, $20, $e0, $80, $80, $e0, $00 ; 2
	db $e0, $20, $20, $e0, $20, $20, $e0, $00 ; 3
	db $a0, $a0, $a0, $e0, $20, $20, $20, $00 ; 4
	db $e0, $80, $80, $e0, $20, $20, $e0, $00 ; 5
	db $e0, $80, $80, $e0, $a0, $a0, $e0, $00 ; 6
	db $e0, $20, $20, $40, $40, $40, $40, $00 ; 7
	db $e0, $a0, $a0, $e0, $a0, $a0, $e0, $00 ; 8
	db $e0, $a0, $a0, $e0, $20, $20, $e0, $00 ; 9
	db $20, $20, $40, $40, $40, $80, $80, $00 ; /
	db $00, $00, $00, $00, $00, $00, $00, $00 ; space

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

ZhAbilityCharacter::
; Draw a character into wAbilityTiles (in the current WRAM bank), white on black.
; in: hl = character, b = its left edge in pixels, c = 0 to blacken what is there instead
	ld a, b
	ld [wZhKey], a
	ld a, c
	ld [wZhKey + 1], a
	ld b, h
	ld c, l
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhGlyphs)
	ldh [rWBK], a
	call ZhGlyphRows
	ld de, wZhMark ; free outside of ZhCollect
	ld b, 24
.copy
	ld a, [hli]
	ld [de], a
	inc de
	dec b
	jr nz, .copy
	pop af
	ldh [rWBK], a

	ld de, wZhMark
	ld a, 2 ; the first pixel row
.row
	ld [wZhKey + 2], a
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
	ld hl, wAbilityTiles
	ld a, [wZhKey + 2]
	bit 3, a
	jr z, .upper
	ld hl, wAbilityTiles + 11 tiles
.upper
	and 7
	add a
	ld e, a
	ld a, [wZhKey]
	and $f8
	add a
	add e
	add l
	ld l, a
	adc h
	sub l
	ld h, a
	ld a, b
	call .Put
	ld a, c
	call .Put
	ld a, d
	call .Put
	pop de
	ld a, [wZhKey + 2]
	inc a
	cp 2 + 12
	jr nz, .row
	ret

.Put:
	ld e, a
	ld a, [wZhKey + 1]
	and a
	ld a, e
	jr z, .black
	cpl
	ld e, a
	and [hl]
	ld [hli], a
	ld a, e
	and [hl]
	jr .put
.black
	or [hl]
	ld [hli], a
	ld a, e
	or [hl]
.put
	ld [hli], a
	push bc
	ld bc, TILE_SIZE - 2
	add hl, bc
	pop bc
	ret

ZhGlyphRows::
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
	ld a, 0 ; no-optimize a = 0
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
	cp ZH_LETTER
	jr z, .letter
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
.read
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

.letter
; Its 8 rows of 8 pixels, below 4 empty ones.
	xor a
	ld b, 4 * 2
.blank
	ld [de], a
	inc de
	dec b
	jr nz, .blank
	push de
	ld hl, TILE_1BPP_SIZE
	add hl, de
	push hl
	ld d, h
	ld e, l
	call ZhCopyLetter
	pop hl
	pop de
	ld b, TILE_1BPP_SIZE
.widen
	ld a, [hli]
	ld [de], a
	inc de
	swap a
	and $f0
	ld [de], a
	inc de
	dec b
	jr nz, .widen
	jr .read

ZhCopyLetter:
; Copy the tile of the letter c from the font to de.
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
	ld bc, TILE_1BPP_SIZE
	ld a, BANK(FontTiles)
	jmp FarCopyBytes

ZhWriteTile::
; Copy wZhTile to tile a, between the lines the LCD is reading.
	ld h, HIGH(vTiles0)
	bit 7, a
	jr nz, .got_block
	ld h, HIGH(vTiles2)
.got_block
	swap a
	ld l, a
	and $0f
	or h
	ld h, a
	ld a, l
	and $f0
	ld l, a
	ldh a, [rVBK]
	push af
	ld a, [wZhOpaque]
	and a
	ld c, 0
	jr z, .got_plane
	dec c
.got_plane
	ld de, wZhTile
.loop
	call ZhAvoidLine
	; VBlank copies the screen to whichever bank it finds, so it must not find this one
	di
	ld a, [wZhBank1]
	and a
	jr z, .got_bank
	ld a, 1
.got_bank
	ldh [rVBK], a
.wait
	ldh a, [rSTAT]
	and %10 ; modes 2 and 3; mode 2 starting now leaves time enough
	jr nz, .wait
rept 2
	ld a, [de]
	inc de
	ld b, a
	or c
	ld [hli], a
	ld a, b
	ld [hli], a
endr
	pop af
	ldh [rVBK], a
	ei
	push af
	ld a, e
	cp LOW(wZhTile + TILE_1BPP_SIZE)
	jr nz, .loop
	pop af
	ret
