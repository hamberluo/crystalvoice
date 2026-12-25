#!/usr/bin/env python3
"""Tries the Chinese ROM on other libretro cores, for docs/zh/emulators.md.

usage: other_cores.py core.dylib rom.gbc outdir
Prints which ROM banks the core can read (a tiny 4 MB MBC3 ROM reads them and leaves the bytes in its save), then
plays opening -> bedroom -> save -> restart -> continue and writes a screenshot of each stage for a person to look at.
"""
import ctypes as C
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests/zh"))
from conftest import continue_game, save_in_game  # noqa: E402

BUTTONS = {"b": 0, "select": 2, "start": 3, "up": 4, "down": 5, "left": 6, "right": 7, "a": 8}
SAVE_RAM, RTC = 0, 1
BANKS = (0x01, 0x7F, 0x80, 0xC8, 0xFF)
PROBE = """
SECTION "entry", ROM0[$100]
	jp Start
	ds $150 - @, 0
Start:
	di
	ld a, $0a
	ld [$0000], a
	xor a
	ld [$4000], a
	ld hl, $a000
""" + "".join(f"\tld a, {b}\n\tld [$2000], a\n\tld a, [$4000]\n\tld [hli], a\n" for b in BANKS) + """
	jr @
""" + "".join(f'SECTION "bank {b}", ROMX[$4000], BANK[{b}]\n\tdb {b}\n' for b in BANKS)


class Game(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_char_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class Core:
    """The part of gbrun.Runner the helpers need."""

    def __init__(self, path):
        self.lib, self.keys, self.format, self.frame = C.CDLL(str(path)), 0, 0, None
        self.strings = C.create_string_buffer(tempfile.gettempdir().encode())
        kinds = {"environment": (C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p), self.on_env),
                 "video_refresh": (C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t), self.on_video),
                 "audio_sample": (C.CFUNCTYPE(None, C.c_int16, C.c_int16), lambda l, r: None),
                 "audio_sample_batch": (C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t), lambda d, n: n),
                 "input_poll": (C.CFUNCTYPE(None), lambda: None),
                 "input_state": (C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint), self.on_input)}
        self.callbacks = {name: kind(f) for name, (kind, f) in kinds.items()}
        for name, callback in self.callbacks.items():
            getattr(self.lib, f"retro_set_{name}")(callback)
        self.lib.retro_get_memory_data.restype = C.c_void_p
        self.lib.retro_get_memory_size.restype = C.c_size_t
        self.lib.retro_load_game.restype = C.c_bool
        self.lib.retro_init()

    def on_env(self, cmd, data):
        if cmd == 10:  # SET_PIXEL_FORMAT
            self.format = C.cast(data, C.POINTER(C.c_int))[0]
            return True
        if cmd == 3:  # GET_CAN_DUPE, which Gambatte insists on
            C.cast(data, C.POINTER(C.c_bool))[0] = True
            return True
        if cmd in (9, 31):  # the system and save directories
            C.cast(data, C.POINTER(C.c_void_p))[0] = C.addressof(self.strings)
            return True
        return False

    def on_video(self, data, w, h, pitch):
        if data:
            self.frame = C.string_at(data, pitch * h), w, h, pitch

    def on_input(self, port, device, index, button):
        return port == 0 and device == 1 and button < 16 and self.keys >> button & 1

    def load(self, rom, memory=()):
        self.rom = Path(rom).read_bytes()
        game = Game(str(rom).encode(), self.rom, len(self.rom), None)
        if not self.lib.retro_load_game(C.byref(game)):
            sys.exit("the core refused the ROM")
        for kind, data in memory:
            size = self.lib.retro_get_memory_size(kind)
            C.memmove(self.lib.retro_get_memory_data(kind), data, min(size, len(data)))

    def memory(self, kind):
        size = self.lib.retro_get_memory_size(kind)
        return C.string_at(self.lib.retro_get_memory_data(kind), size) if size else b""

    def wait(self, frames):
        for _ in range(frames):
            self.lib.retro_run()

    def press(self, button, times=1):
        for _ in range(times):
            self.keys = 1 << BUTTONS[button]
            self.wait(4)
            self.keys = 0
            self.wait(20)

    def shot(self, path):
        data, w, h, pitch = self.frame
        mode = {0: "BGR;15", 1: "BGRX", 2: "BGR;16"}[self.format]
        Image.frombytes("RGB", (w, h), data, "raw", mode, pitch).save(path)


def banks(core_path, tmp):
    asm, obj, rom = (Path(tmp) / f"probe.{ext}" for ext in ("asm", "o", "gbc"))
    asm.write_text(PROBE)
    subprocess.run(["rgbasm", "-o", obj, asm], check=True)
    subprocess.run(["rgblink", "-o", rom, obj], check=True)
    subprocess.run(["rgbfix", "-c", "-v", "-p", "0xff", "-k", "01", "-l", "0x33", "-m", "MBC3+TIMER+RAM+BATTERY", "-r", "3",
                    rom], check=True)
    core = Core(core_path)
    core.load(rom)
    core.wait(600)
    return core.memory(SAVE_RAM)[:len(BANKS)]


def play(core_path, rom, out):
    core = Core(core_path)
    core.load(rom)
    core.wait(600)
    for button, times, frames in (("start", 1, 200), ("start", 2, 200), ("a", 6, 100), ("start", 1, 60)):
        core.press(button, times)
        core.wait(frames)
    for i in range(40):  # as to_bedroom, which stops by reading the map instead
        core.press("a", 3)
        if i % 4 == 3:
            core.press("start")
        core.wait(60)
    core.press("b", 6)
    core.wait(60)
    core.shot(out / "1-bedroom.png")
    save_in_game(core)
    core.shot(out / "2-saved.png")
    return [(kind, core.memory(kind)) for kind in (SAVE_RAM, RTC)]


def resume(core_path, rom, out, memory):
    core = Core(core_path)
    core.load(rom, memory)
    core.lib.retro_reset()
    continue_game(core)
    core.shot(out / "3-continued.png")


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    core_path, rom, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        got = banks(core_path, tmp)
    for bank, byte in zip(BANKS, got):
        print(f"bank ${bank:02x}: read ${byte:02x} {'ok' if bank == byte else 'WRONG'}")
    resume(core_path, rom, out, play(core_path, rom, out))


if __name__ == "__main__":
    main()
