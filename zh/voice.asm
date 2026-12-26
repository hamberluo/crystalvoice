; See zh/voice_constants.asm. The music is ZhUpdateMusic, beside _UpdateSound.

SECTION "Zh Voice", ROMX

_ZhVoice::
; Say track de.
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
	gxa GXA_GAMEVOL, 128
	ld a, TRUE
	ld [wZhVoice], a
.done
	ei
	ret

_ZhStopVoice::
; A short fade: cut off, it would click. ZhUpdateMusic sees it end.
	di
	gxa GXA_CHANNEL1 + GXA_FADE, 60
	gxa GXA_CHANNEL1 + GXA_VOL, 0
	ei
	ret

_ZhResetSound::
; After a soft reset the emulator is still playing, and WRAM no longer says so.
	gxa GXA_CHANNEL0 + GXA_CTRL, GXA_STOP
	gxa GXA_CHANNEL1 + GXA_CTRL, GXA_STOP
	gxa GXA_GAMEVOL, 256
	ret
