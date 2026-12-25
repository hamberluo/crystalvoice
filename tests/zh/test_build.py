import hashlib
import subprocess
import sys
from pathlib import Path

from conftest import ROOT
from gbrun import Runner, load_symbols

BASELINE = Path(__file__).with_name("baseline.sha1").read_text().strip()


def test_header(rom_zh):
    data = rom_zh.read_bytes()
    assert len(data) == 0x400000
    assert (data[0x147], data[0x148]) == (0x10, 0x07)  # MBC3+TIMER+RAM+BATTERY, 256 banks


def test_high_banks(rom_zh):
    with Runner(rom_zh) as r:
        assert r.info() == {"rom_size": 0x400000, "mbc_type": 0x103}
        glyph = (ROOT / "build/zh/zh/zh_font.bin").read_bytes()[:24]
        assert bytes(r.rom_byte(0x80, 0x4000 + i) for i in range(24)) == glyph
        assert r.rom_byte(0xFF, 0x4000) == 0xA5


def test_english_rom_unchanged(rom_en):
    # The title screen carries the year of the last commit, so the baseline holds for YEAR=2026 only.
    assert hashlib.sha1(rom_en.read_bytes()).hexdigest() == BASELINE, \
        "if the year is not 2026: rm gfx/title/version.2bpp*, make YEAR=2026"


def sram_symbols(rom):
    return {n: a for n, a in load_symbols(rom.with_suffix(".sym")).items() if 0xA000 <= a[1] < 0xC000}


def test_sram_layout_same(rom_en, rom_zh):
    assert len(sram_symbols(rom_en)) > 50
    assert sram_symbols(rom_en) == sram_symbols(rom_zh)


def test_overlay(tmp_path):
    def overlay(check=True):
        return subprocess.run([sys.executable, ROOT / "tools/zh/overlay.py", "--out", tmp_path / "o"], check=check,
                              capture_output=True, text=True)

    overlay()
    copy, built = tmp_path / "o/main.asm", tmp_path / "o/main.o"
    assert copy.read_bytes() == (ROOT / "main.asm").read_bytes()
    mtime = copy.stat().st_mtime_ns
    built.write_text("kept")
    overlay()
    assert copy.stat().st_mtime_ns == mtime
    assert built.exists()
    copy.write_text("edited")
    overlay()
    assert copy.read_bytes() == (ROOT / "main.asm").read_bytes()

    # a file the source no longer has must stop the build, not be used silently
    (tmp_path / "o/gone.asm").write_text("")
    manifest = tmp_path / "o/.overlay"
    manifest.write_text(manifest.read_text() + "gone.asm\n")
    result = overlay(check=False)
    assert result.returncode != 0 and "gone.asm" in result.stderr


def test_failed_bank_check_fails_again(rom_zh, tmp_path):
    # with 129 banks allowed, bank $ff is out of range; the first failure must not leave a ROM that looks finished
    for _ in range(2):
        result = subprocess.run(["make", "-C", ROOT / "build/zh", "zh-rom", "BANKS=129", f"ROM_NAME={tmp_path}/x"],
                                capture_output=True, text=True)
        assert result.returncode != 0
        assert "unknown ROM bank" in result.stderr


def test_zh_goal_stands_alone():
    result = subprocess.run(["make", "-n", "crystal", "zh"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode != 0 and "on its own" in result.stderr
