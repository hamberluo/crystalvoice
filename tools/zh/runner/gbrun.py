"""Drives gbrun: runs a ROM without a window, presses buttons, reads the screen and memory."""
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

GBRUN = Path(__file__).with_name("gbrun")


def load_symbols(path):
    symbols = {}
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and ":" in parts[0]:
            bank, addr = parts[0].split(":")
            symbols[parts[1]] = (int(bank, 16), int(addr, 16))
    return symbols


class Runner:
    def __init__(self, rom, sav=None):
        self.symbols = load_symbols(Path(rom).with_suffix(".sym"))
        self.tmp = tempfile.TemporaryDirectory()
        args = [GBRUN, rom]
        if sav:
            args.append(shutil.copy(sav, Path(self.tmp.name) / "game.sav"))
        self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self._reply()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.proc.stdin.close()
        self.proc.stdout.close()
        self.proc.wait()
        self.tmp.cleanup()

    def _reply(self):
        line = self.proc.stdout.readline().strip()
        if not line:
            raise RuntimeError(f"gbrun stopped (exit {self.proc.wait()}), see stderr")
        return b"" if line == "-" else bytes.fromhex(line)

    def _do(self, *args):
        self.proc.stdin.write("\t".join(map(str, args)) + "\n")
        self.proc.stdin.flush()
        return self._reply()

    def wait(self, frames):
        self._do("wait", frames)

    def press(self, button, times=1):
        self._do("press", button, times)

    def hold(self, button=""):
        """Keeps a button (or "a+b") down until the next press or hold; no button lets go."""
        self._do("hold", button)

    def image(self):
        raw = self._do("shot")
        rgb = bytearray()
        for (c,) in struct.iter_unpack("<H", raw):
            rgb += bytes(((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3))  # mGBA: red lowest
        return Image.frombytes("RGB", (160, 144), bytes(rgb))

    def shot(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.image().save(path)

    def vram(self):
        return self._do("vram")

    def oam(self):
        return self._do("oam")

    def read_at(self, bank, addr, n=1):
        """bank -1 is the one mapped now."""
        return self._do("read", bank, addr, n)

    def read(self, symbol, n=1):
        return self.read_at(*self.symbols[symbol], n)

    def write_at(self, bank, addr, data):
        """Changes RAM or this run's copy of the ROM."""
        self._do("write", bank, addr, bytes(data).hex())

    def write(self, symbol, data):
        self.write_at(*self.symbols[symbol], data)

    def rom_byte(self, bank, addr):
        return self._do("rombyte", bank, addr)[0]

    def gxa(self, register):
        """A register of the external audio (../gba-gxa/SPEC.md)."""
        return int.from_bytes(self._do("gxa", register), "little")

    def save(self):
        return self._do("save")

    def info(self):
        rom_size, mbc_type = struct.unpack("<II", self._do("info"))
        return {"rom_size": rom_size, "mbc_type": mbc_type}
