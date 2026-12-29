; The Pokédex: its labels, which the tilemaps have as letters, and tiles for its text.
; The usual tiles are free while it is open; descriptions and some lists use bank 1's, where the list has its icons.

DEF ZH_DEX_SIDE EQU $27

MACRO zh_dex_text
	dwcoord \1, \2
	dw \3
ENDM

SECTION "Zh Pokedex", ROMX

ZhCard_Init::
	ld a, ZH_SCREEN_CARD
	jr ZhDex_Init.got_screen

ZhDex_Init::
	ld a, ZH_SCREEN_POKEDEX
.got_screen
	ld [wZhSummary], a
	farcall ZhSetPoolAside
	ld hl, wZhBank1
	xor a
	ld [hli], a
	ld [hli], a
	ld [hli], a
	ld [hl], $80
	ld hl, wWindowStackPointer
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld [wZhWindows], a
	ld a, h
	ld [wZhWindows + 1], a
	; fallthrough

ZhDex_ForgetBank1::
; The list's icons overwrite its tiles.
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhScreenPool)
	ldh [rWBK], a
	ld hl, wZhScreenPool + $80
	ld bc, $80
	xor a
	rst ByteFill
	pop af
	ldh [rWBK], a
	ret

ZhDex_Exit::
	xor a
	ld [wZhSummary], a
	ld [wZhHighStart], a
	farcall ZhBringPoolBack
	farjp ZhRedrawHudNames

ZhDex_Print:
; Place the strings of a list of (coords, string).
	ld a, [hli]
	ld c, a
	ld a, [hli]
	ld b, a
	or c
	ret z
	ld a, [hli]
	ld e, a
	ld a, [hli]
	ld d, a
	push hl
	ld h, b
	ld l, c
	rst PlaceString
	pop hl
	jr ZhDex_Print

ZhDex_List::
	farcall ZhHideBank1Text
	call ZhDex_ForgetBank1
	call ZhDex_Strip
	ld a, [wPokedex_InSearchMode]
	and a
	ld hl, .Results
	jr nz, ZhDex_Print
	ld hl, .Numbers
	jr ZhDex_Print

.Numbers:
	zh_dex_text 9, 7, .Seen
	zh_dex_text 15, 7, .Own
	dw 0
.Results:
	zh_dex_text 9, 7, .Result
	dw 0
.Seen: db "Seen@"
.Own: db "Own@"
.Result: db "Results@"

ZhDex_Strip:
; Take the tilemap's letters away.
	ld hl, wTilemap
	ld de, wAttrmap
	lb bc, HIGH(SCREEN_AREA) + 1, LOW(SCREEN_AREA)
.loop
	ld a, [de]
	inc de
	bit B_BG_BANK1, a
	jr nz, .next
	ld a, [hl]
	cp $80
	jr c, .next
	ld [hl], ' '
.next
	inc hl
	dec c
	jr nz, .loop
	dec b
	jr nz, .loop
	ret

ZhDex_BoxBank1:
; The rows of the lower box's text.
	hlcoord 1, 12, wAttrmap
	lb bc, 5, 19
	farjp ZhBank1Area

ZhDex_EntryFrame::
	call ZhDex_Strip
	hlcoord 9, 4
	ld bc, 11
	ld a, ' '
	rst ByteFill
	hlcoord 8, 4
	ld [hl], ZH_DEX_SIDE
	hlcoord 8, 4, wAttrmap
	ld bc, 12
	xor a
	rst ByteFill
	ld hl, wDexTilemap + 4 * TILEMAP_WIDTH + 20
	call ZhDex_RightSide
	jr ZhDex_BoxBank1

ZhDex_RightSide:
; Column 20 is only in the Pokédex's own copy of the tilemap.
	ldh a, [rWBK]
	push af
	ld a, BANK(wDexTilemap)
	ldh [rWBK], a
	ld [hl], ZH_DEX_SIDE
	ld bc, wDexAttrmap - wDexTilemap
	add hl, bc
	ld [hl], BG_XFLIP
	pop af
	ldh [rWBK], a
	ret

ZhDex_EntryLabels::
	ld de, wStringBuffer1
	hlcoord 9, 2
	rst PlaceString
	ld hl, .Text
	call ZhDex_Print
	ld a, [wPokedexOAM_IsCaught]
	and a
	ret nz
	ld de, .NoCategory
	hlcoord 9, 5
	rst PlaceString
	ret

.Text:
	zh_dex_text 9, 7, .Height
	zh_dex_text 9, 9, .Weight
	zh_dex_text 13, 7, .Meters
	zh_dex_text 13, 9, .Kilograms
	dw 0
.Height: db "Ht@"
.Weight: db "Wt@"
.Meters: db "???.?m@"
.Kilograms: db "???.?kg@"
.NoCategory: db "?????@"

ZhDex_BlankEntry::
	hlcoord 1, 12
	lb bc, 5, 19
	jmp ClearBox

ZhDex_EntryDigits::
; Bank 1 has no digits: draw those of the entry's page like its characters.
	hlcoord 1, 13
	ld c, SCREEN_WIDTH * 2 + 18 ; its two lines
.loop
	ld a, [hl]
	cp '0'
	jr c, .next
	cp '9' + 1
	jr nc, .next
	farcall ZhLetterTile
	ld [hl], a
.next
	inc hl
	dec c
	jr nz, .loop
	ret

ZhDex_BioFrame::
	call ZhDex_Strip
	hlcoord 0, 4
	call ZhDex_WholeRow
	hlcoord 0, 9
	call ZhDex_WholeRow
	hlcoord 0, 10
	call ZhDex_WholeRow
	ld hl, wDexTilemap + 4 * TILEMAP_WIDTH + 20
	call ZhDex_RightSide
	ld hl, wDexTilemap + 10 * TILEMAP_WIDTH + 20
	call ZhDex_RightSide
	hlcoord 9, 10
	ld a, $7d ; male
	ld [hli], a
	ld a, ':'
	ld [hli], a
	inc hl
	ld [hl], $7e ; female
	hlcoord 9, 10, wAttrmap
	ld a, 5
	ld [hli], a
	inc hl
	inc hl
	ld [hl], a
	hlcoord 1, 11, wAttrmap
	lb bc, 6, 19
	farjp ZhBank1Area

ZhDex_WholeRow:
	ld a, ZH_DEX_SIDE
	ld [hli], a
	ld bc, SCREEN_WIDTH - 1
	ld a, ' '
	rst ByteFill
	ld bc, wAttrmap - wTilemap - SCREEN_WIDTH
	add hl, bc
	ld bc, SCREEN_WIDTH
	xor a
	rst ByteFill
	ret

ZhDex_BioLabels::
	ld de, wStringBuffer1
	hlcoord 4, 2
	rst PlaceString
	ld hl, .Upper
	call ZhDex_Print
	call ZhDex_UseBank1
	ld hl, .Lower
	call ZhDex_Print
	jr ZhDex_UseBank0

.Upper:
	zh_dex_text 1, 6, .Catch
	zh_dex_text 1, 8, .Exp
	zh_dex_text 1, 10, .Gender
	dw 0
.Lower:
	zh_dex_text 1, 12, .Egg
	zh_dex_text 1, 14, .Hatch
	zh_dex_text 1, 16, .Growth
	dw 0
.Catch: db "Catch@"
.Exp: db "Exp.@"
.Gender: db "Gender@"
.Egg: db "Egg Groups@"
.Hatch: db "Hatch@"
.Growth: db "Growth@"

ZhDex_UseBank0::
	xor a
	ld [wZhBank1], a
	ret

ZhDex_UseBank1::
	ld a, HIGH(wZhScreenPool) - HIGH(wZhPool0)
	ld [wZhBank1], a
	ret

ZhDex_StatsFrame::
	call ZhDex_Strip
	hlcoord 0, 4
	call ZhDex_WholeRow
	hlcoord 0, 10
	call ZhDex_WholeRow
	ld hl, wDexTilemap + 4 * TILEMAP_WIDTH + 20
	call ZhDex_RightSide
	ld hl, wDexTilemap + 10 * TILEMAP_WIDTH + 20
	call ZhDex_RightSide
	hlcoord 0, 11, wAttrmap
	ld bc, SCREEN_WIDTH
	xor a
	rst ByteFill
	jmp ZhDex_BoxBank1

ZhDex_StatsLabels::
	ld de, wStringBuffer1
	hlcoord 4, 2
	rst PlaceString
	ld hl, .Text
	jmp ZhDex_Print

.Text:
	zh_dex_text 1, 5, .HP
	zh_dex_text 1, 7, .Attack
	zh_dex_text 1, 9, .Defense
	zh_dex_text 11, 5, .SpAtk
	zh_dex_text 11, 7, .SpDef
	zh_dex_text 11, 9, .Speed
	zh_dex_text 1, 11, .Ability
	dw 0
.HP: db "HP@"
.Attack: db "Atk@"
.Defense: db "Def@"
.SpAtk: db "SAt@"
.SpDef: db "SDf@"
.Speed: db "Spd@"
.Ability: db "Ability@"

ZhDex_BlankAbility::
	hlcoord 8, 10
	lb bc, 2, 12
	call ClearBox
	jmp ZhDex_BlankEntry

ZhDex_Area::
	call ZhDex_Strip
	hlcoord 4, 2, wAttrmap
	ld bc, 9
	xor a
	rst ByteFill
	ld de, wStringBuffer1
	hlcoord 4, 2
	rst PlaceString

	; what the map shows, up to the number
	ldh a, [hPokedexAreaMode]
	bit DEXAREA_UNKNOWN_F, a
	ret nz
	and DEXAREA_TYPE_MASK
	ld hl, .Types
	call GetNthString
	ld d, h
	ld e, l
	ld b, -1
.length
	inc b
	ld a, [hli]
	cp '@'
	jr nz, .length
	; two bytes are a column and a half
	ld a, b
	add b
	add b
	add 3
	rrca
	rrca
	and $3f
	cpl
	add 17 + 1
	ld c, a
	ld b, 0
	hlcoord 0, 2, wAttrmap
	add hl, bc
	push bc
	push hl
	ld a, 17
	sub c
	ld c, a
	xor a
	rst ByteFill
	pop hl
	ld bc, wTilemap - wAttrmap
	add hl, bc
	pop bc
	rst PlaceString
	ret

.Types: ; as Pokedex_AreaTypeLists
	db "Morning@"
	db "Day@"
	db "Night@"
	db "Surfing@"
	db "Old Rod@"
	db "Good Rod@"
	db "Super Rod@"
	db "Headbutt@"
if DEF(FAITHFUL)
	db "Rock Smash@"
else
	db "Brick Break@"
endc
	db "Bug Contest@"
	db "Roaming@"

ZhDex_Mode::
	call ZhDex_Strip
	hlcoord 1, 1, wAttrmap
	call ZhDex_Header
	hlcoord 1, 13, wAttrmap
	lb bc, 2, 19
	farcall ZhBank1Area
	ld hl, .Text
	call ZhDex_Print
	call ZhDex_UseBank1
	call ZhDex_ReserveShown
	ld a, [wPokedex_MenuCursorY]
	ld hl, .Descriptions
	call GetNthString
	ld d, h
	ld e, l
	hlcoord 1, 14
	rst PlaceString
	jmp ZhDex_UseBank0

.Text:
	zh_dex_text 1, 2, .Header
	zh_dex_text 2, 4, .Johto
	zh_dex_text 2, 6, .National
	zh_dex_text 2, 10, .Cancel
	dw 0
.Header: db "Mode@"
.Johto: db "Johto Mode@"
.National: db "National Mode@"
.Cancel: db "Cancel@"

.Descriptions:
	db "In regional order.@"
	db "In national order.@"
	db "Unown information.@"
	db "Back to the list.@"

ZhDex_ReserveShown:
; Draw no text over what is on the screen, the list's icons included. They are sprites, in 3 of 4 rows of 20 tiles.
	ld b, $a0 ; past the Unown font
	farcall ZhReserveShown
	ldh a, [hSCY]
	cp 12
	ret z ; the mode page, not the list
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhScreenPool)
	ldh [rWBK], a
	ld a, [wPokedex_Offset]
	ld b, 3
.row
	and 3
	push af
	ld hl, wZhScreenPool + $a0
	ld de, 20
.find_row
	and a
	jr z, .got_row
	add hl, de
	dec a
	jr .find_row
.got_row
	ld c, e
.tile
	ld a, [hl]
	and a
	jr nz, .next
	ld [hl], ZH_HUD_TAKEN
.next
	inc l
	dec c
	jr nz, .tile
	pop af
	inc a
	dec b
	jr nz, .row
	pop af
	ldh [rWBK], a
	ret

ZhDex_LoadUnownFont::
; A line at a time: loading it as usual would hold up what the page does at certain lines.
	call ZhDex_UseBank1
	xor a
	ld [wZhOpaque], a
	ldh a, [rWBK]
	push af
	ld a, BANK(wZhTile)
	ldh [rWBK], a
	ld hl, FontUnown
	ld a, $80
.tile
	push af
	push hl
	ld de, wZhTile
	ld bc, TILE_1BPP_SIZE
	ld a, BANK(FontUnown)
	call FarCopyBytes
	pop hl
	ld bc, TILE_1BPP_SIZE
	add hl, bc
	pop af
	push af
	push hl
	farcall ZhWriteTile
	pop hl
	pop af
	inc a
	cp $a0
	jr nz, .tile
	pop af
	ldh [rWBK], a
	jmp ZhDex_UseBank0

ZhDex_Header:
; The colored bar is not as high as a character.
	ld a, 2
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

ZhDex_Search::
	call ZhDex_Strip
	hlcoord 1, 0, wAttrmap
	call ZhDex_Header
	hlcoord 7, 3, wAttrmap
	lb bc, 12, 7
	farcall ZhBank1Area
	call ZhDex_UseBank1
	call ZhDex_ReserveShown
	call ZhDex_UseBank0
	ld hl, .Text
	call ZhDex_Print
	; the cursor
	ld a, [wPokedex_MenuCursorY]
	cp NUM_DEXSEARCH
	hlcoord 14, 12
	jr z, .got_cursor
	hlcoord 1, 4
	ld bc, SCREEN_WIDTH * 2
	rst AddNTimes
.got_cursor
	ld [hl], '▶'
	ret

.Text:
	zh_dex_text 1, 1, .Header
	zh_dex_text 2, 4, .Order
	zh_dex_text 2, 6, .Type1
	zh_dex_text 2, 8, .Type2
	zh_dex_text 2, 10, .Group1
	zh_dex_text 2, 12, .Group2
	zh_dex_text 2, 14, .Color
	zh_dex_text 2, 16, .Body
	zh_dex_text 15, 12, .Start
	dw 0
.Header: db "Search@"
.Order: db "Order@"
.Type1: db "Type1@"
.Type2: db "Type2@"
.Group1: db "Group1@"
.Group2: db "Group2@"
.Color: db "Color@"
.Body: db "Body@"
.Start: db "Start@"

ZhDex_SearchDefault::
; What a field that is not set says, at hl.
	ld de, .ByNumber
	ld a, l
	cp LOW(wTilemap + 4 * SCREEN_WIDTH + 7)
	jr z, .got_string
	ld de, .None
.got_string
	rst PlaceString
	ret

.ByNumber: db "by Number@"
.None: db "----@"

ZhDex_Unown::
; The tilemap has the name in the Unown font, which is in bank 1.
	hlcoord 10, 3
	ld bc, 5
	ld a, ' '
	rst ByteFill
	hlcoord 10, 3, wAttrmap
	call .Bank0
	hlcoord 10, 4, wAttrmap
	call .Bank0
	ld de, .Unown
	hlcoord 10, 4
	rst PlaceString
	ret

.Bank0:
	ld bc, 7
	ld a, 3
	rst ByteFill
	ret

.Unown: db "Unown@"
