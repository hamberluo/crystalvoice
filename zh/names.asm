; Names that a save can hold stay English in memory, and are looked up when they are drawn.

SECTION "Zh Names", ROMX

ZhFindName::
; in: de = string
; out: carry and wZhName = its Chinese name, if it has one
; keeps de, hl
	ld a, [de]
	sub 'A'
	cp 'Z' - 'A' + 1
	ret nc
	push hl
	push bc
	add a
	ld c, a
	ld b, 0
	ld hl, ZhNames
	add hl, bc
	ld a, [hli]
	ld h, [hl]
	ld l, a
.entry
	ld a, [hl]
	cp '@'
	jr z, .none
	push de
.compare
	ld a, [de]
	cp [hl]
	jr nz, .differs
	inc de
	inc hl
	cp '@'
	jr nz, .compare
	ld de, wZhName
.copy
	ld a, [hli]
	ld [de], a
	inc de
	cp '@'
	jr nz, .copy
	pop de
	scf
	jr .done

.differs
	pop de
	ld c, 2
.skip
	ld a, [hli]
	cp '@'
	jr nz, .skip
	dec c
	jr nz, .skip
	jr .entry

.none
	and a
.done
	pop bc
	pop hl
	ret

ZhNamePlayer::
; Lets the player pick one of the names for their look.
	call LoadStandardMenuHeader
	ld hl, .MenuHeader
	call CopyMenuHeader
	call .Offset
	ld hl, ZhPresetMenus
	add hl, bc
	add hl, bc
	ld a, [hli]
	ld [wMenuDataPointer], a
	ld a, [hl]
	ld [wMenuDataPointer + 1], a
	call VerticalMenu
	call CloseWindow

	; wPlayerName = ZhPresets[look * 4 + pick]
	call .Offset
	ld a, c
	add a
	add a
	ld hl, wMenuCursorY
	add [hl]
	dec a
	add a
	add a
	add a
	ld c, a
	ld hl, ZhPresets
	add hl, bc
	ld de, wPlayerName
	ld bc, PLAYER_NAME_LENGTH
	rst CopyBytes
	ld a, '@'
rept NAME_LENGTH - PLAYER_NAME_LENGTH
	ld [de], a
	inc de
endr
	ret

.Offset:
	ld a, [wPlayerGender]
	ld c, a
	ld b, 0
	ret

.MenuHeader:
	db MENU_BACKUP_TILES
	menu_coords 0, 2, 7, 11 ; below the gradient
	dw 0
	db 1 ; default option

INCLUDE "zh/zh_names.asm"
