if DEF(ZH)

SECTION "Zh State", WRAM0

; Where the last character ended when it stopped in the middle of a tile, so the next one can go on from there.
wZhNextCoord:: dw
wZhHalfChar:: dw ; first byte 0: nothing to go on from
wZhHalfTile:: db ; the tile it left at wZhNextCoord - 1
wZhFreshTop:: db ; the half-empty tiles, if nothing else shows them; 0: must not be changed
wZhFreshBottom:: db

wZhKey:: ds 4
wZhReuse:: db ; the tile to draw over instead of taking a new one, or 0
wZhFresh:: db ; the tile ZhGetTile drew, or 0 if it was there already
wZhOpaque:: db ; as hRequestOpaque1bpp when the font was loaded
wZhName:: ds 2 * 5 + 1 ; what ZhFindName found
wZhHudShown:: db ; on the battle screen: 1 + the cells of the names that no box covers. See zh/battle.asm
wZhLongAnim:: db ; whether the last picture's animation needs the tiles of the names in battle
wZhEvolvedInBank1:: db ; whether the evolution began on a screen with its text in bank 1. See TryToEvolve
wZhPoolFail:: db ; how often the pool had no tile left
wZhKeepShown:: db ; whether ZhCollect leaves the tiles alone that the LCD still shows
wZhLateHalf:: db ; whether a half-empty column is left undrawn until its other half is there
wZhFlow:: db ; whether the page turns by itself after its voice
wZhSignLeft:: db ; the first column with text on a place's sign, and how many there are
wZhSignColumns:: db

; See zh/keyboard.asm.
wZhTyped:: ds 6 + 1 ; the pinyin typed so far
wZhTypedLength:: db
wZhFirst:: dw ; the first character it may stand for, and how many there are
wZhFound:: dw
wZhPage:: dw ; how many of them come before those shown
wZhKeyRow:: db ; where the cursor was when the last letter was typed
wZhKeyColumn:: db
wZhRedraw:: db
wZhShown:: ds 1 + 2 + 1 ; one of them as a name
wZhKeyboard:: db ; 0: letters, 1: pinyin. ZH_OTHER_KEYBOARD_F: leave it for the other one
wZhChosen:: ds 2 * 5 ; the characters chosen so far

; See ZhEnterBank1.
wZhBank1:: db ; 0, or what to add to the high byte of wZhPool0-3
wZhLowStart:: db ; the tiles below $80 that text may use, none if the end is 0
wZhLowEnd:: db
wZhHighStart:: db ; the first from $80 on
wZhWindows:: dw ; wWindowStackPointer when it began

; See zh/summary.asm.
wZhSummary:: db ; 1 on the summary screen, 2 when the picture's animation has the descriptions' tiles, or ZH_SCREEN_*
wZhSummaryRow:: ds SCREEN_WIDTH ; the row below the screen, which SCY brings into view


; See zh/voice.asm. Up to wOptions3, so that a new game does not clear it.
SECTION "Zh Sound", WRAM0[$cff0 - 5]

wZhVoice:: db ; 1 while a voice is playing, 2 while it fades out
wZhGameVolume:: db ; the game's own volume on its way back after a voice, or 0
wZhMusic:: db ; the song ZhUpdateMusic saw last
wZhMusicOn:: db ; whether a pack plays it, and the game must not
wZhMusicVolume:: db ; as in wVolume
	assert @ == wOptions3


SECTION "Zh Marks", WRAM0, ALIGN[8]

wZhMark:: ds $80 ; for ZhCollect: tiles $80-$ff that are in use


SECTION "Zh Pool", WRAMX, BANK[2], ALIGN[8]

; What each tile shows, indexed by tile id. The first byte is 0 for a free tile.
; column 0 of a character: b | row, c,       0,  0      row: bit 7 set for the lower tile
; column 2:                b | row, c & $7f, 0,  0
; two sharing a tile:      b | row, c,       b2, c2
; the same, half empty:    b | row, c,       $ff, 0
; a letter:                1,       char,    0,  0
; one that began in a half column is like a character whose b is 1
wZhPool0:: ds $100
wZhPool1:: ds $100
wZhPool2:: ds $100
wZhPool3:: ds $100

wZhScreenPool:: ds 4 * $100 ; the same for bank 1. See also ZhSetPoolAside
wZhScreenMark:: ds $100
wZhIndex:: ds $100 ; where ZhFindTile looks first: by ZhHash, 0, the only tile with it, or ZH_SEVERAL

wZhTile:: ds TILE_1BPP_SIZE
wZhGlyphs:: ; the two characters read last
	ds 2 ; code
	ds 24
	ds 2
	ds 24
wZhGlyphSlot:: db ; which of them was used last
wZhPoolNext:: db
wZhIndexed:: db ; 1 + wZhBank1 of the pool that wZhIndex is about, or 0 if it has to be made anew
wZhHudNext:: db ; wZhPoolNext while a name in battle is drawn
wZhCells:: ds 2 * 32 ; a row of the map that the LCD shows: tiles, then attributes. See ZhMarkShown

endc
