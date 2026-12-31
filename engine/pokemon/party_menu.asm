SelectMonFromParty:
	xor a ; PARTYMENUACTION_CHOOSE_POKEMON
	ld b, a
	; fallthrough
SelectTradeOrDayCareMon:
	ld a, b
	ld [wPartyMenuActionText], a
	call DisableSpriteUpdates
	call ClearBGPalettes
	call InitPartyMenuLayout
	call ApplyTilemapInVBlank
	ld a, CGB_PARTY_MENU
	call GetCGBLayout
	call SetDefaultBGPAndOBP
	call DelayFrame
	call PartyMenuSelect
	jmp ReturnToMapWithSpeechTextbox

BT_SwapRentals:
	; Party selection is always 1-2-3, so prepare this.
	xor a
	ld hl, wBT_PartySelections
	ld [hli], a
	inc a
	ld [hli], a
	inc a
	ld [hl], a
	ld a, PARTYMENUACTION_BATTLE_TOWER
	ld [wPartyMenuActionText], a
	call DisableSpriteUpdates
	call ClearBGPalettes

.loop
	call InitPartyMenuLayout
if DEF(ZH)
	call ZhClearPartyMenuText
endc
	hlcoord 1, 16
	ld de, .TradeWhichPKMN
	rst PlaceString
	call ApplyTilemapInVBlank
	ld a, CGB_PARTY_MENU
	call GetCGBLayout
	call SetDefaultBGPAndOBP
	call DelayFrame
	call PartyMenuSelect
	jmp c, .return
	farcall FreezeMonIcons

	call InitPartySwap
if DEF(ZH)
	call ZhClearPartyMenuText
endc
	hlcoord 1, 16
	ld de, .TradeWhichPKMN
	rst PlaceString
	call ApplyTilemapInVBlank
	call SetDefaultBGPAndOBP
	call DelayFrame
	call PartyMenuSelect
	jr c, .loop

	; If we "swapped" a mon with itself, just cancel the switch choice.
	ld a, [wSwitchMon]
	ld c, a
	dec c
	ld a, [wCurPartyMon]
	cp c
	jr z, .reset_switch

	; Figure out if we actually swapped one of ours with one of the last foe's.
	ld b, 0
	cp 3
	rl b
	ld a, c
	cp 3
	rl b

	; If b is 0 or 3, we swapped within ours or opponent, which isn't a proper
	; swap.
	ld a, b
	and a
	jr z, .improper_swap
	cp 3
	jr z, .improper_swap

	; The swap is plausible. Invoke the swap.
	ld a, [wCurPartyMon]
	ld b, a
	ld a, [wSwitchMon]
	ld c, a
	push bc
	call .SwitchPartyMons

	; Perform a legality check.
	farcall BT_LegalityCheck
	dec e
	ld hl, BTText_SameSpecies
	jr z, .reset_and_print_error
	dec e
	ld hl, BTText_SameItem
	jr z, .reset_and_print_error

	call BT_ConfirmPartySelection
	jr c, .return_to_loop
	dec a
	jr nz, .return_to_loop
	pop bc
	jr .return

.reset_and_print_error
	push hl
	call InitPartyMenuLayout
	farcall FreezeMonIcons
	pop hl
	call PrintText
.return_to_loop
	pop bc
	ld a, b
	ld [wCurPartyMon], a
	inc a
	ld [wMenuCursorY], a
	ld a, c
	ld [wSwitchMon], a
	call .SwitchPartyMons
.reset_switch
	xor a
	ld [wSwitchMon], a
	call LoadPartyMenuGFX
	call SetDefaultBGPAndOBP
	jmp .loop

.improper_swap
	ld hl, .MustSwapBetweenTeams
	push hl
	call InitPartyMenuLayout
	farcall FreezeMonIcons
	pop hl
	call PrintText
	xor a
	ld [wSwitchMon], a
	jmp .loop

.return
	jmp ReturnToMapWithSpeechTextbox

.SwitchPartyMons:
	ld hl, wBT_MonParty
	ld a, [wCurPartyMon]
	ld b, a
	ld a, [wSwitchMon]
	dec a
	ld c, a
	push hl
	ld a, b
	ld b, 0
	add hl, bc
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	ld c, a
	add hl, bc
	add hl, bc
	ld a, [de]
	ld b, [hl]
	ld [hli], a
	ld a, b
	ld [de], a
	inc de
	ld a, [de]
	ld b, [hl]
	ld [hl], a
	ld a, b
	ld [de], a
	call _SwitchPartyMons
	farjp BT_SetRentalOT

.MustSwapBetweenTeams:
	text "You must trade <PK><MN>"
	line "between the teams!"
	prompt

.TradeWhichPKMN:
	db "Trade which <PK><MN>?   @"

BT_PartySelect:
	ld a, PARTYMENUACTION_BATTLE_TOWER
	ld [wPartyMenuActionText], a
	call DisableSpriteUpdates
	call ClearBGPalettes

.loop
	call InitPartyMenuLayout
	call ApplyTilemapInVBlank
	ld a, CGB_PARTY_MENU
	call GetCGBLayout
	call SetDefaultBGPAndOBP
	call DelayFrame
	call PartyMenuSelect
	jr c, .return
	farcall FreezeMonIcons

	; Check if we're entering something. In that case, remove the entry.
	ld a, [wCurPartyMon]
	call BT_CheckEnterState
	jr z, .open_menu ; not entered or banned

	call BT_RemoveCurSelection
	jr .loop

.open_menu
	call .Menu
	jr c, .loop
	; Banned mons don't get the "Enter" option
	ld a, [wCurPartyMon]
	call BT_CheckEnterState
	ld a, [wMenuCursorY]
	adc 0
	dec a
	jr z, .Enter
	dec a
	jr z, .Stats
	jr .loop

.return
	jmp ReturnToMapWithSpeechTextbox

.Menu:
	; 3 menu headers; eggs (implicitly banned), banned, regular
	; Check if mon is an Egg
	ld a, MON_IS_EGG
	call GetPartyParamLocationAndValue
	bit MON_IS_EGG_F, a
	ld hl, .BannedMenuHeader
	jmp nz, BT_DisplayMenu

	; Check if mon is banned
	ld a, [wCurPartyMon]
	call BT_CheckEnterState
	ld hl, .MenuHeader
	jmp nc, BT_DisplayMenu
	ld hl, .BannedMenuHeader
	jmp BT_DisplayMenu

.Enter:
	call BT_AddCurSelection
	ld hl, .too_many_mons_text
	jr c, .print_error
	ld a, [wBT_PartySelectCounter]
	cp 3
	jr nz, .loop

	; Entered 3 mons. Check legality, and if OK, prompt to enter those 3.
	farcall BT_SetPlayerOT
	farcall BT_LegalityCheck
	dec e
	ld hl, BTText_SameSpecies
	jr z, .reset_and_print_error
	dec e
	ld hl, BTText_SameItem
	jr z, .reset_and_print_error

	call BT_ConfirmPartySelection
	jmp c, .loop
	dec a
	jmp nz, .loop
	jr .return

.reset_and_print_error
	push hl
	call InitPartyMenuLayout
	farcall FreezeMonIcons
	pop hl
	call PrintText
	xor a
	ld [wBT_PartySelectCounter], a
	jmp .loop

.print_error
	call PrintText
	jmp .loop

.too_many_mons_text
	text "You may only enter"
	line "with 3 #mon!"
	prompt

.Stats:
	farcall OpenPartySummary
	jmp .loop

.Cancel:
	jmp .loop

.MenuHeader:
	db $00 ; flags
if DEF(ZH)
	menu_coords 10, 10, 19, 17
else
	menu_coords 10, 11, 19, 17
endc
	dw .MenuData
	db 1 ; default option

.MenuData:
if DEF(ZH)
	db $80 ; flags
else
	db $c0 ; flags
endc
	db 3 ; items
	db "Enter@"
	db "Summary@"
	db "Cancel@"

.BannedMenuHeader:
	db $00 ; flags
if DEF(ZH)
	menu_coords 10, 12, 19, 17
else
	menu_coords 10, 13, 19, 17
endc
	dw .BannedMenuData
	db 1 ; default option

.BannedMenuData:
if DEF(ZH)
	db $80 ; flags
else
	db $c0 ; flags
endc
	db 2 ; items
	db "Summary@"
	db "Cancel@"

BTText_EnterBattle:
	db "Enter battle?@"

BTText_SameSpecies:
	text "The #mon must"
	line "be of different"
	cont "species!"
	prompt

BTText_SameItem:
	text "The #mon's held"
	line "items must differ!"
	prompt

BT_ConfirmPartySelection:
	call LoadPartyMenuGFX
	call SetDefaultBGPAndOBP
	call InitPartyMenuLayout
	farcall FreezeMonIcons
if DEF(ZH)
	call ZhClearPartyMenuText
endc
	hlcoord 1, 16
	ld de, BTText_EnterBattle
	rst PlaceString
	ld hl, .YesNoMenuHeader
	call BT_DisplayMenu
	ld a, [wMenuCursorY]
	ret

.YesNoMenuHeader:
; the regular yes/no prompt position is unsuitable, so make our own here
	db $00 ; flags
if DEF(ZH)
	menu_coords 14, 12, 19, 17
else
	menu_coords 14, 13, 19, 17
endc
	dw .YesNoMenuData
	db 1 ; default option

.YesNoMenuData:
if DEF(ZH)
	db $80 ; flags
else
	db $c0 ; flags
endc
	db 2 ; items
	db "Yes@"
	db "No@"

if DEF(ZH)
ZhClearPartyMenuText:
	hlcoord 1, 15
	lb bc, 2, SCREEN_WIDTH - 2
	jmp ClearBox
endc

BT_DisplayMenu:
	call CopyMenuHeader
if DEF(ZH)
	; take the menu away before the attributes of its cells change
	ld a, MENU_BACKUP_TILES
	ld [wMenuFlags], a
	call PushWindow
	call .Display
	push af
	ld a, [wMenuCursorY]
	push af
	call ExitMenu
	call ApplyTilemap
	pop af
	ld [wMenuCursorY], a
	pop af
	ret

.Display:
endc
	xor a
	assert NO_BG_MAP_TRANSFER == 0
	ldh [hBGMapMode], a
	call MenuBox
	call UpdateSprites
	call PlaceVerticalMenuItems
if DEF(ZH)
	call ApplyAttrAndTilemapInVBlank ; the box is in bank 1, what it covers may not be
else
	call ApplyTilemapInVBlank
endc
	call CopyMenuData2
	ld a, [wMenuDataFlags]
	bit 7, a
	scf
	ret z
	call InitVerticalMenuCursor
	ld hl, w2DMenuFlags1
	set 6, [hl]
	call DoMenuJoypadLoop
	ld de, SFX_READ_TEXT_2
	call PlaySFX
	ldh a, [hJoyPressed]
	and a ; clear carry
	bit B_PAD_B, a
	ret z
	scf
	ret

BT_CheckEnterState:
; Check enter state of party mon in a. Returns:
; z|c: Banned
; z|nc: Allowed, not entered
; nz|nc: Allowed and entered, a contains entry number (1-3)
	push hl
	push de
	push bc

	; Check if the mon is banned
	push af
	ld hl, wPartyMon1IsEgg
	call GetPartyLocation
	ld b, [hl]
	bit MON_IS_EGG_F, b
	jr nz, .banned
	pop af
	push af
	ld hl, wPartyMon1Species
	call GetPartyLocation
	ld c, [hl]
	ld hl, UberMons
	call GetSpeciesAndFormIndexFromHL
	jr c, .banned
	pop af

	; Check entry state. If we're rental-swapping, we want to display it a bit
	; differently.
	ld hl, wBT_PartySelectCounter
	ld c, [hl]
	inc c
	jr nz, .not_rental

	inc a
	cp 4
	jr c, .got_entry
	ld a, 4
	jr .got_entry

.not_rental
	ld b, a
	ld d, 0
	ld hl, wBT_PartySelections
.loop
	dec c
	ld a, c
	and a
	jr z, .return ; Not entered
	inc d
	ld a, [hli]
	cp b
	jr nz, .loop

	; Entry number is stored in d
	ld a, d
.got_entry
	and a
	jr .return

.banned
	pop af
	xor a
	scf
.return
	jmp PopBCDEHL

BT_AddCurSelection:
; Adds wCurPartyMon to BT selection. Doesn't verify that the mon already
; is entered, but will reject the selection if the player attempts to
; select a 4th+ mon by returning c.
	push hl
	ld hl, wBT_PartySelectCounter
	ld a, [hl]
	cp 3
	ccf
	jr c, .return
	inc [hl]

	add LOW(wBT_PartySelections)
	ld l, a
	adc HIGH(wBT_PartySelections)
	sub l
	ld h, a

	ld a, [wCurPartyMon]
	ld [hl], a
	and a

.return
	pop hl
	ret

BT_RemoveCurSelection:
; Removes wCurPartyMon from BT selection and shifts other entries.
; Assumes the selection entry is valid and will break otherwise.
	push hl
	push de
	push bc
	ld hl, wBT_PartySelectCounter
	ld e, [hl]
	dec [hl]
	ld a, [wCurPartyMon]
	ld c, a
	ld hl, wBT_PartySelections
	ld d, 0
.loop
	inc d
	ld a, [hli]
	cp c
	jr nz, .loop

	; Found entry. Shift entries after this one.
	ld b, h
	ld c, l
	dec hl

.shift_loop
	ld a, d
	cp e
	jmp z, PopBCDEHL
	ld a, [bc]
	inc bc
	ld [hli], a
	inc d
	jr .shift_loop

InitPartyMenuLayout:
	call LoadPartyMenuGFX
	call InitPartyMenuWithCancel
	call InitPartyMenuGFX
	call WritePartyMenuTilemap
	jmp PlacePartyMenuText

LoadPartyMenuGFX:
	call LoadFontsBattleExtra
	ld hl, GFX_StatusIcons
	ld de, vTiles2 tile $00
	lb bc, BANK(GFX_StatusIcons), 8 * 2
	call DecompressRequest2bpp
	farcall InitPartyMenuPalettes
if DEF(ZH)
	lb bc, $01, ' '
	ld d, 'A'
	farcall ZhEnterBank1
endc
	jmp ClearSpriteAnims2

WritePartyMenuTilemap:
	ld hl, wOptions1
	ld a, [hl]
	push af
	set NO_TEXT_SCROLL, [hl]

	xor a
	assert NO_BG_MAP_TRANSFER == 0
	ldh [hBGMapMode], a

	hlcoord 0, 0
	ld bc, SCREEN_AREA
	ld a, ' '
	rst ByteFill

if DEF(ZH)
	farcall WipeAttrMap
	hlcoord 0, 14, wAttrmap
	lb bc, 4, 20
	farcall ZhBank1Area
	call ZhPlacePartyMons
else
	call PlacePartyNicknames
	call PlacePartyMonStatus
endc

	ld a, [wPartyMenuActionText]
	and $f0
	ld hl, PartyMenuActionQualities
	jr nz, .default
	ld a, [wPartyMenuActionText]
	and $f
	add a
	ld c, a
	ld b, 0
	add hl, bc
.default
	call IndirectHL

if DEF(ZH)
	farcall LoadPartyMenuPalettes ; the attributes go with the text, or it shows from the wrong bank
else
	call PlacePartyMonLevel
	call PlacePartyMonGender
endc

	pop af
	ld [wOptions1], a
	ret

PartyMenuActionQualities:
; entries correspond to PARTYMENUACTION_* constants
	table_width 2
	dw PlacePartyHPBar                    ; PARTYMENUACTION_CHOOSE_POKEMON
	dw PlacePartyHPBar                    ; PARTYMENUACTION_HEALING_ITEM
	dw PlacePartyHPBar                    ; PARTYMENUACTION_SWITCH
	dw PlacePartyMonTMHMCompatibility     ; PARTYMENUACTION_TEACH_TMHM
	dw PlacePartyHPBar                    ; PARTYMENUACTION_MOVE
	dw PlacePartyMonEvoStoneCompatibility ; PARTYMENUACTION_EVO_STONE
	dw PlacePartyHPBar                    ; PARTYMENUACTION_GIVE_MON
	dw PlacePartyHPBar                    ; PARTYMENUACTION_GIVE_ITEM
	dw PlacePartyMonRemindable            ; PARTYMENUACTION_MOVE_RELEARNER
	dw PlacePartyMonBattleTower           ; PARTYMENUACTION_BATTLE_TOWER
	assert_table_length NUM_PARTYMENUACTIONS

if DEF(ZH)
; A Pokémon has two rows. Its name takes both, and what stands beside it depends on the name's length.
	rsreset
DEF ZHPARTY_LEVEL  rb
DEF ZHPARTY_GENDER rb
DEF ZHPARTY_STATUS rb

ZhPartyShortName: ; up to four characters
	db 9, 12, SCREEN_WIDTH + 9
ZhPartyLongName: ; five, in the place of the HP's digits
	db 11, 14, 15
ZhPartyLetters: ; in the upper row, with the rest below
	db SCREEN_WIDTH + 7, SCREEN_WIDTH + 10, SCREEN_WIDTH + 4

ZhPlacePartyMons:
	hlcoord 0, 0
	ld a, [wPartyCount]
	and a
	jr z, .cancel
	ld c, a
	ld b, 0
.loop
	push bc
	push hl
	call .Mon
	pop hl
	ld de, 2 * SCREEN_WIDTH
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop
.cancel
	ld bc, 3 ; below the names
	add hl, bc
	push hl
	lb bc, 2, 6
	call ZhPartyTextArea
	pop hl
	ld de, SCREEN_WIDTH
	add hl, de
	ld de, .Cancel
	rst PlaceString
	ret

.Cancel:
	db "Cancel@"

.Mon:
; in: b = index, hl = the start of its rows
	push hl
	push bc
	push hl
	ld hl, wPartyMonNicknames
	ld a, b
	call GetNickname
	pop hl
	inc hl
	inc hl
	inc hl
	farcall ZhFindName
	jr nc, .letters
	push hl
	ld hl, wZhName
	ld c, -1
.length
	inc c
	ld a, [hli]
	cp '@'
	jr nz, .length
	pop hl
	ld a, c ; two bytes a character
	cp 4 * 2 + 1
	lb bc, 2, 6
	push de
	ld de, ZhPartyShortName
	jr c, .got_length
	lb bc, 2, 8
	ld de, ZhPartyLongName
.got_length
	call ZhPartyTextArea
	ld bc, SCREEN_WIDTH
	add hl, bc
	jr .place_name

.letters
	push de
	lb bc, 1, 10
	ld de, ZhPartyLetters
	call ZhPartyTextArea
.place_name
	pop bc
	push de
	ld d, b
	ld e, c
	rst PlaceString
	pop de
	pop bc
	pop hl
	call PartyMenuCheckEgg
	ret nz

	; level
	push de
	push hl
	call .Column
	ld a, MON_LEVEL
	call .Param
	ld a, [de]
	cp 100 ; This is distinct from MAX_LEVEL.
	jr nc, .three_digits
	ld a, '<LV>'
	ld [hli], a
.three_digits
	push bc
	lb bc, PRINTNUM_LEFTALIGN | 1, 3
	call PrintNum
	pop bc
	pop hl
	pop de

	; gender
	inc de
	push de
	push hl
	call .Column
	ld a, [wCurPartyMon]
	push af
	ld a, b
	ld [wCurPartyMon], a
	push bc
	push hl
	ld a, MON_SPECIES
	call GetPartyParamLocationAndValue
	ld [wCurPartySpecies], a
	xor a
	ld [wMonType], a
	call GetGender
	ld a, ' '
	jr c, .got_gender
	ld a, '<MALE>'
	jr nz, .got_gender
	inc a ; "<FEMALE>"
.got_gender
	pop hl
	ld [hl], a
	pop bc
	pop af
	ld [wCurPartyMon], a
	pop hl
	pop de

	; status
	inc de
	call .Column
	ld a, MON_STATUS
	call .Param
	push hl
	call GetStatusConditionOrFaintIndex
	pop hl
	push af
	add a
	ld [hli], a
	inc a
	ld [hl], a
	pop af
	srl a
	add 4
	ld de, wAttrmap - wTilemap
	add hl, de
	ld [hld], a
	ld [hl], a
	ret

.Column:
	ld a, [de]
	add l
	ld l, a
	adc h
	sub l
	ld h, a
	ret

.Param:
; out: de = field a of Pokémon b
	push hl
	push bc
	add LOW(wPartyMon1)
	ld l, a
	adc HIGH(wPartyMon1)
	sub l
	ld h, a
	ld a, b
	ld bc, PARTYMON_STRUCT_LENGTH
	rst AddNTimes
	ld d, h
	ld e, l
	pop bc
	pop hl
	ret

ZhPartyTextArea:
; Have b rows of c cells at hl show text. Keeps hl and de.
	push hl
	push de
	ld de, wAttrmap - wTilemap
	add hl, de
	ld a, BG_BANK1
	call FillBoxWithByte
	pop de
	pop hl
	ret

ZhPlacePartyWord:
; Place de, three characters, at the right end of the row of hl.
	push bc
	push hl
	ld bc, 15 - 12 - SCREEN_WIDTH
	add hl, bc
	lb bc, 2, 5
	call ZhPartyTextArea
	ld bc, SCREEN_WIDTH
	add hl, bc
	rst PlaceString
	pop hl
	pop bc
	ret

else
PlacePartyNicknames:
	hlcoord 3, 1
	ld a, [wPartyCount]
	and a
	jr z, .end
	ld c, a
	ld b, 0
.loop
	push bc
	push hl
	push hl
	ld hl, wPartyMonNicknames
	ld a, b
	call GetNickname
	pop hl
	rst PlaceString
	pop hl
	ld de, 2 * SCREEN_WIDTH
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop

.end
	dec hl
	dec hl
	ld de, .Cancel
	rst PlaceString
	ret

.Cancel:
	db "Cancel@"

endc
PlacePartyHPBar:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
	push bc
if DEF(ZH)
	hlcoord 11, 1
else
	hlcoord 11, 2
endc
	xor a
	ld [wHPPalIndex], a
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .skip
	push hl
	call PlacePartymonHPBar
	pop hl
	ld d, 6
	call DrawBattleHPBar
	ld a, [wHPPalIndex]
	ld hl, wPartyMon1HP
	call GetPartyLocation
	call GetHPPal
	ld a, [wHPPalIndex]
	add LOW(wHPPals)
	ld l, a
	adc HIGH(wHPPals)
	sub l
	ld h, a
	ld [hl], d
	farcall ApplyPartyMenuHPPals ; updates wHPPalIndex
.skip
	ld hl, wHPPalIndex
	inc [hl]
	pop hl
	ld de, 2 * SCREEN_WIDTH
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop

; print digits
	pop bc
if DEF(ZH)
	hlcoord 13, 0
else
	hlcoord 13, 1
endc
.loop2
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .skip2
if DEF(ZH)
	call ZhHasLongName
	jr z, .wide
	call ZhMoveStatus
	call ZhPlaceNarrowHP
	jr .skip2
.wide
endc
	push hl
	ld a, b
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1HP
	rst AddNTimes
	ld e, l
	ld d, h
	pop hl
	push de
	lb bc, 2, 3
	call PrintNum
	pop de
	ld a, '/'
	ld [hli], a
	inc de
	inc de
	lb bc, 2, 3
	call PrintNum
.skip2
	pop hl
	ld de, 2 * SCREEN_WIDTH
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop2
	ret

if DEF(ZH)
ZhHasLongName:
; in: hl = column 13 of a Pokémon's upper row
; out: nz if its name is a long one
	push hl
	ld de, wAttrmap - wTilemap + SCREEN_WIDTH - 3
	add hl, de
	bit B_BG_BANK1, [hl]
	pop hl
	ret

ZhMoveStatus:
; The digits begin where the status ends: it takes the gender's place.
	push hl
	inc hl
	inc hl
	ld a, [hld]
	and a ; no status?
	jr z, .done
	call .Move
	ld de, wAttrmap - wTilemap
	add hl, de
	call .Move
.done
	pop hl
	ret

.Move:
	inc hl
	ld a, [hli]
	ld e, a
	ld a, [hld]
	ld [hld], a
	ld [hl], e
	ret

ZhUpdateNarrowHP:
; in: b = index, hl = column 13 of its upper row
	call ZhHasLongName
	ret z
	; fallthrough
ZhPlaceNarrowHP:
; Beside a long name there are four cells for the HP: two digits go into each.
; in: b = index, hl = column 13 of its upper row
	push hl
	ld a, b
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1HP
	rst AddNTimes
	ld d, h
	ld e, l
	ld hl, wZhName
	ld a, ' '
	ld [hli], a
	push de
	lb bc, 2, 3
	call PrintNum
	pop de
	ld a, '/'
	ld [hli], a
	inc de
	inc de
	lb bc, 2, 3
	call PrintNum
	pop hl
	inc hl
	inc hl
	inc hl
	lb bc, 1, 4
	call ZhPartyTextArea
	ld de, wZhName
	ld b, 4
.loop
	ld a, [de]
	inc de
	ld c, a
	ld a, [de]
	inc de
	push de
	ld d, a
	farcall ZhNarrowTile
	pop de
	ld [hli], a
	dec b
	jr nz, .loop
	ret
endc

PlacePartymonHPBar:
	ld a, b
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1HP
	rst AddNTimes
	ld a, [hli]
	or [hl]
	jr nz, .not_fainted
	xor a
	ld e, a
	ld c, a
	ret

.not_fainted
	dec hl
	ld a, [hli]
	ld b, a
	ld a, [hli]
	ld c, a
	ld a, [hli]
	ld d, a
	ld a, [hli]
	ld e, a
	farjp ComputeHPBarPixels

if !DEF(ZH)
PlacePartyMonLevel:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
	hlcoord 7, 2
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .next
	push hl
	ld a, b
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1Level
	rst AddNTimes
	ld e, l
	ld d, h
	pop hl
	ld a, [de]
	cp 100 ; This is distinct from MAX_LEVEL.
	jr nc, .ThreeDigits
	ld a, '<LV>'
	ld [hli], a
	lb bc, PRINTNUM_LEFTALIGN | 1, 2
	; jr .okay
.ThreeDigits:
	lb bc, PRINTNUM_LEFTALIGN | 1, 3
; .okay
	call PrintNum

.next
	pop hl
	ld de, SCREEN_WIDTH * 2
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop
	ret

PlacePartyMonStatus:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
	hlcoord 4, 2
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .next

	push hl
	ld a, b
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1Status
	rst AddNTimes
	ld e, l
	ld d, h
	call GetStatusConditionOrFaintIndex
	pop hl

	push af
	add a
	ld [hli], a
	inc a
	ld [hl], a
	pop af

	srl a
	add 4
	ld de, wAttrmap - wTilemap
	add hl, de
	ld [hld], a
	ld [hl], a

.next
	pop hl
	ld de, SCREEN_WIDTH * 2
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop
	ret

endc
PlacePartyMonTMHMCompatibility:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
	xor a
	ld [wCurPartyMon], a
if DEF(ZH)
	hlcoord 12, 1
else
	hlcoord 12, 2
endc
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .next
	push hl
	ld hl, wPartyMon1Species
	ld a, b
	call GetPartyLocation

	; check if move is already known
	push hl
	ld a, MON_MOVES
	call GetPartyParamLocationAndValue
	ld a, [wPutativeTMHMMove]
	ld b, a
	ld c, NUM_MOVES
.knows_move_loop
	ld a, [hli]
	cp b
	jr z, .already_known
	dec c
	jr nz, .knows_move_loop
	pop hl

	; check if move is learnable if not already known
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld bc, MON_FORM - MON_SPECIES
	add hl, bc
	ld a, [hl]
	and SPECIESFORM_MASK
	ld [wCurForm], a
	farcall CanLearnTMHMMove
	pop hl
	call .PlaceAbleNotAble
if DEF(ZH)
	call ZhPlacePartyWord
else
	rst PlaceString
endc

.next
	ld hl, wCurPartyMon
	inc [hl]
	pop hl
	ld de, SCREEN_WIDTH * 2
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop
	ret

.already_known:
	pop hl
	pop hl

	ld de, .string_learned
if DEF(ZH)
	call ZhPlacePartyWord
else
	rst PlaceString
endc
	jr .next

.PlaceAbleNotAble:
	ld a, c
	and a
	jr nz, .able

.not_able
	ld de, .string_not_able
	ret

.able
	ld de, .string_able
	ret

.string_able
	db "Able@"

.string_not_able
	db "Not able@"

.string_learned
	db "Learned@"

PlacePartyMonEvoStoneCompatibility:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
if DEF(ZH)
	hlcoord 12, 1
else
	hlcoord 12, 2
endc
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .next
	push hl
	; d = party index
	ld d, b
	; e = species
	ld a, d
	ld hl, wPartyMon1Species
	ld bc, PARTYMON_STRUCT_LENGTH
	rst AddNTimes
	ld e, [hl]
	; b = form
	ld a, d
	ld hl, wPartyMon1Form
	ld bc, PARTYMON_STRUCT_LENGTH
	rst AddNTimes
	ld a, [hl]
	and SPECIESFORM_MASK
	ld b, a
	; c = species
	ld c, e
	; bc = index
	farcall GetEvosAttacksPointer
; Reads up to 10 EVOLVE_ITEM entries
	ld de, wStringBuffer3
	ld a, BANK(EvosAttacks)
	ld bc, 10 * 4 + 1
	push de
	call FarCopyBytes
	pop hl
	ld a, [wCurItem]
	ld b, a
	ld de, .string_not_able
.loop2
	ld a, b
	cp LINKING_CORD
	ld c, EVOLVE_TRADE + 1 ; due to "inc a"
	jr z, .got_evolve_type
	ld c, EVOLVE_ITEM + 1
.got_evolve_type
	ld a, [hli]
	inc a
	jr z, .done
	cp c
	ld a, [hli]
	inc hl
	inc hl
	jr nz, .loop2
	cp b
	jr nz, .loop2
	ld de, .string_able
.done
	pop hl
if DEF(ZH)
	call ZhPlacePartyWord
else
	rst PlaceString
endc

.next
	pop hl
	ld de, 2 * SCREEN_WIDTH
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop
	ret

.string_able
	db "Able@"
.string_not_able
	db "Not able@"

if !DEF(ZH)
PlacePartyMonGender:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
	hlcoord 10, 2
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .next
	ld a, [wCurPartyMon]
	push af
	ld a, b
	ld [wCurPartyMon], a
	push hl
	ld a, MON_SPECIES
	call GetPartyParamLocationAndValue
	ld [wCurPartySpecies], a
	xor a
	ld [wMonType], a
	call GetGender
	ld a, ' '
	jr c, .got_gender
	ld a, '<MALE>'
	jr nz, .got_gender
	inc a ; "<FEMALE>"

.got_gender
	pop hl
	ld [hli], a
	pop af
	ld [wCurPartyMon], a

.next
	pop hl
	ld de, 2 * SCREEN_WIDTH
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop

	ld a, CGB_PARTY_MENU
	jmp GetCGBLayout

endc
PlacePartyMonRemindable:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	ld b, 0
if DEF(ZH)
	hlcoord 12, 1
else
	hlcoord 12, 2
endc
.loop
	push bc
	push hl
	call PartyMenuCheckEgg
	jr nz, .next
	push hl
	ld a, b
	ld [wCurPartyMon], a
	farcall GetForgottenMoves
	pop hl
	call .PlaceAbleNotAble
if DEF(ZH)
	call ZhPlacePartyWord
else
	rst PlaceString
endc

.next
	pop hl
	ld de, SCREEN_WIDTH * 2
	add hl, de
	pop bc
	inc b
	dec c
	jr nz, .loop
	ret

.PlaceAbleNotAble:
	ld a, c
	and a
	jr nz, .able
	ld de, .string_not_able
	ret

.able
	ld de, .string_able
	ret

.string_able
	db "Able@"

.string_not_able
	db "Not able@"

PlacePartyMonBattleTower:
	ld bc, 0
if DEF(ZH)
	hlcoord 12, 1
else
	hlcoord 12, 2
endc
.loop
	ld a, [wPartyCount]
	cp c
	ret z

	ld a, c
	call BT_CheckEnterState

	ld de, .Banned
	jr c, .next
	ld de, .Able
	jr z, .next
	dec a
	ld de, .First
	jr z, .next
	dec a
	ld de, .Second
	jr z, .next
	dec a
	ld de, .Third
	jr z, .next
	ld de, .LastFoe
.next
	push hl
	push bc
if DEF(ZH)
	call ZhPlacePartyWord
else
	rst PlaceString
endc
	pop bc
	pop hl
	ld de, SCREEN_WIDTH * 2
	add hl, de
	inc c
	jr .loop

.Banned
	db "Banned@"

.Able
	db "Able@"

.First
	db "First@"

.Second
	db "Second@"

.Third
	db "Third@"

.LastFoe
	db "Last foe@"

PartyMenuCheckEgg:
	push hl
	ld a, b
	ld hl, wPartyMon1IsEgg
	call GetPartyLocation
	bit MON_IS_EGG_F, [hl]
	pop hl
	ret

InitPartyMenuGFX:
	ld a, [wPartyCount]
	and a
	ret z
	ld c, a
	xor a
	ldh [hObjectStructIndexBuffer], a
.loop
	push bc
	farcall LoadPartyMenuMonMini
	ldh a, [hObjectStructIndexBuffer]
	inc a
	ldh [hObjectStructIndexBuffer], a
	pop bc
	dec c
	jr nz, .loop
	farjp PlaySpriteAnimations

InitPartyMenuWithCancel:
; with cancel
	xor a
	ld [wSwitchMon], a
	call SetPartyMenuAttributes
	ld a, [wPartyCount]
	inc a
	ld [w2DMenuNumRows], a
	dec a
	ld b, a
	ld a, [wPartyMenuCursor]
	and a
	jr z, .skip
	inc b
	cp b
	jr c, .done

.skip
	ld a, 1

.done
	ld [wMenuCursorY], a
	ld a, PAD_A | PAD_B
	ld [wMenuJoypadFilter], a
	ret

InitPartySwap:
	ld a, [wCurPartyMon]
	inc a
	ld [wSwitchMon], a

	farcall HoldSwitchmonIcon

	call InitPartyMenuNoCancel
	call WritePartyMenuTilemap
	call PlacePartyMenuText

	hlcoord 0, 1
	ld bc, 20 * 2
	ld a, [wSwitchMon]
	dec a
	rst AddNTimes
	ld [hl], '▷'
	ret

InitPartyMenuNoCancel:
; no cancel
	call SetPartyMenuAttributes
	ld a, [wPartyCount]
	ld [w2DMenuNumRows], a
	ld b, a
	ld a, [wPartyMenuCursor]
	and a
	jr z, .skip
	inc b
	cp b
	jr c, .done
.skip
	ld a, 1
.done
	ld [wMenuCursorY], a
	ld a, PAD_A | PAD_B
	ld [wMenuJoypadFilter], a
	ret

SetPartyMenuAttributes:
	push hl
	ld de, PartyMenuAttributes
	ld hl, w2DMenuData
	call CopyName2
	pop hl
	ret

PartyMenuAttributes:
	db 1, 0 ; w2DMenuCursorInitY and w2DMenuCursorInitX
	db 0, 1 ; w2DMenuNumRows and w2DMenuNumCols
	db (1 << 6) | (1 << 5) ; w2DMenuFlags1 (animate sprites, wrap around)
	db 0    ; w2DMenuFlags2
	dn 2, 0 ; w2DMenuCursorOffsets (y, x)
	db 0    ; wMenuJoypadFilter
	db 1, 1 ; wMenuCursorY and wMenuCursorX
	db 0    ; wCursorOffCharacter
	dw 0    ; wCursorCurrentTile
	db '@'  ; end for CopyName2

PartyMenuSelect:
; sets carry if exited menu.
	call DoMenuJoypadLoop
	call PlaceHollowCursor
	ld a, [wPartyCount]
	inc a
	ld b, a
	ld a, [wMenuCursorY]
	cp b
	jr z, .exitmenu
	ld [wPartyMenuCursor], a
	ldh a, [hJoyLast]
	ld b, a
	bit B_PAD_B, b
	jr nz, .exitmenu
	ld a, [wMenuCursorY]
	dec a
	ld [wCurPartyMon], a
	ld bc, PARTYMON_STRUCT_LENGTH
	ld hl, wPartyMon1Species
	rst AddNTimes
	ld a, [hl]
	ld [wCurPartySpecies], a
	ld bc, MON_FORM - MON_SPECIES
	add hl, bc
	ld a, [hl]
	ld [wCurForm], a
	call .sfx_delay_2
	and a
	ret

.exitmenu
	call .sfx_delay_2
	scf
	ret

.sfx_delay_2
	ld de, SFX_READ_TEXT_2
	call PlaySFX
	push bc
	call SFXDelay2
	pop bc
	ret

PlacePartyMenuText:
	hlcoord 0, 14
	lb bc, 2, 18
	call Textbox
	ld a, [wPartyCount]
	and a
	jr nz, .haspokemon
	ld de, YouHaveNoPKMNString
	jr .gotstring
.haspokemon
	ld a, [wPartyMenuActionText]
	and $f
	ld hl, PartyMenuStrings
	ld e, a
	ld d, 0
	add hl, de
	add hl, de
	ld a, [hli]
	ld d, [hl]
	ld e, a
.gotstring
	ld a, [wOptions1]
	push af
	set NO_TEXT_SCROLL, a
	ld [wOptions1], a
	hlcoord 1, 16
	rst PlaceString
	pop af
	ld [wOptions1], a
if DEF(ZH)
	call ApplyTilemap
endc
	ret

PartyMenuStrings:
	table_width 2
	dw ChooseAMonString     ; PARTYMENUACTION_CHOOSE_POKEMON
	dw UseOnWhichPKMNString ; PARTYMENUACTION_HEALING_ITEM
	dw WhichPKMNString      ; PARTYMENUACTION_SWITCH
	dw TeachWhichPKMNString ; PARTYMENUACTION_TEACH_TMHM
	dw MoveToWhereString    ; PARTYMENUACTION_MOVE
	dw UseOnWhichPKMNString ; PARTYMENUACTION_EVO_STONE
	dw ChooseAMonString     ; PARTYMENUACTION_GIVE_MON
	dw ToWhichPKMNString    ; PARTYMENUACTION_GIVE_ITEM
	dw TutorWhichPKMNString ; PARTYMENUACTION_MOVE_RELEARNER
	dw Choose3MonString     ; PARTYMENUACTION_BATTLE_TOWER
	assert_table_length NUM_PARTYMENUACTIONS

ChooseAMonString:
	db "Choose a #mon.@"
UseOnWhichPKMNString:
	db "Use on which <PK><MN>?@"
WhichPKMNString:
	db "Which <PK><MN>?@"
TeachWhichPKMNString:
	db "Teach which <PK><MN>?@"
TutorWhichPKMNString:
	db "Tutor which <PK><MN>?@"
Choose3MonString:
	db "Choose 3 battle <PK><MN>@"
MoveToWhereString:
	db "Move to where?@"
ToWhichPKMNString:
	db "To which <PK><MN>?@"

YouHaveNoPKMNString:
	db "You have no <PK><MN>!@"

PrintPartyMenuActionText:
	ld a, [wCurPartyMon]
	ld hl, wPartyMonNicknames
	call GetNickname
	ld a, [wPartyMenuActionText]
	and $f
	add a
	add LOW(.MenuActionTexts)
	ld l, a
	adc HIGH(.MenuActionTexts)
	sub l
	ld h, a
	ld a, [hli]
	ld h, [hl]
	ld l, a
	ld a, [wOptions1]
	push af
	set NO_TEXT_SCROLL, a
	ld [wOptions1], a
	call PrintText
	pop af
	ld [wOptions1], a
	ret

.MenuActionTexts:
	table_width 2
	dw .Text_CuredOfPoison   ; PARTYMENUTEXT_HEAL_PSN
	dw .Text_BurnWasHealed   ; PARTYMENUTEXT_HEAL_BRN
	dw .Text_Defrosted       ; PARTYMENUTEXT_HEAL_FRZ
	dw .Text_WokeUp          ; PARTYMENUTEXT_HEAL_SLP
	dw .Text_RidOfParalysis  ; PARTYMENUTEXT_HEAL_PAR
	dw .Text_RecoveredSomeHP ; PARTYMENUTEXT_HEAL_HP
	dw .Text_HealthReturned  ; PARTYMENUTEXT_HEAL_ALL
	dw .Text_Revitalized     ; PARTYMENUTEXT_REVIVE
	dw .Text_GrewToLevel     ; PARTYMENUTEXT_LEVEL_UP
	dw .Text_CameToItsSenses ; PARTYMENUTEXT_HEAL_CONFUSION
	assert_table_length NUM_PARTYMENUTEXTS

.Text_RecoveredSomeHP:
	; recovered @ HP!
	text_farend _RecoveredSomeHPText
.Text_CuredOfPoison:
	; 's cured of poison.
	text_farend _CuredOfPoisonText
.Text_RidOfParalysis:
	; 's rid of paralysis.
	text_farend _RidOfParalysisText
.Text_BurnWasHealed:
	; 's burn was healed.
	text_farend _BurnWasHealedText
.Text_Defrosted:
	; was defrosted.
	text_farend _WasDefrostedText
.Text_WokeUp:
	; woke up.
	text_farend _WokeUpText
.Text_HealthReturned:
	; 's health returned.
	text_farend _HealthReturnedText
.Text_Revitalized:
	; is revitalized.
	text_farend _RevitalizedText
.Text_GrewToLevel:
	; grew to level @ !@ @
	text_farend _GrewToLevelText
.Text_CameToItsSenses:
	; came to its senses.
	text_farend _CameToItsSensesText
