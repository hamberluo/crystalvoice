; The summary screen's text. The right side goes through the window and shows bank 0's tiles; the last two lines at the
; bottom, for descriptions, show bank 1's. Three lines fit there because SCY skips the empty rows above two of them.

DEF ZH_SUMMARY_ROW EQU 18 ; the first row of the map below what wTilemap has

ZhSummary_Init:
	lb bc, 0, 0
	ld d, 'A'
	farcall ZhEnterBank1
	xor a
	ld [wZhBank1], a
	farcall ZhSetPoolAside
	ld a, 1
	ld [wZhSummary], a
	call SummaryScreen_LoadTextboxSpaceGFX
	ld a, BG_BANK1
	call ZhSummary_SendRowAttributes
	; fallthrough

ZhSummary_ClearBottom:
	ld hl, wZhSummaryRow
	ld bc, SCREEN_WIDTH
	ld a, ' '
	rst ByteFill
	hlcoord 0, 13
	lb bc, 5, 20
	jmp ClearBox

ZhSummary_BlankBottom:
; The old text's tiles are about to change.
	call ZhSummary_ClearBottom
	; fallthrough

ZhSummary_Send:
	call ZhSummary_SendRow
	farjp HDMATransferTileMapToWRAMBank3

ZhSummary_SendRow:
	xor a
	ldh [rVBK], a
ZhSummary_SendRowToBank:
	ld hl, wZhSummaryRow
	debgcoord 0, ZH_SUMMARY_ROW
	ld c, SCREEN_WIDTH
.loop
	di
.wait
	ldh a, [rSTAT]
	and %10
	jr nz, .wait
	ld a, [hli]
	ld [de], a
	ei
	inc e
	dec c
	jr nz, .loop
	xor a
	ldh [rVBK], a
	ret

ZhSummary_SendRowAttributes:
; a for the whole row
	ld hl, wZhSummaryRow
	ld bc, SCREEN_WIDTH
	rst ByteFill
	ld a, 1
	ldh [rVBK], a
	jr ZhSummary_SendRowToBank

ZhSummary_Exit:
; Animations in battle show the row below the screen.
	call ZhSummary_ClearBottom
	call ZhSummary_SendRow
	xor a
	ld [wZhSummary], a
	call ZhSummary_SendRowAttributes
	farjp ZhBringPoolBack

ZhSummary_HasDescription:
; c if the page has one. Preserves hl.
	ld a, [wSummaryScreenFlags]
	and SUMMARY_FLAGS_PAGE_MASK
	assert SUMMARY_BLUE_PAGE + 1 == SUMMARY_GREEN_PAGE
	sub SUMMARY_BLUE_PAGE
	cp 2
	ret

ZhSummary_EndLongAnim:
; The text of the page to come needs the tiles of the animation.
	ld hl, wZhSummary
	ld a, [hl]
	cp 2
	ret nz
	call ZhSummary_HasDescription
	ret nc
	ld [hl], 1
	ld hl, wSummaryScreenFlags
	bit SUMMARY_FLAGS_DO_ANIM_F, [hl]
	ret z
	res SUMMARY_FLAGS_DO_ANIM_F, [hl]
	farjp StopFrontpicAnim

ZhSummary_BlankPage:
; Take the old page off the screen before its tiles change.
	call ZhSummary_EndLongAnim
	ldh a, [rLCDC]
	res B_LCDC_WINDOW, a
	ldh [rLCDC], a
	ldh a, [rIE]
	res B_IE_STAT, a
	ldh [rIE], a
	ld a, 255
	ldh [rLYC], a
	ld hl, wShadowOAMSprite04
	ld bc, wShadowOAMSprite36 - wShadowOAMSprite04
	xor a
	rst ByteFill
	call ZhSummary_BlankBottom
	; which bank the lower lines are from
	ld a, [wTempMonIsEgg]
	bit MON_IS_EGG_F, a
	ld b, 0
	jr nz, .got_bank
	call ZhSummary_HasDescription
	jr nc, .got_bank
	ld b, BG_BANK1
.got_bank
	ld a, b
	hlcoord 0, 15, wAttrmap
	ld bc, 3 * SCREEN_WIDTH
	rst ByteFill
	farjp HDMATransferAttrMapToWRAMBank3

ZhSummary_StartDescription:
; Printers of descriptions write to the speech box, rows 13 to 16.
	hlcoord 0, 13, wAttrmap
	ld bc, 4 * SCREEN_WIDTH
	ld a, BG_BANK1
	rst ByteFill
	ld a, HIGH(wZhScreenPool) - HIGH(wZhPool0)
	ld [wZhBank1], a
	ret

ZhSummary_EndDescription:
; Move it two rows down, to make room for a line above.
	xor a
	ld [wZhBank1], a
	hlcoord 0, 16
	ld de, wZhSummaryRow
	call .Row
	hlcoord 0, 15
	decoord 0, 17
	call .Row
	hlcoord 0, 14
	decoord 0, 16
	call .Row
	hlcoord 0, 13
	decoord 0, 15
	call .Row
	hlcoord 0, 13
	ld bc, 2 * SCREEN_WIDTH
	ld a, ' '
	rst ByteFill
	hlcoord 0, 13, wAttrmap
	ld bc, 2 * SCREEN_WIDTH
	xor a
	rst ByteFill
	ret

.Row:
	ld bc, SCREEN_WIDTH
	rst CopyBytes
	ret

ZhSummary_Stats:
	hlbgcoord 0, 3, wSummaryScreenWindowBuffer
	ld de, .Upper
	rst PlaceString
	hlbgcoord 0, 6, wSummaryScreenWindowBuffer
	ld de, .Lower
	rst PlaceString
	ld de, wTempMonAttack
	hlbgcoord 0, 4, wSummaryScreenWindowBuffer
	call .Number
	ld de, wTempMonDefense
	hlbgcoord 4, 4, wSummaryScreenWindowBuffer
	call .Number
	ld de, wTempMonSpeed
	hlbgcoord 8, 4, wSummaryScreenWindowBuffer
	call .Number
	ld de, wTempMonSpAtk
	hlbgcoord 0, 7, wSummaryScreenWindowBuffer
	call .Number
	ld de, wTempMonSpDef
	hlbgcoord 4, 7, wSummaryScreenWindowBuffer
.Number:
	lb bc, 2, 3
	jmp PrintNum

.Upper:
	db "Atk Def Spe@"

.Lower:
	db "SpA SpD@"

ZhSummary_HyperTraining:
	ld a, [wTempMonHyperTraining]
	ld b, a
	ld de, .Marks
.loop
	ld a, [de]
	inc de
	ld l, a
	ld a, [de]
	inc de
	ld h, a
	or l
	ret z
	sla b
	jr nc, .loop
	ld [hl], SUMMARY_TILE_HYPER_TRAINING
	jr .loop

MACRO zh_summary_mark
	dw wSummaryScreenWindowBuffer + (\2) * TILEMAP_WIDTH + (\1)
ENDM

.Marks: ; in the order of the bits, from the highest
	zh_summary_mark 11, 0 ; HP
	zh_summary_mark 3, 4 ; Attack
	zh_summary_mark 7, 4 ; Defense
	zh_summary_mark 11, 4 ; Speed
	zh_summary_mark 3, 7 ; Sp.Atk
	zh_summary_mark 7, 7 ; Sp.Def
	dw 0

ZhSummary_Moves:
; Names on the left, PP below the type on the right.
	hlbgcoord 4, 1, wSummaryScreenWindowBuffer
	ld a, TILEMAP_WIDTH * 2
	ld [wListMovesLineSpacing], a
	ld a, [wSummaryScreenMoveCount]
	dec a
	ld [wNumMoves], a
	farcall ListMovePP
	hlbgcoord 4, 1, wSummaryScreenWindowBuffer
	ld de, wTempMonMoves
	ld c, NUM_MOVES
.move
	; no room for "PP"
	push hl
	ld a, ' '
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld a, [de]
	inc de
	cp BONEMERANG ; the only name with five characters
	jr nz, .fits
	push de
	ld d, h
	ld e, l
	inc de
	inc de
	inc de
	ld a, [hl]
	ld [de], a
	ld a, ' '
	ld [hli], a
	inc de
	ld a, [hl]
	ld [de], a
	ld a, ' '
	ld [hli], a
	ld [hl], a
	pop de
.fits
	pop hl
	ld a, l
	add TILEMAP_WIDTH * 2
	ld l, a
	adc h
	sub l
	ld h, a
	dec c
	jr nz, .move
	ld hl, wTextboxFlags
	set USE_BG_MAP_WIDTH_F, [hl]
	hlbgcoord 0, 1, wSummaryScreenWindowBuffer
	farcall ListMoves
	ld hl, wTextboxFlags
	res USE_BG_MAP_WIDTH_F, [hl]
	ret
