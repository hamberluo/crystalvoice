; Types a name in pinyin.
;
; Such a name is kept as ZH_SAVED and then two bytes for each character: $80 + its number in zh/saved_chars.txt / 120,
; and $80 + the rest. The characters' own codes would not do: they change with every text, and a box keeps only 7 bits
; of a letter, which these survive (see EncodeTempMon).
;
; Five characters would be a byte too long for a nickname. There the first one's first half, which is less than 60, has no
; byte of its own: its upper two bits are added to ZH_SAVED, and each of the others adds 60 to the first half of one of the
; other characters. Only such a name has all ten bytes.

DEF ZH_SAVED_BASE EQU 120
DEF ZH_MAX_CHARS EQU 5
	assert 1 + 3 * 2 + 1 == PLAYER_NAME_LENGTH
	assert ZH_MAX_CHARS * 2 + 1 == MON_NAME_LENGTH

DEF ZH_SYLLABLE EQU 6 ; its letters. The number of its first character follows
DEF ZH_ROW_CHARS EQU 8 ; characters to choose from at a time

; the cursor's rows
	const_def
	const ZH_KEYS_CHARS
	const ZH_KEYS_FIRST
	const ZH_KEYS_MIDDLE
	const ZH_KEYS_LAST
	const ZH_KEYS_COMMANDS

SECTION "Zh Keyboard", ROMX

ZhOpenKeyboard::
	; the text's cells, but not those of the arrows beside the characters
	ld a, 2
	hlcoord 0, 6, wAttrmap
	ld bc, SCREEN_WIDTH * 8
	rst ByteFill
	ld a, 1
	ld c, SCREEN_WIDTH * 4 ; b = 0
	rst ByteFill
	ld a, 7
	hlcoord 1, 15, wAttrmap
	lb bc, 2, SCREEN_WIDTH - 2
	call FillBoxWithByte
	hlcoord 1, 6, wAttrmap
	lb bc, 8, SCREEN_WIDTH - 2
	farcall ZhBank1Area
	hlcoord 19, 9, wAttrmap ; the first row of letters is as wide as the screen
	set B_BG_BANK1, [hl]
	hlcoord 1, 15, wAttrmap
	lb bc, 2, SCREEN_WIDTH - 2
	farcall ZhBank1Area
	farcall ApplyAttrMap

	hlcoord 0, 6
	lb bc, 12, SCREEN_WIDTH
	call ClearBox
	hlcoord 0, 14
	lb bc, 2, SCREEN_WIDTH - 2
	ld de, .Frame
	call CreateBoxBorders
	hlcoord 1, 16
	ld de, .More
	rst PlaceString
	hlcoord 6, 16
	ld de, .Letter
	rst PlaceString
	hlcoord 11, 16
	ld de, .Delete
	rst PlaceString
	hlcoord 16, 16
	ld de, .Done
	rst PlaceString

	hlcoord 1, 9
	ld de, ZhLetters.First
	call .Letters
	hlcoord 2, 11
	ld de, ZhLetters.Middle
	call .Letters
	hlcoord 4, 13
	ld de, ZhLetters.Last
	call .Letters

	ld a, ZH_KEYS_FIRST
	ld [wZhKeyRow], a
	xor a
	ld [wZhKeyColumn], a
	ld [wZhRedraw], a
	jmp ZhForgetTyped

.Letters:
	ld a, [de]
	inc de
	cp '@'
	ret z
	farcall ZhLetterTile
	ld [hli], a
	inc hl
	jr .Letters

.Frame:
	db '<SHINY>' + 1, '<SHINY>' + 2, '<SHINY>' + 3
	db '<SHINY>' + 4, ' ', '<SHINY>' + 5
	db '<SHINY>' + 6, '<SHINY>' + 7, '<SHINY>' + 8

.More:
	db "翻页@"
.Letter:
	db "字母@"
.Delete:
	db "删除@"
.Done:
	db "完成@"

ZhLetters:
.First:
	rawchar "qwertyuiop@"
.Middle:
	rawchar "asdfghjkl@"
.Last:
	rawchar "zxcvbnm@"

ZhKeyboardButtons::
	ld hl, wNamingScreenCursorObjectPointer
	ld a, [hli]
	ld b, [hl]
	ld c, a
	ldh a, [hJoyPressed]
	bit B_PAD_A, a
	jr nz, .a
	bit B_PAD_B, a
	jr nz, .b
	bit B_PAD_START, a
	jr nz, .start
	bit B_PAD_SELECT, a
	jr nz, .more
	ld a, [wZhRedraw]
	and a
	ret z
	jmp ZhDrawTyped

.start
	call ZhShownChars
	jr z, .to_done
	lb de, ZH_KEYS_CHARS, 0
	jr ZhSetCursor

.to_done
	lb de, ZH_KEYS_COMMANDS, 9
	jr ZhSetCursor

.a
	ld hl, SPRITEANIMSTRUCT_VAR1
	add hl, bc
	ld e, [hl]
	ld hl, SPRITEANIMSTRUCT_VAR2
	add hl, bc
	ld a, [hl]
	and a
	jr z, .choose
	cp ZH_KEYS_COMMANDS
	jr nz, .type
	ld a, e
	cp 3
	jr c, .more
	cp 6
	jr c, ZhOtherKeyboard
	cp 9
	jr nc, .done
.b
	call ZhDeleteTyped
	ret z
	jmp ZhDrawTyped

.done
	ld hl, wJumptableIndex
	set 7, [hl]
	ret

.more
	; past the last ones the first come again
	call ZhNextPage
	jmp c, ZhDrawTyped
	xor a
	ld [wZhPage], a
	ld [wZhPage + 1], a
	jmp ZhDrawTyped

.type
	ld d, a
	call ZhTypeLetter
	ret nc
	jmp ZhDrawTyped

.choose
	call ZhChoose
	ld hl, wZhKeyRow
	ld a, [hli]
	ld d, a
	ld e, [hl]
	call ZhNameRoom
	jr nz, .chosen
	lb de, ZH_KEYS_COMMANDS, 9
.chosen
	call ZhSetCursor
	jmp ZhDrawTyped

ZhOtherKeyboard::
; The name starts over: it is either in letters or in characters.
	ld hl, wZhKeyboard
	ld a, [hl]
	xor 1 | 1 << ZH_OTHER_KEYBOARD_F
	ld [hl], a
	ld hl, wJumptableIndex
	set 7, [hl]
	ret

ZhNameRoom:
; out: z if the name has as many characters as it can. Keeps bc, de
	ld a, [wNamingScreenMaxNameLength]
	srl a
	ld hl, wNamingScreenCurNameLength
	sub [hl]
	ret

ZhSetCursor:
; to row d, column e
	ld hl, SPRITEANIMSTRUCT_VAR1
	add hl, bc
	ld [hl], e
	ld hl, SPRITEANIMSTRUCT_VAR2
	add hl, bc
	ld [hl], d
	ret

ZhTypeLetter:
; in: d, e = its row and column
; out: carry if some syllable goes on with it
	call ZhNameRoom
	ret z
	ld a, [wZhTypedLength]
	cp ZH_SYLLABLE
	ret nc
	ld hl, wZhKeyRow
	ld a, d
	ld [hli], a
	ld [hl], e
	push bc
	call ZhLettersOf
	ld d, 0
	add hl, de
	ld a, [hl]
	ld hl, wZhTypedLength
	ld c, [hl]
	inc [hl]
	ld b, 0
	ld hl, wZhTyped
	add hl, bc
	ld [hli], a
	ld [hl], '@'
	push hl
	call ZhFindTyped
	pop hl
	jr c, .done
	dec hl
	ld [hl], '@'
	ld hl, wZhTypedLength
	dec [hl]
	call ZhFindTyped
	and a
.done
	pop bc
	ret

ZhLettersOf:
; in: d = row
; out: hl = its letters
	ld hl, ZhLetters.First
	ld a, d
	cp ZH_KEYS_FIRST
	ret z
	ld hl, ZhLetters.Middle
	cp ZH_KEYS_MIDDLE
	ret z
	ld hl, ZhLetters.Last
	ret

ZhDeleteTyped:
; Take back a letter, or else a character.
; out: z if there was none
	ld hl, wZhTypedLength
	ld a, [hl]
	and a
	jr z, .character
	dec [hl]
	push bc
	ld c, [hl]
	ld b, 0
	ld hl, wZhTyped
	add hl, bc
	ld [hl], '@'
	call ZhFindTyped
	pop bc
	or 1
	ret

.character
	ld hl, wNamingScreenCurNameLength
	ld a, [hl]
	and a
	ret z
	dec [hl]
	push bc
	call ZhStoreName
	pop bc
	or 1
	ret

ZhChoose:
; in: e = which of the characters shown
	push bc
	ld d, 0
	call ZhCandidate
	ld a, [hli]
	ld d, [hl]
	ld e, a
	ld hl, wNamingScreenCurNameLength
	ld c, [hl]
	inc [hl]
	ld b, 0
	ld hl, wZhChosen
	add hl, bc
	add hl, bc
	ld a, e
	ld [hli], a
	ld [hl], d
	call ZhStoreName
	pop bc
	; fallthrough

ZhForgetTyped:
	xor a
	ld [wZhTypedLength], a
	ld a, '@'
	ld [wZhTyped], a
	; fallthrough

ZhFindTyped:
; Look for the syllables that begin with what is typed. They follow each other, and so do their characters.
; out: wZhFirst, wZhFound, wZhPage, and carry if there are any
	push bc
	xor a
	ld [wZhFound], a
	ld [wZhFound + 1], a
	ld [wZhPage], a
	ld [wZhPage + 1], a
	ld a, [wZhTypedLength]
	and a
	jr z, .none
	ld hl, ZhSyllables
.search
	ld a, [hl]
	cp '@'
	jr z, .none
	call .Matches
	jr z, .found
	ld bc, ZH_SYLLABLE + 2
	add hl, bc
	jr .search

.found
	call .Number
	ld a, e
	ld [wZhFirst], a
	ld a, d
	ld [wZhFirst + 1], a
.more
	ld bc, ZH_SYLLABLE + 2
	add hl, bc
	call .Matches
	jr z, .more
	call .Number
	ld hl, wZhFirst
	ld a, e
	sub [hl]
	ld [wZhFound], a
	inc hl
	ld a, d
	sbc [hl]
	ld [wZhFound + 1], a
	pop bc
	scf
	ret

.none
	pop bc
	and a
	ret

.Matches:
; out: z if the syllable at hl begins with what is typed
	push hl
	ld de, wZhTyped
.letter
	ld a, [de]
	cp '@'
	jr z, .compared
	cp [hl]
	inc de
	inc hl
	jr z, .letter
.compared
	pop hl
	ret

.Number:
; out: de = the number of the first character of the syllable at hl
	push hl
	ld bc, ZH_SYLLABLE
	add hl, bc
	ld a, [hli]
	ld d, [hl]
	ld e, a
	pop hl
	ret

ZhStoreName::
; Write the name as a save has it.
	ld hl, wNamingScreenDestinationPointer
	ld a, [hli]
	ld d, [hl]
	ld e, a
	push de
	ld h, d
	ld l, e
	ld a, [wNamingScreenMaxNameLength]
	inc a
	ld c, a
	ld b, 0
	ld a, '@'
	rst ByteFill
	pop hl
	ld a, [wNamingScreenCurNameLength]
	and a
	ret z
	ld de, wZhChosen
	cp ZH_MAX_CHARS
	jr z, .full
	add a
	ld c, a
	ld a, ZH_SAVED
	ld [hli], a
	ld d, h
	ld e, l
	ld hl, wZhChosen
	ld b, 0
	rst CopyBytes
	ret

.full
	ld a, [de]
	inc de
	add a ; $80 is gone
	add a
	ld b, a
	rlca
	rlca
	and ZH_SAVED_FIRSTS - 1
	add ZH_SAVED
	ld [hli], a
	sla b
	sla b ; the other four are on top
	ld c, ZH_MAX_CHARS - 1
.pack
	ld a, [de] ; what is left of the character before
	inc de
	ld [hli], a
	ld a, [de]
	inc de
	sla b
	jr nc, .packed
	add ZH_SAVED_BASE / 2
.packed
	ld [hli], a
	dec c
	jr nz, .pack
	ld a, [de]
	ld [hl], a
	ret

ZhCandidate:
; in: de = which of the characters shown
; out: hl = its two bytes
	ld hl, wZhPage
	ld a, [hli]
	ld h, [hl]
	ld l, a
	add hl, de
	ld a, [wZhFirst]
	ld e, a
	ld a, [wZhFirst + 1]
	ld d, a
	add hl, de
	add hl, hl
	ld de, ZhCandidates
	add hl, de
	ret

ZhLeft:
; out: hl = how many characters there are from the shown ones on
	push de
	ld hl, wZhPage
	ld a, [hli]
	ld d, [hl]
	ld e, a
	ld hl, wZhFound
	ld a, [hli]
	ld h, [hl]
	sub e
	ld l, a
	ld a, h
	sbc d
	ld h, a
	pop de
	ret

ZhShownChars:
; out: a = how many characters are shown, z if none
	call ZhLeft
	ld a, h
	and a
	ld a, ZH_ROW_CHARS
	jr nz, .full
	cp l
	jr c, .full
	ld a, l
.full
	and a
	ret

ZhMorePages:
; out: carry if there are characters after those shown
	call ZhLeft
	ld a, ZH_ROW_CHARS
	sub l
	ld a, 0 ; no-optimize a = 0
	sbc h
	ret

ZhNextPage:
; out: carry if there is one
	call ZhMorePages
	ret nc
	ld hl, wZhPage
	ld a, [hl]
	add ZH_ROW_CHARS
	ld [hli], a
	jr nc, .turned
	inc [hl]
.turned
	scf
	ret

ZhPreviousPage:
; out: carry if there is one
	ld hl, wZhPage
	ld a, [hli]
	or [hl]
	ret z
	dec hl
	ld a, [hl]
	sub ZH_ROW_CHARS
	ld [hli], a
	jr nc, .turned
	dec [hl]
.turned
	scf
	ret

ZhDrawTyped:
	xor a
	ld [wZhRedraw], a
	assert NO_BG_MAP_TRANSFER == 0
	ldh [hBGMapMode], a
	ld hl, wNamingScreenStringEntryCoord
	ld a, [hli]
	ld h, [hl]
	ld l, a
	push hl
	push hl
	ld bc, -SCREEN_WIDTH
	add hl, bc
	lb bc, 2, 12
	call ClearBox
	ld hl, wNamingScreenDestinationPointer
	ld a, [hli]
	ld d, [hl]
	ld e, a
	pop hl
	call .PlaceAlone
	pop hl
	ld bc, 6 ; four characters end there, and after five there is no more to type
	add hl, bc
	ld de, wZhTyped
	call .PlaceAlone

	hlcoord 0, 6
	lb bc, 2, SCREEN_WIDTH
	call ClearBox
	ld hl, wZhPage
	ld a, [hli]
	or [hl]
	jr z, .no_previous
	hlcoord 0, 7
	ld [hl], '◀'
.no_previous
	call ZhMorePages
	jr nc, .no_next
	hlcoord 19, 7
	ld [hl], '▶'
.no_next
	call ZhShownChars
	jr z, .drawn
	ld c, a
	ld de, 0
.character
	push bc
	push de
	call ZhCandidate
	ld de, wZhShown
	ld a, ZH_SAVED
	ld [de], a
	inc de
	ld a, [hli]
	ld [de], a
	inc de
	ld a, [hl]
	ld [de], a
	inc de
	ld a, '@'
	ld [de], a
	pop de
	push de
	hlcoord 2, 7
	add hl, de
	add hl, de
	ld de, wZhShown
	call .PlaceAlone
	pop de
	pop bc
	inc e
	dec c
	jr nz, .character
.drawn
	ld a, TRANSFER_TILEMAP
	ldh [hBGMapMode], a
	ret

.PlaceAlone:
; whatever ends just before it
	xor a
	ld [wZhHalfChar], a
	rst PlaceString
	ret

ZhKeyboardCursor::
; in: bc = the cursor's struct
	ld hl, SPRITEANIMSTRUCT_VAR1
	add hl, bc
	ld e, [hl]
	ld hl, SPRITEANIMSTRUCT_VAR2
	add hl, bc
	ld d, [hl]
	ldh a, [hJoyLast]
	bit B_PAD_UP, a
	jr nz, .up
	bit B_PAD_DOWN, a
	jr nz, .down
	bit B_PAD_LEFT, a
	jr nz, .left
	bit B_PAD_RIGHT, a
	jr nz, .right
	jr .moved

.up
	ld a, d
	and a
	jr nz, .one_up
	ld d, ZH_KEYS_COMMANDS + 1
.one_up
	dec d
	jr nz, .moved
	call ZhShownChars
	jr nz, .moved
	ld d, ZH_KEYS_COMMANDS
	jr .moved

.down
	inc d
	ld a, d
	cp ZH_KEYS_COMMANDS + 1
	jr c, .moved
	ld d, ZH_KEYS_CHARS
	jr .moved ; if there are none, the first letters

.left
	call .RowEnd
	ld a, d
	cp ZH_KEYS_COMMANDS
	jr z, .command_left
	ld a, e
	and a
	jr z, .past_left
	dec e
	jr .moved

.past_left
	ld e, l
	ld a, d
	and a
	jr nz, .moved
	ld e, a
	call ZhPreviousPage
	jr nc, .moved
	ld e, ZH_ROW_CHARS - 1
	jr .turned

.command_left
	ld a, e
	sub 3
	jr nc, .got_command
	add 12
.got_command
	ld e, a
	jr .moved

.right
	call .RowEnd
	ld a, d
	cp ZH_KEYS_COMMANDS
	jr z, .command_right
	ld a, e
	cp l
	jr nc, .past_right
	inc e
	jr .moved

.past_right
	ld a, d
	and a
	jr z, .next_page
	ld e, 0
	jr .moved

.next_page
	call ZhNextPage
	jr nc, .moved
	ld e, 0
.turned
	ld a, 1
	ld [wZhRedraw], a
	jr .moved

.command_right
	ld a, e
	add 3
	cp 12
	jr c, .got_command
	sub 12
	jr .got_command

.moved
	; there may be no characters, or fewer than the row before had
	ld a, d
	and a
	jr nz, .in_row
	call ZhShownChars
	jr nz, .in_row
	ld d, ZH_KEYS_FIRST
.in_row
	call .RowEnd
	ld a, l
	cp e
	jr nc, .got_column
	ld e, l
.got_column
	call ZhSetCursor

	ld a, d
	cp ZH_KEYS_COMMANDS
	ld a, e
	jr nz, .got_x
	; the left end of its quarter, five cells each, from column 1
	ld l, -8
.quarter
	sub 3
	jr c, .got_start_of_row
	ld h, a
	ld a, l
	add 5 * 8
	ld l, a
	ld a, h
	jr .quarter

.got_x
	swap a
	ld l, a
	; where the row begins, from column 2
	ld a, d
	cp ZH_KEYS_FIRST
	ld a, -8
	jr z, .got_start
	ld a, d
	cp ZH_KEYS_LAST
	ld a, 16
	jr z, .got_start
	xor a
.got_start
	add l
	ld l, a
.got_start_of_row
	ld a, l
	ld hl, SPRITEANIMSTRUCT_XOFFSET
	add hl, bc
	ld [hl], a
	ld a, d
	swap a
	add 8
	cp ZH_KEYS_COMMANDS * 16 + 8
	jr nz, .got_y
	add 8
.got_y
	ld hl, SPRITEANIMSTRUCT_YOFFSET
	add hl, bc
	ld [hl], a
	ld a, d
	and a
	ld a, SPRITE_ANIM_FRAMESET_ZH_CHARACTER_CURSOR
	jr z, .got_frameset
	ld a, d
	cp ZH_KEYS_COMMANDS
	ld a, SPRITE_ANIM_FRAMESET_ZH_WORD_CURSOR
	jr z, .got_frameset
	ld a, SPRITE_ANIM_FRAMESET_TEXT_ENTRY_CURSOR
.got_frameset
	ld hl, SPRITEANIMSTRUCT_FRAMESET_ID
	add hl, bc
	ld [hl], a
	ret

.RowEnd:
; out: l = the last column of row d
	ld a, d
	and a
	jr z, .characters
	ld l, 9
	cp ZH_KEYS_FIRST
	ret z
	ld l, 6
	cp ZH_KEYS_LAST
	ret z
	ld l, 11
	cp ZH_KEYS_COMMANDS
	ret z
	ld l, 8
	ret

.characters
	call ZhShownChars
	ld l, a
	dec l
	ret

INCLUDE "zh/zh_keyboard.asm" ; ends in the section "Zh Saved"

ZhReadSaved::
; in: de = a string that begins with one of the ZH_SAVED_FIRSTS
; out: carry and wZhName = its characters, if it is such a name
; keeps bc, de, hl
	assert ZH_SAVED_CHARS <= ZH_SAVED_BASE / 2 * ZH_SAVED_BASE
	push hl
	push de
	push bc
	ld a, [de]
	sub ZH_SAVED
	ld c, a
	push de
	ld b, ZH_MAX_CHARS * 2 - 1
.count
	inc de
	ld a, [de]
	sub $80
	cp ZH_SAVED_BASE
	jr nc, .counted
	dec b
	jr nz, .count
.counted
	pop de
	inc de
	ld hl, wZhName
	ld a, b
	and a
	jr z, .full
	ld a, c
	and a
	jr nz, .end ; no carry
	ld a, ZH_MAX_CHARS * 2 - 1
	sub b
	srl a
	ld b, a
	jr z, .terminate
	push bc
	add a
	ld c, a
.copy
	ld a, [de]
	inc de
	ld [hli], a
	dec c
	jr nz, .copy
	pop bc
	jr .unpacked

.full
	inc hl
	ld a, [de]
	inc de
	ld [hli], a
	ld b, ZH_MAX_CHARS - 1
.unpack
	ld a, [de]
	inc de
	cp $80 + ZH_SAVED_BASE / 2
	ccf
	rl c
	bit 0, c
	jr z, .got_half
	sub ZH_SAVED_BASE / 2
.got_half
	ld [hli], a
	ld a, [de]
	inc de
	ld [hli], a
	dec b
	jr nz, .unpack
	ld a, c
	add $80
	ld [wZhName], a
	ld b, ZH_MAX_CHARS
.unpacked

	ld hl, wZhName
.character
	push bc
	ld a, [hli]
	sub $80
	ld d, a
	ld a, [hld]
	sub $80
	push hl
	ld l, a
	ld h, 0
	ld bc, ZH_SAVED_BASE
	ld a, d
	rst AddNTimes
	ld a, l
	sub LOW(ZH_SAVED_CHARS)
	ld a, h
	sbc HIGH(ZH_SAVED_CHARS)
	jr nc, .unknown
	add hl, hl
	ld de, ZhSavedGlyphs
	add hl, de
	jr .got_character

.unknown
	ld hl, .Unknown
.got_character
	ld a, [hli]
	ld d, [hl]
	pop hl
	ld [hli], a
	ld a, d
	ld [hli], a
	pop bc
	dec b
	jr nz, .character
.terminate
	ld [hl], '@'
	scf
.end
	pop bc
	pop de
	pop hl
	ret

.Unknown:
	db "？" ; from a later version
