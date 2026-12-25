; Rows in the window, except for PINK_EXP and PINK_TYPES_Y (a sprite's y)
if DEF(ZH)
DEF PINK_NAME EQU 2
DEF PINK_SPECIES EQU 4
DEF PINK_TYPES EQU 5
DEF PINK_TYPES_Y EQU 74
DEF PINK_OT EQU 7
DEF PINK_OT_NAME EQU 5
DEF PINK_ID EQU 8
DEF PINK_EXP EQU 14
else
DEF PINK_NAME EQU 1
DEF PINK_SPECIES EQU 2
DEF PINK_TYPES EQU 3
DEF PINK_TYPES_Y EQU 76
DEF PINK_OT EQU 4
DEF PINK_OT_NAME EQU 4
DEF PINK_ID EQU 5
DEF PINK_EXP EQU 13
endc

SummaryScreen_PinkPage:
	ld a, SUMMARY_TILE_OAM_EXP_TITLE
	call SummaryScreen_UpdateTabTitle
	; Place pokerus
	ld a, [wTempMonPokerusStatus]
	and POKERUS_MASK
	jr z, .pokerusDone
	ld e, SUMMARY_TILE_POKERUS
	cp POKERUS_CURED
	jr nz, .placePokerus
	assert SUMMARY_TILE_POKERUS + 1 == SUMMARY_TILE_POKERUS_CURED
	inc e
.placePokerus
	hlbgcoord 0, PINK_ID, wSummaryScreenWindowBuffer
	ld [hl], e
	hlbgcoord 16, PINK_ID, wSummaryScreenWindowBuffer
	ld [hl], SUMMARY_PAL_SHINY_POKERUS
.pokerusDone
	; Place shiny
	ld bc, wTempMonShiny
	farcall CheckShininess
	jr nc, .shinyDone
	hlbgcoord 10, 0, wSummaryScreenWindowBuffer
	ld [hl], '<SHINY>'
	hlbgcoord 16 + 10, 0, wSummaryScreenWindowBuffer
	ld [hl], SUMMARY_PAL_SHINY_POKERUS
.shinyDone
	ld a, [wTextboxFlags]
	set USE_BG_MAP_WIDTH_F, a
	ld [wTextboxFlags], a

	; Place dex number
	ld a, [wCurPartySpecies]
	ld [wTempSpecies], a
	ld [wCurSpecies], a
	ld c, a
	ld a, [wCurForm]
	ld b, a
	call GetPokedexNumber
	ld d, b
	ld e, c
	hlbgcoord 0, 0, wSummaryScreenWindowBuffer
	ld a, '№'
	ld [hli], a
if DEF(ZH)
	push bc
	push de
	ld a, '.'
	push hl
	farcall ZhLetterTile
	pop hl
	pop de
	pop bc
else
	ld a, '.'
endc
	ld [hli], a
	lb bc, PRINTNUM_LEADINGZEROS | 2, 3
	call PrintNumFromReg ; sets de

	; Place name
	ld hl, wTempMonNickname
	call CopyNickname
	hlbgcoord 0, PINK_NAME, wSummaryScreenWindowBuffer
	rst PlaceString
	hlbgcoord 1, PINK_SPECIES, wSummaryScreenWindowBuffer
	ld a, '/'
	ld [hli], a
	push hl
	call GetPartyPokemonName
	pop hl
	rst PlaceString

	; Place ball
	hlbgcoord 8, PINK_TYPES, wSummaryScreenWindowBuffer
	ld a, SUMMARY_TILE_BALL_SIDE_BORDER
	ld [hli], a
	ld a, SUMMARY_TILE_BALL
	ld [hli], a
	ld a, SUMMARY_TILE_BALL_SIDE_BORDER
	ld [hli], a

	hlbgcoord 25, PINK_TYPES, wSummaryScreenWindowBuffer
	ld a, SUMMARY_PAL_POKEBALL
	ld [hli], a

	hlbgcoord 26, PINK_TYPES, wSummaryScreenWindowBuffer
	ld [hl], OAM_XFLIP | SUMMARY_PAL_SIDE_WINDOW

	ld hl, .BallSprites
	ld bc, 8
	ld de, wSummaryScreenOAMSprite12
	rst CopyBytes

	ld hl, .StatusSprites
	ld bc, 8
	ld de, wSummaryScreenOAMSprite14
	rst CopyBytes

	ld c, 4
	call DelayFrames

	ld d, 0 | 8
	ld a, [wBaseType1]
	lb bc, 72, PINK_TYPES_Y
	ld hl, wSummaryScreenOAMSprite04
	call SummaryScreen_PlaceTypeOBJ
	debgcoord 0, PINK_TYPES, wSummaryScreenWindowBuffer
	call SummaryScreen_PlaceTypeBG

	; Place types
	ld a, [wBaseType1]
	ld e, a
	ld a, [wBaseType2]
	cp e
	jr z, .doneTypes
	ld d, 1 | 8
	lb bc, 104, PINK_TYPES_Y
	ld hl, wSummaryScreenOAMSprite08
	call SummaryScreen_PlaceTypeOBJ
	debgcoord 4, PINK_TYPES, wSummaryScreenWindowBuffer
	call SummaryScreen_PlaceTypeBG

.doneTypes
	call .PlaceOTInfo
	ld a, [wTextboxFlags]
	res USE_BG_MAP_WIDTH_F, a
	ld [wTextboxFlags], a
	hlcoord 9, 8
	ld de, SCREEN_WIDTH
	ld b, 10

	ld de, .ExpPointStr
	hlcoord 1, PINK_EXP
	rst PlaceString
	hlcoord 12, PINK_EXP
	lb bc, 3, 7
	ld de, wTempMonExp
	call PrintNum
	call .CalcExpToNextLevel
	hlcoord 12, PINK_EXP + 2
	lb bc, 3, 7
	ld de, wExpToNextLevel
	call PrintNum
	ld de, .LevelUpStr
	hlcoord 1, PINK_EXP + 2
	rst PlaceString
if !DEF(ZH)
	ld de, .ToStr
	hlcoord 13, 17
	rst PlaceString
endc
	hlcoord 16, 17
	call .PrintNextLevel
	hlcoord 3, 17
	ld a, [wTempMonLevel]
	ld b, a
	ld de, wTempMonExp + 2
	farcall FillInExpBar
	hlcoord 1, 17
	ld a, '<XP1>'
	ld [hli], a
	ld [hl], '<XP2>'
	hlcoord 10, 17
	ld [hl], '<XPEND>'

	ld hl, .PinkPalettes
	ld bc, 1 palettes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_LOWER_WINDOW
	rst CopyBytes
	ld bc, 1 palettes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_SIDE_WINDOW
	rst CopyBytes
	ld bc, 1 palettes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_SHINY_POKERUS
	rst CopyBytes

	ld hl, CaughtBallPals
	ld bc, 2 colors
	ld a, [wTempMonCaughtBall]
	and CAUGHT_BALL_MASK
	rst AddNTimes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_POKEBALL
	farjp LoadPalette_White_Col1_Col2_Black

.PrintNextLevel:
	ld a, [wTempMonLevel]
	push af
	cp MAX_LEVEL
	jr z, .atMaxLevel
	inc a
	ld [wTempMonLevel], a
.atMaxLevel
	call PrintLevel
	pop af
	ld [wTempMonLevel], a
	ret

.CalcExpToNextLevel:
	ld a, [wTempMonLevel]
	cp MAX_LEVEL
	jr z, .AlreadyAtMaxLevel
	inc a
	ld d, a
	farcall CalcExpAtLevel
	ld hl, wTempMonExp + 2
	ldh a, [hQuotient + 2]
	sub [hl]
	dec hl
	ld [wExpToNextLevel + 2], a
	ldh a, [hQuotient + 1]
	sbc [hl]
	dec hl
	ld [wExpToNextLevel + 1], a
	ldh a, [hQuotient]
	sbc [hl]
	ld [wExpToNextLevel], a
	ret

.AlreadyAtMaxLevel:
	ld hl, wExpToNextLevel
	xor a
	ld [hli], a
	ld [hli], a
	ld [hl], a
	ret

.PlaceOTInfo:
	; for rental mons, replace the whole thing with "Rental #mon"
	farcall BT_InRentalMode
	hlbgcoord 0, PINK_OT, wSummaryScreenWindowBuffer
	jr nz, .not_rental_mon
	ld de, .Rental_OT
	rst PlaceString
	ret

.not_rental_mon
	ld de, .OTStr
	rst PlaceString
	ld de, .IDStr
	hlbgcoord 2, PINK_ID, wSummaryScreenWindowBuffer
	rst PlaceString
	hlbgcoord 5, PINK_ID, wSummaryScreenWindowBuffer
	lb bc, PRINTNUM_LEADINGZEROS | 2, 5
	ld de, wTempMonID
	call PrintNum
	ld hl, wTempMonOT
	call CopyNickname
	hlbgcoord PINK_OT_NAME, PINK_OT, wSummaryScreenWindowBuffer
	rst PlaceString
	ret

.PinkPalettes:
INCLUDE "gfx/stats/pink_page.pal"

.BallSprites:
	db PINK_TYPES_Y - 8, 144, SUMMARY_TILE_OAM_BALL_TOP_BORDER, OAM_YFLIP
	db PINK_TYPES_Y + 8, 144, SUMMARY_TILE_OAM_BALL_TOP_BORDER, 0

.StatusSprites:
	db 31, 120, SUMMARY_TILE_OAM_STATUS + 0, 5
	db 31, 128, SUMMARY_TILE_OAM_STATUS + 1, 5

.OTStr:
if DEF(ZH)
	db "OT/@"
else
	text "OT/"
	done
endc

.IDStr
	text "<ID>№."
	done

.Rental_OT:
if DEF(ZH)
	db "Rental #mon@"
else
	text  "Rental"
	next1 "  #mon"
	done
endc

.ExpPointStr:
	db "Exp.Points@"

.LevelUpStr:
	db "Level Up@"

.ToStr:
	db "to@"

CopyNickname:
	ld de, wStringBuffer1
	ld bc, MON_NAME_LENGTH
	push de
	rst CopyBytes
	pop de
	ret
