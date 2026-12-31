FontTiles::
	table_width 114 * TILE_1BPP_SIZE
if DEF(ZH) ; the same Lv in every font, with a gap before the number, which some fonts begin at the very left
DEF LV_TILE EQU ('<LV>' - 'A') * TILE_1BPP_SIZE
MACRO lv_tile
	db %10000000
	db %10000000
	db %10001010
	db %10001010
	db %10001010
	db %10001010
	db %11100100
	db %00000000
ENDM
FontNormal:
INCBIN "gfx/font/normal.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/normal.1bpp", LV_TILE + TILE_1BPP_SIZE
FontNarrow:
INCBIN "gfx/font/narrow.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/narrow.1bpp", LV_TILE + TILE_1BPP_SIZE
FontBold:
INCBIN "gfx/font/bold.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/bold.1bpp", LV_TILE + TILE_1BPP_SIZE
FontItalic:
INCBIN "gfx/font/italic.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/italic.1bpp", LV_TILE + TILE_1BPP_SIZE
FontSerif:
INCBIN "gfx/font/serif.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/serif.1bpp", LV_TILE + TILE_1BPP_SIZE
FontMICR:
INCBIN "gfx/font/micr.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/micr.1bpp", LV_TILE + TILE_1BPP_SIZE
FontChicago:
INCBIN "gfx/font/chicago.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/chicago.1bpp", LV_TILE + TILE_1BPP_SIZE
FontUnown:
INCBIN "gfx/font/unown.1bpp", 0, LV_TILE
	lv_tile
INCBIN "gfx/font/unown.1bpp", LV_TILE + TILE_1BPP_SIZE
else
FontNormal:
INCBIN "gfx/font/normal.1bpp"
FontNarrow:
INCBIN "gfx/font/narrow.1bpp"
FontBold:
INCBIN "gfx/font/bold.1bpp"
FontItalic:
INCBIN "gfx/font/italic.1bpp"
FontSerif:
INCBIN "gfx/font/serif.1bpp"
FontMICR:
INCBIN "gfx/font/micr.1bpp"
FontChicago:
INCBIN "gfx/font/chicago.1bpp"
FontUnown:
INCBIN "gfx/font/unown.1bpp"
endc
	assert_table_length NUM_FONTS

FontCommon:
INCBIN "gfx/font/common.1bpp"
TextboxSpaceGFX::
INCBIN "gfx/font/space.vwf.1bpp"

Frames:
	table_width TEXTBOX_FRAME_TILES * TILE_1BPP_SIZE
INCBIN "gfx/frames/1.1bpp"
INCBIN "gfx/frames/2.1bpp"
INCBIN "gfx/frames/3.1bpp"
INCBIN "gfx/frames/4.1bpp"
INCBIN "gfx/frames/5.1bpp"
INCBIN "gfx/frames/6.1bpp"
INCBIN "gfx/frames/7.1bpp"
INCBIN "gfx/frames/8.1bpp"
INCBIN "gfx/frames/9.1bpp"
INCBIN "gfx/frames/10.1bpp"
INCBIN "gfx/frames/11.1bpp"
INCBIN "gfx/frames/12.1bpp"
INCBIN "gfx/frames/13.1bpp"
INCBIN "gfx/frames/14.1bpp"
INCBIN "gfx/frames/15.1bpp"
INCBIN "gfx/frames/16.1bpp"
INCBIN "gfx/frames/17.1bpp"
INCBIN "gfx/frames/18.1bpp"
INCBIN "gfx/frames/19.1bpp"
INCBIN "gfx/frames/20.1bpp"
	assert_table_length NUM_FRAMES

BattleExtrasGFX:
INCBIN "gfx/battle/hpexpbars.2bpp.lzp"

ShinyIconGFX:
INCBIN "gfx/stats/shiny.2bpp"

SummaryStatusIconGFX:
if DEF(ZH)
INCBIN "gfx/stats/status-summary_zh.2bpp"
else
INCBIN "gfx/stats/status-summary.2bpp"
endc

StatusIconGFX:
if DEF(ZH)
INCBIN "gfx/battle/status_zh.2bpp"
else
INCBIN "gfx/battle/status.2bpp"
endc

EnemyStatusIconGFX:
if DEF(ZH)
INCBIN "gfx/battle/status-enemy_zh.2bpp"
else
INCBIN "gfx/battle/status-enemy.2bpp"
endc

TypeIconGFX:
	table_width 4 * TILE_1BPP_SIZE
if DEF(ZH)
INCBIN "gfx/battle/types_zh.1bpp"
else
INCBIN "gfx/battle/types.1bpp"
endc
	assert_table_length NUM_TYPES + 1

CategoryIconGFX:
	table_width 2 tiles
INCBIN "gfx/battle/categories.2bpp"
	assert_table_length NUM_CATEGORIES

PaintingFrameGFX:
INCBIN "gfx/signs/painting.2bpp"
