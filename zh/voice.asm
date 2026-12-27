; See zh/voice_constants.asm. The music is ZhUpdateMusic, beside _UpdateSound.

SECTION "Zh Voice", ROMX

_ZhVoice::
; Say track de. 0 marks the page being said as one that turns by itself.
	ld a, d
	or e
	jr nz, .say
	ld a, [wZhVoice]
	ld [wZhFlow], a
	ret

.say
	call GetJoypad ; the press that led here is not one that cuts this voice
	di
	gxa_has
	jr z, .done
	gxa GXA_CHANNEL1 + GXA_FADE, 0
	gxa GXA_CHANNEL1 + GXA_VOL, 256
	ld a, GXA_CHANNEL1 + GXA_TRACK
	ldh [rGXAINDEX], a
	ld a, e
	ldh [rGXALOW], a
	ld a, d
	ldh [rGXAHIGH], a
	gxa GXA_CHANNEL1 + GXA_CTRL, GXA_PLAY
	gxa GXA_GAMEVOL, ZH_UNDER_VOICE
	xor a
	ld [wZhGameVolume], a
	inc a ; TRUE
	ld [wZhVoice], a
.done
	reti

_ZhStopVoice::
; A short fade: cut off, it would click. ZhUpdateMusic sees it end.
	di
	gxa GXA_CHANNEL1 + GXA_FADE, 60
	gxa GXA_CHANNEL1 + GXA_VOL, 0
	ld a, 2
	ld [wZhVoice], a
	reti

_ZhResetSound::
; After a soft reset the emulator is still playing, and WRAM no longer says so.
	gxa GXA_CHANNEL0 + GXA_CTRL, GXA_STOP
	gxa GXA_CHANNEL1 + GXA_CTRL, GXA_STOP
	gxa GXA_GAMEVOL, 256
	ret

; A pack's title song begins in the opening and goes on into the main menu.

ZhOpeningSong::
; The song of the opening in e.
	ld de, MUSIC_TITLE
	di
	gxa_has
	ei
	ret nz
	ld e, MUSIC_CRYSTAL_OPENING
	ret

ZhTitleSongOn::
; z if a pack plays the title song.
	ld a, [wZhMusicOn]
	dec a
	ret nz
	ld a, [wZhMusic]
	cp MUSIC_TITLE
	ret z
	cp MUSIC_TITLE_XY
	ret

ZhTitleSongLeft::
; How many frames in de until a pack's song, about 87 seconds long, ends. Back from the menu it may have begun again.
	ld de, 86 * 60
	di
	ld a, GXA_CHANNEL0 + GXA_POS + 2
	ldh [rGXAINDEX], a
	ldh a, [rGXALOW]
	and a
	jr nz, .done
	ld a, GXA_CHANNEL0 + GXA_POS
	ldh [rGXAINDEX], a
	ldh a, [rGXALOW]
	ld c, a
	ldh a, [rGXAHIGH]
	ld b, a
	ld a, c
rept 4 ; 16 ms a frame
	srl b
	rra
endr
	ld c, a
	ld a, e
	sub c
	ld e, a
	ld a, d
	sbc b
	ld d, a
.done
	reti

ZhShowVersions::
; In the main menu, white on black: the translation's version, and that of the voice pack if there is one.
	ldh a, [hBGMapMode]
	push af
	xor a
	ldh [hBGMapMode], a ; until the letters and their colors go at once
	ld hl, .Palette
	ld de, wBGPals1 palette 1
	ld bc, 1 palettes
	ld a, BANK(.Palette)
	call FarCopyBytesToColorWRAM
	call SetDefaultBGPAndOBP
	call DelayFrame
	hlcoord 7, 10
	lb bc, 4, 13
	call ClearBox
	ld a, 1
	call ZhVersionsAttributes
	call .Place
	ld b, MAPS_COPY_USE_CUR_PAL_SETTING
	call SafeCopyTilemapAtOnce
	pop af
	ldh [hBGMapMode], a
	ret

.Palette:
	RGB 00, 00, 00
	RGB 00, 00, 00
	RGB 31, 31, 31
	RGB 31, 31, 31

.Place:
	hlcoord 7, 11
	ld de, .Translation
	rst PlaceString
	hlcoord 13, 11
	ld de, .Version
	rst PlaceString

	ld de, ZH_FIRST_VOICE
	di
	gxa_has
	jr z, .done
	ld hl, wStringBuffer1
	ld c, GXA_PACKVER
.loop
	ld a, c
	ldh [rGXAINDEX], a
	ldh a, [rGXALOW]
	call .Character
	jr nc, .end
	ldh a, [rGXAHIGH]
	call .Character
	jr nc, .end
	inc c
	inc c
	ld a, c
	cp GXA_PACKVER + 16
	jr nz, .loop
.end
	ei
	ld [hl], '@'
	hlcoord 7, 13
	ld de, .Voices
	rst PlaceString
	hlcoord 13, 13
	ld de, wStringBuffer1
	rst PlaceString
	ret

.done
	reti

.Character:
; Add the ASCII digit or point a to hl; nc if it is neither.
	sub $30
	cp 10
	jr c, .digit
	cp LOW($2e - $30)
	ld a, '.' - '0'
	jr z, .digit
	and a
	ret
.digit
	add '0'
	ld [hli], a
	scf
	ret

.Translation: db "Translation@"
.Voices: db "Voice Pack@"
.Version: rawchar "{ZH_VERSION}@"

ZhHideVersions::
	hlcoord 7, 10
	lb bc, 4, 13
	ld a, '<BLACK>'
	call FillBoxWithByte
	xor a
	call ZhVersionsAttributes
	ld b, MAPS_COPY_USE_CUR_PAL_SETTING
	jmp SafeCopyTilemapAtOnce

ZhVersionsAttributes:
	hlcoord 7, 10, wAttrmap
	lb bc, 4, 13
	jmp FillBoxWithByte
