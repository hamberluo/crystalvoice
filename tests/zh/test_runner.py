from conftest import to_bedroom
from gbrun import Runner
from PIL import Image


def test_boots_to_bedroom(rom_en, tmp_path):
    with Runner(rom_en) as r:
        to_bedroom(r, preset=None)
        r.shot(tmp_path / "a.png")
        image = Image.open(tmp_path / "a.png")
        assert image.size == (160, 144)
        assert len(image.convert("RGB").getcolors()) > 4
        red, _, blue = image.convert("RGB").getpixel((40, 80))
        assert red > blue  # the wooden floor
        assert r.info() == {"rom_size": 0x200000, "mbc_type": 0x103}
        assert len(r.vram()) == 0x4000 and len(r.oam()) == 160


def test_rom_byte_restores_the_bank(rom_en):
    data = rom_en.read_bytes()
    with Runner(rom_en) as r:
        r.wait(300)
        before = r.read_at(-1, 0x4000, 16)
        assert before != data[0x35 * 0x4000:][:16]
        assert r.rom_byte(0x35, 0x4123) == data[0x35 * 0x4000 + 0x123]
        assert r.read_at(-1, 0x4000, 16) == before


def test_save_file_is_not_written(rom_en, tmp_path):
    sav = tmp_path / "with space.sav"
    sav.write_bytes(b"\xff" * 0x8000)
    with Runner(rom_en, sav) as r:
        assert r.save()[:0x100] == b"\xff" * 0x100
        to_bedroom(r, preset=None)
    assert sav.read_bytes() == b"\xff" * 0x8000
