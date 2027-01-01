; Everything the Chinese version adds to the ROM.

if DEF(ZH)

INCLUDE "zh/zh_charmap.inc"

DEF ZH_FIRST_BANK EQU $80
DEF ZH_GLYPH_BYTES EQU 24
DEF ZH_BANK_PAGES EQU 5
DEF ZH_BANK_GLYPHS EQU ZH_BANK_PAGES * 128
DEF ZH_FIRST_CODE EQU $0a

; ZhFont: a glyph is 12 rows of 2 bytes, its pixels in the high 12 bits
FOR n, (ZH_GLYPHS + ZH_BANK_GLYPHS - 1) / ZH_BANK_GLYPHS
	SECTION "Zh Font {d:n}", ROMX[$4000], BANK[ZH_FIRST_BANK + n]
	IF n == 0
ZhFont::
	ENDC
	DEF first = n * ZH_BANK_GLYPHS
	DEF count = ZH_GLYPHS - first
	IF count > ZH_BANK_GLYPHS
		DEF count = ZH_BANK_GLYPHS
	ENDC
	INCBIN "zh/zh_font.bin", first * ZH_GLYPH_BYTES, count * ZH_GLYPH_BYTES
ENDR

INCLUDE "zh/voice.asm"
INCLUDE "zh/render.asm"
INCLUDE "zh/keyboard.asm"
INCLUDE "zh/names.asm"
INCLUDE "zh/battle.asm"
INCLUDE "zh/dex.asm"
INCLUDE "zh/sign.asm"
INCLUDE "zh/box.asm"
INCLUDE "zh/zh_text.asm"

SECTION "Zh Probe High", ROMX
	db $a5

endc
