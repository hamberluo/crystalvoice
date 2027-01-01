; Names that a save can hold stay English in memory, and are looked up when they are drawn.

MACRO zh_find_name
; in: a = which of the lists at .names to look in, de = string
; out and kept: as in ZhFindName
	push hl
	push bc
	add a
	ld c, a
	ld b, 0
	ld hl, .names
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
ENDM

SECTION "Zh Names", ROMX

ZhFindName::
; in: de = string
; out: carry and wZhName = its Chinese name, if it has one
; keeps de, hl
	ld a, [de]
	sub ZH_SAVED
	cp ZH_SAVED_FIRSTS
	jr c, .typed
	ld a, [de]
	sub 'A'
	cp 'Z' - 'A' + 1
	jr c, .capital
	; the few names without one: "boy", "& James"
	cp ('b' - 'A') & $ff
	jr z, .other
	cp ('&' - 'A') & $ff
	jr z, .other
	and a
	ret

.typed
	farjp ZhReadSaved

.other
	ld a, 'Z' - 'A' + 1
.capital
	cp ZH_LATE_NAMES
	jr nc, .late
	farjp ZhFindEarlyName

.late
	sub ZH_LATE_NAMES
	farjp ZhFindLateName

ZhPlaceLetters::
; Place the string de at hl as it is, where one row has to do. A name without its first letter is not looked up.
	ld a, [de]
	sub 'A'
	cp 'Z' - 'A' + 1
	jr nc, .place
	add 'A'
	inc de
	farcall ZhLetterTile
	ld [hli], a
.place
	rst PlaceString
	ret

INCLUDE "zh/zh_names.asm"
