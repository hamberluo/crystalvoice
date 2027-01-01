; name lengths
DEF NAME_LENGTH        EQU 11
DEF PLAYER_NAME_LENGTH EQU 8
DEF BOX_NAME_LENGTH    EQU 9
DEF MON_NAME_LENGTH    EQU 11
DEF MOVE_NAME_LENGTH   EQU 13
DEF ITEM_NAME_LENGTH   EQU 13
DEF TRAINER_CLASS_NAME_LENGTH EQU 13

; see home/text.asm
DEF BORDER_WIDTH   EQU 2
DEF TEXTBOX_WIDTH  EQU SCREEN_WIDTH
DEF TEXTBOX_INNERW EQU TEXTBOX_WIDTH - BORDER_WIDTH
DEF TEXTBOX_HEIGHT EQU 6
DEF TEXTBOX_INNERH EQU TEXTBOX_HEIGHT - BORDER_WIDTH
DEF TEXTBOX_X      EQU 0
DEF TEXTBOX_INNERX EQU TEXTBOX_X + 1
DEF TEXTBOX_Y      EQU SCREEN_HEIGHT - TEXTBOX_HEIGHT
DEF TEXTBOX_INNERY EQU TEXTBOX_Y + 2

; see gfx/frames/*.png
DEF TEXTBOX_FRAME_TILES EQU 8

; PrintNum bit flags
	const_def 4
	const PRINTNUM_DELAY_F        ; 4
	const PRINTNUM_MONEY_F        ; 5
	const PRINTNUM_LEFTALIGN_F    ; 6
	const PRINTNUM_LEADINGZEROS_F ; 7

; PrintNum arguments (see engine/math/print_num.asm)
DEF PRINTNUM_DELAY        EQU 1 << PRINTNUM_DELAY_F
DEF PRINTNUM_MONEY        EQU 1 << PRINTNUM_MONEY_F
DEF PRINTNUM_LEFTALIGN    EQU 1 << PRINTNUM_LEFTALIGN_F
DEF PRINTNUM_LEADINGZEROS EQU 1 << PRINTNUM_LEADINGZEROS_F

; the first of the 17 tiles in bank 1 of each name in battle; one of the foe's, the tile of ':', is never used
DEF ZH_HUD_ENEMY EQU $b3
DEF ZH_HUD_PLAYER EQU $c4
DEF ZH_BATTLE_FRAMES EQU ZH_HUD_ENEMY - $80 ; the tiles from $80 on for the foe's animation

; what a name begins with that was typed in pinyin, and how many such bytes there are. No other name does. See zh/keyboard.asm
DEF ZH_SAVED EQU '<PHONE>'
DEF ZH_SAVED_FIRSTS EQU 4
DEF ZH_OTHER_KEYBOARD_F EQU 7 ; in wZhKeyboard

; the tiles of a place's sign that show its name. Below $e0 are the steps of people on the map. See zh/sign.asm
DEF ZH_SIGN_TILES EQU $e0
DEF ZH_FLY_MASK_TILE EQU $18 ; behind the icon on the fly map
DEF ZH_SIGN_MAX_COLUMNS EQU 11 ; of two tiles

; in wZhSummary: screens that take all the tiles, whatever is below them
DEF ZH_SCREEN_POKEDEX EQU 3
DEF ZH_SCREEN_CARD EQU 4
