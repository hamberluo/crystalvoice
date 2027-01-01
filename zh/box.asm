; The name of a box in the storage system, in the section of zh/sign.asm.
; The bar has 13 rows of pixels between its lines, but only one row of whole tiles: a Chinese name has tiles of its own,
; with the lines in them.

DEF ZH_BOX_COLUMNS EQU 9
DEF ZH_BOX_TILES EQU $50 ; in vTiles5
DEF ZH_BOX_STRIP EQUS "(ZH_SIGN_STRIP + 2 * ZH_SIGN_WIDTH tiles)" ; column by column

ZhPlaceBoxName::
; in: wStringBuffer1 = the name
; out: carry if it has a Chinese one, which is on the bar now. If not, the bar is empty.
	ld de, wStringBuffer1
	farcall ZhFindName
	jr c, .chinese
	hlcoord 9, 4
	lb de, $32, 1 ; as in UseBillsPC
	ld c, 0
	call .PlaceRow
	hlcoord 9, 5
	lb de, ' ', 7
	call .PlaceRow
	hlcoord 9, 6
	lb de, $3f, 1
	call .PlaceRow
	and a
	ret

.chinese
	ldh a, [rWBK]
	push af
	ld hl, wZhName
	ld b, ZH_BOX_COLUMNS * TILE_WIDTH
	call ZhDrawName
	ld hl, ZH_SIGN_STRIP
	ld de, ZH_BOX_STRIP
	ld b, ZH_BOX_COLUMNS
.column
	push bc
	push hl
	ld hl, .Above
	ld bc, .Below - .Above
	rst CopyBytes
	pop hl
	push hl
	inc hl
	inc hl
	ld b, 7
	call .CopyRows
	pop hl
	push hl
	ld bc, ZH_SIGN_WIDTH tiles
	add hl, bc
	ld b, 6
	call .CopyRows
	ld hl, .Below
	ld bc, .End - .Below
	rst CopyBytes
	pop hl
	ld bc, 1 tiles
	add hl, bc
	pop bc
	dec b
	jr nz, .column

	ldh a, [rVBK]
	push af
	ld a, 1
	ldh [rVBK], a
	ld de, ZH_BOX_STRIP
	ld hl, vTiles5 tile ZH_BOX_TILES
	ld c, 3 * ZH_BOX_COLUMNS
	call Request2bppInWRA6
	pop af
	ldh [rVBK], a
	pop af
	ldh [rWBK], a

	hlcoord 9, 4
	lb de, ZH_BOX_TILES, 1 | OAM_BANK1
	ld c, 3
	call .PlaceRow
	hlcoord 9, 5
	ld d, ZH_BOX_TILES + 1
	call .PlaceRow
	hlcoord 9, 6
	ld d, ZH_BOX_TILES + 2
	call .PlaceRow
	scf
	ret

.PlaceRow:
; in: d = the first tile, c = the step to the next one, e = attribute
	ld b, ZH_BOX_COLUMNS
.place_loop
	ld [hl], d
	push hl
	push bc
	ld bc, wAttrmap - wTilemap
	add hl, bc
	ld [hl], e
	pop bc
	pop hl
	inc hl
	ld a, d
	add c
	ld d, a
	dec b
	jr nz, .place_loop
	ret

.CopyRows:
; b rows of the strip, in the colors of the lines: color 1 on color 3, not 3 on 1
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hli]
	cpl
	ld [de], a
	inc de
	dec b
	jr nz, .CopyRows
	ret

.Above:
	dw `00000000, `00000000, `11111111, `22222222, `22222222
.Below:
	dw `22222222, `22222222, `11111111, `22222222, `22222222, `33333333
.End:
