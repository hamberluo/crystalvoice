; Voices and music from outside the ROM, for emulators with GXA (the gba-gxa repository's SPEC.md, 1.3).
; Everywhere else the handshake fails and nothing here does anything.

DEF rGXAINDEX EQU $ff60 ; which register
DEF rGXALOW EQU $ff61
DEF rGXAHIGH EQU $ff62 ; writing it stores both bytes

DEF GXA_HANDSHAKE EQU $04
DEF GXA_GAMEVOL EQU $0a
DEF GXA_HAS EQU $0e
DEF GXA_PACKVER EQU $50 ; 16 bytes: the version of the pack HAS found
DEF GXA_MUSIC EQU $60
DEF GXA_CHANNEL0 EQU $10 ; music
DEF GXA_CHANNEL1 EQU $20 ; voice
DEF GXA_TRACK EQU $0
DEF GXA_CTRL EQU $2
DEF GXA_VOL EQU $4
DEF GXA_FADE EQU $6
DEF GXA_STATE EQU $8
DEF GXA_POS EQU $c ; milliseconds, the low half
DEF GXA_PLAY EQU 1
DEF GXA_LOOP EQU 2
DEF GXA_STOP EQU 3

; gxa register, value
; The game's volume while a voice speaks, of 256: -14.5 dB, so that the voice is some 17 dB above the music.
DEF ZH_UNDER_VOICE EQU 48

MACRO gxa
	ld a, \1
	ldh [rGXAINDEX], a
	ld a, LOW(\2)
	ldh [rGXALOW], a
	ld a, HIGH(\2)
	ldh [rGXAHIGH], a
ENDM

; Whether the emulator has GXA, and a pack with track de: nz if so. Interrupts must be off, or this one.
MACRO gxa_has
	gxa GXA_HANDSHAKE, $1234
	ldh a, [rGXALOW]
	cp LOW($1234 ^ $5847)
	jr nz, .no\@
	ldh a, [rGXAHIGH]
	cp HIGH($1234 ^ $5847)
	jr nz, .no\@
	ld a, GXA_HAS
	ldh [rGXAINDEX], a
	ld a, e
	ldh [rGXALOW], a
	ld a, d
	ldh [rGXAHIGH], a
	ldh a, [rGXALOW]
	and a
	jr .got\@
.no\@
	xor a
.got\@
ENDM

DEF ZH_FIRST_VOICE EQU 1000 ; FIRST in tools/zh/voice_pack.py

DEF ZH_VOICE EQU $4c ; in a text: say the track of the next two bytes. After the last glyph's first byte.
; Track 0: the sentence goes on, so the page turns by itself when it has been said
