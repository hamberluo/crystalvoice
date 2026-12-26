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
	gxa GXA_GAMEVOL, 96 ; -8.5 dB
	ld a, TRUE
	ld [wZhVoice], a
.done
	reti

_ZhStopVoice::
; A short fade: cut off, it would click. ZhUpdateMusic sees it end.
	di
	gxa GXA_CHANNEL1 + GXA_FADE, 60
	gxa GXA_CHANNEL1 + GXA_VOL, 0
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
