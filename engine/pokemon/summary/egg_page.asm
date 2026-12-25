if DEF(ZH)
DEF EGG_NAME EQU 2
DEF EGG_OT EQU 5
DEF EGG_STATUS EQU 14
else
DEF EGG_NAME EQU 1
DEF EGG_OT EQU 4
DEF EGG_STATUS EQU 13
endc

SummaryScreen_Egg:
	ld a, SUMMARY_TILE_OAM_EGG_TITLE
	call SummaryScreen_UpdateTabTitle

	ld a, ' '
	hlcoord 11, 0
	ld [hl], a
	hlcoord 19, 0
	ld [hl], a

	ld a, 240
	ld hl, wSummaryScreenOAMSprite00YCoord
	ld [hl], a
	ld hl, wSummaryScreenOAMSprite01YCoord
	ld [hl], a
	ld hl, wSummaryScreenOAMSprite02YCoord
	ld [hl], a
	ld hl, wSummaryScreenOAMSprite03YCoord
	ld [hl], a

if DEF(ZH)
	ld hl, wTextboxFlags
	set USE_BG_MAP_WIDTH_F, [hl]
endc
	ld de, .NoString
	hlbgcoord 0, 0, wSummaryScreenWindowBuffer
	rst PlaceString
	ld de, .EggString
	hlbgcoord 0, EGG_NAME, wSummaryScreenWindowBuffer
	rst PlaceString
	ld de, .OTString
	hlbgcoord 0, EGG_OT, wSummaryScreenWindowBuffer
	rst PlaceString
	ld de, .IDString
	hlbgcoord 2, EGG_OT + 1, wSummaryScreenWindowBuffer
	rst PlaceString

if DEF(ZH)
	ld hl, wTextboxFlags
	res USE_BG_MAP_WIDTH_F, [hl]
endc

	ld a, [wTempMonHappiness] ; egg status
	ld de, .SoonString
	cp $6
	jr c, .picked
	ld de, .CloseString
	cp $b
	jr c, .picked
	ld de, .MoreTimeString
	cp $29
	jr c, .picked
	ld de, .ALotMoreTimeString
.picked
	hlcoord 1, EGG_STATUS
	rst PlaceString

	ld hl, .EggPalettes
	ld bc, 1 palettes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_LOWER_WINDOW
	rst CopyBytes
	ld bc, 1 palettes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_SIDE_WINDOW
	rst CopyBytes
	ld bc, 1 palettes
	ld de, wSummaryScreenPals palette SUMMARY_PAL_SHINY_POKERUS
	rst CopyBytes

	ld a, [wCurPartySpecies]
	push af
	ld a, EGG
	ld [wCurPartySpecies], a
	hlcoord 0, 1
	call PrepMonFrontpic
	call .AnimateEgg
	pop af
	ld [wCurPartySpecies], a

	ld a, [wTempMonHappiness]
	cp 6
	ret nc
	ld de, SFX_2_BOOPS
	jmp PlaySFX

.EggPalettes:
INCLUDE "gfx/stats/egg_page.pal"

.NoString:
	text "№.???"
	done

if DEF(ZH)
.EggString:
	db "Egg@"

.OTString:
	db "OT/", "?????@"
else
.EggString:
	text "Egg"
	done

.OTString:
	text "OT/?????"
	done
endc

.IDString:
	text "<ID>№.?????"
	done

if DEF(ZH)
.SoonString:
	db "It's making sounds.", "<NEXT>", "It's going to hatch soon!@"

.CloseString:
	db "It moves around sometimes.", "<NEXT>", "It's close to hatching.@"

.MoreTimeString:
	db "Wonder what's inside?", "<NEXT>", "It needs more time, though.@"

.ALotMoreTimeString:
	db "This Egg needs", "<NEXT>", "a lot more time to hatch.@"
else
.SoonString:
	text "It's making sounds"
	next "inside. It's going"
	next "to hatch soon!"
	done

.CloseString:
	text "It moves around"
	next "sometimes. It's"
	next "close to hatching."
	done

.MoreTimeString:
	text "Wonder what's"
	next "inside? It needs"
	next "more time, though."
	done

.ALotMoreTimeString:
	text "This Egg needs a"
	next "lot more time to"
	next "hatch."
	done
endc

.AnimateEgg:
	call SummaryScreen_GetAnimationParam
	ret nc
	ld a, [wTempMonHappiness]
	ld e, $7
	cp 6
	jr c, .animate
	ld e, $8
	cp 11
	ret nc
.animate
	push de
	ld a, $1
	ld [wBoxAlignment], a
	call SummaryScreen_LoadTextboxSpaceGFX
	ld de, vTiles2 tile $00
	farcall PrepareAnimatedFrontpic
	pop de
	hlcoord 0, 1
	ld d, $0
	farcall LoadFrontpicAnim
	ld hl, wSummaryScreenFlags
	set SUMMARY_FLAGS_DO_ANIM_F, [hl]
	ret
