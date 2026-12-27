PlaceMenuKeyItemName:
; places a star near the name if registered
	push hl
	push de
	dec de
	dec de
	ld a, ' '
	ld [de], a
	ld a, [wMenuSelection]
	push bc
	and a
	jr z, .not_registered
	ld b, a
	ld hl, wRegisteredItems
	ld a, [hli]
	cp b
	ld c, '▲'
	jr z, .registered
	ld a, [hli]
	cp b
	ld c, '◀'
	jr z, .registered
	ld a, [hli]
	cp b
	ld c, '▶'
	jr z, .registered
	ld a, [hli]
	cp b
	ld c, '▼'
	jr nz, .not_registered
.registered
	push bc
	push de
	farcall CheckRegisteredItem
	pop de
	pop bc
	dec a
	jr nz, .not_unique
	ld c, '★'
.not_unique
	ld a, c
	ld [de], a
.not_registered
	pop bc
	pop de
	pop hl

	; Now, handle the item name itself.
	push de
	ld de, GetKeyItemName
	ld a, [wMenuSelection]
	and a
	jr _PlaceMenuItemName
PlaceMartItemName:
if DEF(ZH)
; Without the last character of the medicines' long names, which the price would cover.
	ld a, [wMenuSelection]
	cp CANCEL
	jr z, PlaceMenuItemName
	push de
	ld [wNamedObjectIndex], a
	call GetItemName
	ld h, d
	ld l, e
.find_end
	ld a, [hli]
	cp '@'
	jr nz, .find_end
	dec hl
	dec hl
	ld a, [.Last + 1]
	cp [hl]
	jr nz, .place
	dec hl
	ld a, [.Last]
	cp [hl]
	jr nz, .place
	ld [hl], '@'
.place
	pop hl
	rst PlaceString
	ret

.Last:
	db "potion"
endc

PlaceMenuItemName:
	push de
	ld de, GetItemName
	ld a, [wMenuSelection]
	cp CANCEL
	; fallthrough
_PlaceMenuItemName:
	jr z, .cancel
	ld [wNamedObjectIndex], a
	call _de_
	jr .got_string
.cancel
	ld de, ScrollingMenu_CancelString ; found in scrolling_menu.asm
.got_string
	pop hl
	rst PlaceString
	ret

PlaceMenuExpCandyName:
	push de
	ld de, GetExpCandyName
	ld a, [wMenuSelection]
	cp CANCEL
	jr _PlaceMenuItemName

PlaceMenuTMHMName:
	push de
	ld a, [wMenuSelection]
	ld [wNamedObjectIndex], a
	call GetTMHMName
	pop hl
	rst PlaceString
	ret

PlaceMenuApricornQuantity:
	ld a, [wMenuSelection]
	ld [wCurItem], a
	and a
	ret nz
	ld l, e
	ld h, d
	jr _PlaceMenuQuantity

PlaceMenuItemQuantity:
	ld a, [wMenuSelection]
	ld [wCurItem], a
	push de
	pop hl
_PlaceMenuQuantity:
if DEF(ZH)
	ld de, 2 ; the name takes both rows
else
	ld de, SCREEN_WIDTH + 1
endc
	add hl, de
	ld a, '×'
	ld [hli], a
	ld de, wMenuSelectionQuantity
	lb bc, 1, 2
	jmp PrintNum

PlaceMoneyTopRight:
	ld hl, MoneyTopRightMenuHeader
	call CopyMenuHeader
	jr PlaceMoneyDataHeader

if DEF(ZH)
PlaceMoneyAtTopLeftOfTextbox:
; The list and the text leave one row between them, too little for a box.
	ld hl, MoneyUnderListMenuHeader
	call LoadMenuHeader
	; fallthrough
PlaceMoneyBottomLeft:
	hlcoord 12, 11
	jr PlaceMoney

MoneyUnderListMenuHeader:
	db MENU_BACKUP_TILES
	menu_coords 12, 11, 18, 11
	dw NULL
	db 1 ; default option
else
PlaceMoneyBottomLeft:
	ld hl, MoneyBottomLeftMenuHeader
	call CopyMenuHeader
	jr PlaceMoneyDataHeader

PlaceMoneyAtTopLeftOfTextbox:
	ld hl, MoneyTopRightMenuHeader
	lb de, 0, 11
	call OffsetMenuDataHeader
endc

PlaceMoneyDataHeader:
	call MenuBox
	call MenuBoxCoord2Tile
	ld de, SCREEN_WIDTH + 1
	add hl, de
PlaceMoney:
	ld de, wMoney
	lb bc, PRINTNUM_MONEY | 3, 7
	jmp PrintNum

MoneyTopRightMenuHeader:
	db MENU_BACKUP_TILES
	menu_coords 10, 0, 19, 2
	dw NULL
	db 1 ; default option

if !DEF(ZH)
MoneyBottomLeftMenuHeader:
	db MENU_BACKUP_TILES ; flags
	menu_coords 0, 11, 9, 13
	dw NULL
	db 1 ; default option
endc

PlaceBlueCardPointsTopRight:
	hlcoord 11, 0
if DEF(ZH)
	lb bc, 2, 7
	call Textbox
	hlcoord 12, 2
else
	lb bc, 1, 7
	call Textbox
	hlcoord 12, 1
endc
	ld de, wBlueCardBalance
	lb bc, 1, 3
	call PrintNum
	ld de, .PointsString
	rst PlaceString
	ret

.PointsString:
	db " Pts@"

PlaceBattlePointsTopRight:
	hlcoord 10, 0
	lb bc, 1, 8
	call Textbox
	hlcoord 11, 1
	ld de, wBattlePoints
	lb bc, 2, 5
	call PrintNum
	ld de, .BPString
	rst PlaceString
	ret

.BPString:
	db " BP@"

Special_DisplayCoinCaseBalance:
if DEF(ZH)
	hlcoord 9, 0
	lb bc, 2, 9
	call Textbox
	hlcoord 10, 2
	ld de, CoinString
	rst PlaceString
	ld de, wCoins
	lb bc, 2, 5
	hlcoord 14, 2
	jmp PrintNum
else
	; Place a text box of size 1x7 at 11, 0.
	hlcoord 11, 0
	lb bc, 1, 7
	call Textbox
	hlcoord 12, 0
	ld de, CoinString
	rst PlaceString
	ld de, wCoins
	lb bc, 2, 5
	hlcoord 13, 1
	jmp PrintNum
endc

if DEF(ZH)
DEF STATUS_LINE_Y EQU 1 ; every line a row lower, for its upper half
else
DEF STATUS_LINE_Y EQU 0
endc

Special_DisplayMoneyAndCoinBalance:
	hlcoord 5, 0
if DEF(ZH)
	lb bc, 4, 13
else
	lb bc, 3, 13
endc
	call Textbox
	hlcoord 6, 1 + STATUS_LINE_Y
	ld de, MoneyString
	rst PlaceString
	hlcoord 11, 1 + STATUS_LINE_Y
	ld de, wMoney
	lb bc, PRINTNUM_MONEY | 3, 7
	call PrintNum
	hlcoord 6, 3 + STATUS_LINE_Y
	ld de, CoinString
	rst PlaceString
	hlcoord 14, 3 + STATUS_LINE_Y
	ld de, wCoins
	lb bc, 2, 5
	jmp PrintNum

MoneyString:
	db "Money@"
CoinString:
	db "Coin@"

StartMenu_DrawBugContestStatusBox:
	hlcoord 0, 0
	lb bc, 5 + STATUS_LINE_Y, 17
	jmp Textbox

StartMenu_PrintBugContestStatus:
	ld hl, wOptions1
	ld a, [hl]
	push af
	set NO_TEXT_SCROLL, [hl]
	call StartMenu_DrawBugContestStatusBox
	hlcoord 1, 5 + STATUS_LINE_Y
	ld de, .Balls
	rst PlaceString
	hlcoord 8, 5 + STATUS_LINE_Y
	ld de, wParkBallsRemaining
	lb bc, PRINTNUM_LEFTALIGN | 1, 2
	call PrintNum
	hlcoord 1, 1 + STATUS_LINE_Y
	ld de, .Caught
	rst PlaceString
	ld a, [wContestMonSpecies]
	and a
	ld de, .None
	jr z, .no_contest_mon
	ld [wNamedObjectIndex], a
	ld a, [wContestMonForm]
	ld [wNamedObjectIndex+1], a
	call GetPokemonName

.no_contest_mon
	hlcoord 8, 1 + STATUS_LINE_Y
	rst PlaceString
	ld a, [wContestMon]
	and a
	jr z, .skip_level
	hlcoord 1, 3 + STATUS_LINE_Y
	ld de, .Level
	rst PlaceString
	ld a, [wContestMonLevel]
	ld h, b
	ld l, c
	inc hl
	ld c, 3
	call Print8BitNumRightAlign

.skip_level
	pop af
	ld [wOptions1], a
	ret

.Caught:
	db "Caught@"
.Balls:
	db "Balls:@"
.None:
	db "None@"
.Level:
	db "Level@"
