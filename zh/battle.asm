; In battle the two names use tiles of their own in bank 1, so that the pool is left to the text below: with two long
; names and two full lines it would run out. They are the last of those the font has in bank 0; the foe's animation has
; the ones before them, see ZH_BATTLE_FRAMES.

DEF ZH_HUD_TAKEN EQU $7f ; no character's first byte

SECTION "Zh Battle", ROMX

ZhBeginHudName::
; Until ZhEndHudName, text goes into the tiles from b on. Preserves bc, de and hl.
	push hl
	push bc
	ld hl, wZhLowStart
	xor a
	ld [wZhHalfChar], a ; ZhEndHudName would draw the rest of another text
	ld [hli], a
	assert wZhLowStart + 1 == wZhLowEnd
	ld [hli], a
	assert wZhLowEnd + 1 == wZhHighStart
	ld [hl], 'A'
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhScreenPool)
	ldh [rWBK], a
	ld a, [wZhPoolNext]
	ld [wZhHudNext], a
	ld a, b
	ld [wZhPoolNext], a
	; Whatever used these tiles since has left no trace here, so nothing counts as drawn already.
	push bc
	ld hl, wZhScreenPool
	ld bc, $100
	ld a, ZH_HUD_TAKEN
	rst ByteFill
	pop bc
	ld h, HIGH(wZhScreenPool)
	ld l, b
	xor a
	ld c, ZH_HUD_PLAYER - ZH_HUD_ENEMY
.free
	ld [hli], a
	dec c
	jr nz, .free
	pop af
	ldh [rWBK], a
	ld a, HIGH(wZhScreenPool) - HIGH(wZhPool0)
	ld [wZhBank1], a
	; The same name is often on the screen in these tiles: no half of a character may go missing while it is drawn again.
	ld a, TRUE
	ld [wZhLateHalf], a
	pop bc
	pop hl
	ret

ZhNameColumns::
; out: c = how many columns the name de takes, carry if it is a Chinese one
	farcall ZhFindName
	push hl
	push af
	ld h, d
	ld l, e
	jr nc, .got_name
	ld hl, wZhName
.got_name
	ld c, -1
.length
	ld a, [hli]
	inc c
	cp '@'
	jr nz, .length
	pop af
	pop hl
	ret nc
	; c bytes are half as many characters, three columns for two of them
	srl c
	ld a, c
	inc a
	srl a
	add c
	ld c, a
	scf
	ret

ZhEndHudName::
; Preserves bc, de and hl.
	push hl
	push de
	push bc
	farcall ZhDrawLastHalf
	pop bc
	pop de
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhPoolNext)
	ldh [rWBK], a
	ld a, [wZhHudNext]
	ld [wZhPoolNext], a
	pop af
	ldh [rWBK], a
	xor a
	ld [wZhHalfChar], a
	ld hl, wZhBank1
	assert wZhBank1 + 1 == wZhLowStart
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	pop hl
	ret

; The cells of the names have bank 1's attribute; the space is blank there too. Battles upload the tiles alone, so when a box
; covers some of these cells, or uncovers them, tiles and attributes have to follow together.

DEF ZH_HUD_SHOWN EQU 1 + 2 * 8 + 12 + 8

ZhHudAttributes::
	hlcoord 0, 0, wAttrmap
	lb bc, 2, 8
	farcall ZhBank1Area
	hlcoord 8, 7, wAttrmap ; a nickname in letters is in this row alone, and longer
	lb bc, 1, 12
	farcall ZhBank1Area
	hlcoord 8, 8, wAttrmap
	lb bc, 1, 8
	farjp ZhBank1Area

ZhHudUnderAbility::
; Our HUD was drawn or cleared, and shares cells with our ability: put that back on top.
	ld a, [wInAbility]
	and a
	ret z
	farjp ResetAbilityTilemap

ZhFinishBattleLayout::
; The end of a layout for battles, which has filled wAttrmap.
	ldh a, [rWBK]
	push af
	ld a, BANK(wBattleMode)
	ldh [rWBK], a
	ld a, [wBattleMode]
	ld b, a
	pop af
	ldh [rWBK], a
	ld a, [wZhHudShown] ; still there when all have fainted, and the battle is over
	or b
	jr z, .all
	call .RedrawNames
	call ZhHudAttributes
	ld hl, wZhHudShown
	ld a, [hl]
	ld [hl], ZH_HUD_SHOWN
	and a
	jr z, .all
	cp [hl]
	ld b, MAPS_COPY_SET_DEFAULT_PALS ; the box that goes away had colors of its own
	jmp nz, SafeCopyTilemapAtOnce
.all
	farjp ApplyAttrMap

.RedrawNames:
; Every way back from another screen comes through here. Had none used the tiles, all outside the names would still be marked.
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhScreenPool)
	ldh [rWBK], a
	ld a, [wZhScreenPool]
	ld b, a
	pop af
	ldh [rWBK], a
	ld a, b
	cp ZH_HUD_TAKEN
	ret z
	jmp ZhRedrawHudNames

ZhSyncHud::
; A box was drawn or taken away.
	ld a, [wZhHudShown]
	and a
	ret z
	ld a, [wZhBank1]
	and a
	ret nz
	ld e, 1
	hlcoord 0, 0, wAttrmap
	ld c, 8
	call ZhCountHudCells
	hlcoord 0, 1, wAttrmap
	ld c, 8
	call ZhCountHudCells
	hlcoord 8, 7, wAttrmap
	ld c, 12
	call ZhCountHudCells
	hlcoord 8, 8, wAttrmap
	ld c, 8
	call ZhCountHudCells
	ld hl, wZhHudShown
	ld a, e
	cp [hl]
	ret z
	ld [hl], a
	; fallthrough
ZhUploadHud:
	ld b, MAPS_COPY_USE_CUR_PAL_SETTING ; colors that wait go with it
	jmp SafeCopyTilemapAtOnce

ZhCountHudCells:
	bit B_BG_BANK1, [hl]
	inc hl
	jr z, .next
	inc e
.next
	dec c
	jr nz, ZhCountHudCells
	ret

ZhUncoverHud::
; The tiles from before a box are back in wTilemap.
	ld a, [wZhHudShown]
	and a
	ret z
	cp ZH_HUD_SHOWN
	ret z
	ld a, CGB_BATTLE_COLORS
	jmp GetCGBLayout

ZhRedrawHudNames::
; Another screen has used their tiles.
	ldh a, [rWBK]
	push af
	ld a, BANK(wBattleMode)
	ldh [rWBK], a
	ld a, [wBattleMode]
	and a
	jr z, .done
	ldh a, [hBGMapMode]
	push af
	xor a
	ldh [hBGMapMode], a
	; Where they are drawn makes no difference to the tiles.
	hlcoord 0, 0
	ld c, SCREEN_WIDTH
.save
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	push de
	dec c
	jr nz, .save
	ld b, ZH_HUD_ENEMY
	ld de, wEnemyMonNickname
	call .Draw
	ld b, ZH_HUD_PLAYER
	ld de, wBattleMonNickname
	call .Draw
	hlcoord 0, 2
	ld c, SCREEN_WIDTH
.restore
	pop de
	dec hl
	ld a, d
	ld [hld], a
	ld [hl], e
	dec c
	jr nz, .restore
	pop af
	ldh [hBGMapMode], a
.done
	pop af
	ldh [rWBK], a
	ret

.Draw:
	hlcoord 0, 1
	call ZhBeginHudName
	rst PlaceString
	jmp ZhEndHudName

MACRO zh_hud_cells
; Call \1 for each row of the names' cells: hl = the first, c = how many. See ZhHudAttributes.
	hlcoord 0, 0
	ld c, 8
	call \1
	hlcoord 0, 1
	ld c, 8
	call \1
	hlcoord 8, 7
	ld c, 12
	call \1
	hlcoord 8, 8
	ld c, 8
	call \1
ENDM

DEF ZH_HUD_CELLS EQU 2 * 8 + 12 + 8

ZhAnimateLongPic::
; The foe's animation needs the tiles of the names: take them off the screen meanwhile.
	ld a, [wZhHudShown]
	and a
	jr z, .Animate ; not there yet, and all of the animation is loaded
	ld hl, sp - ZH_HUD_CELLS
	ld sp, hl
	push af
	ld d, h
	ld e, l
	zh_hud_cells .Take
	call ZhUploadHud
	xor a
	ld [wZhHudShown], a
	ld de, vTiles2
	farcall PrepareAnimatedFrontpic
	call .Animate
	call ZhRedrawHudNames
	ld hl, sp + 2
	ld d, h
	ld e, l
	zh_hud_cells .Give
	pop af
	ld [wZhHudShown], a
	add sp, ZH_HUD_CELLS
	jmp ZhUploadHud

.Animate:
	hlcoord 12, 0
	lb de, $0, ANIM_MON_SLOW
	farjp AnimateFrontpic

.Take:
	ld a, [hl]
	ld [de], a
	inc de
	ld a, ' '
	ld [hli], a
	dec c
	jr nz, .Take
	ret

.Give:
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .Give
	ret
