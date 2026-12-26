import csv

import pytest
from PIL import Image, ImageDraw, ImageFont

import font
from conftest import ROOT

HANZI = [chr(c) for c in range(0x4E00, 0x9FA6)]


def test_codes():
    table = font.Table(HANZI[:font.CAPACITY])
    codes = [table.encode(c) for c in table.chars]
    assert font.CAPACITY == 66 * 128 == len(set(codes))
    assert all(0x0A <= a <= 0x4C and 0x80 <= b <= 0xFF for a, b in codes)
    assert table.chars == sorted(table.chars) and codes == sorted(codes)
    assert codes[0] == b"\x0a\x80" and codes[128] == b"\x0b\x80"


def test_too_many_characters():
    with pytest.raises(ValueError, match="8449"):
        font.Table(HANZI[:font.CAPACITY + 1])


def test_missing_glyphs_are_named(tmp_path):
    with pytest.raises(font.MissingGlyph, match="\U0002A6D6"):
        font.build({"宝", "\U0002A6D6"}, tmp_path)


def test_glyph_bitmap(tmp_path):
    font.build(set("你宝，"), tmp_path)
    data = (tmp_path / "zh_font.bin").read_bytes()
    assert len(data) == 3 * 24
    for i, ch in enumerate(sorted("你宝，")):
        want = Image.new("1", (12, 12))
        draw = ImageDraw.Draw(want)
        draw.fontmode = "1"
        draw.text((0, -3), ch, font=ImageFont.truetype(str(font.FUSION), 12), fill=1)
        rows = [int.from_bytes(data[i * 24 + y * 2:i * 24 + y * 2 + 2], "big") for y in range(12)]
        assert all(row & 0xF == 0 for row in rows)
        got = [[row >> (15 - x) & 1 for x in range(12)] for row in rows]
        assert got == [[int(want.getpixel((x, y)) > 0) for x in range(12)] for y in range(12)], ch
        assert any(map(any, got))


def test_charmap_agrees_with_encode(tmp_path):
    table = font.build(set("你宝，"), tmp_path)
    text = (tmp_path / "zh_charmap.inc").read_text(encoding="utf-8")
    for ch in "你宝，":
        a, b = table.encode(ch)
        assert f'charmap "{ch}", ${a:02x}, ${b:02x}\n' in text


def test_collect(tmp_path):
    rows = [["key", "en_hash", "en", "zh", "note"], ["k", "", "Hi", "你{PLAYER}好{BR}AB…", "注"]]
    with open(tmp_path / "a.tsv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None).writerows(rows)
    # letters and signs the game already has keep their one-byte codes; notes and markers are not text
    assert font.collect(tmp_path) == set("你好")


def test_no_change_keeps_the_files(tmp_path):
    font.build({"宝"}, tmp_path)
    before = [p.stat().st_mtime_ns for p in sorted(tmp_path.iterdir())]
    font.build({"宝"}, tmp_path)
    assert [p.stat().st_mtime_ns for p in sorted(tmp_path.iterdir())] == before


def test_font_in_rom(rom_zh):
    data = rom_zh.read_bytes()
    built = (ROOT / "build/zh/zh/zh_font.bin").read_bytes()
    assert data[0x80 * 0x4000:][:min(len(built), font.BANK_BYTES)] == built[:font.BANK_BYTES]


def test_signs_of_the_battle_screen_are_not_text(tmp_path):
    """The game's own dash is a corner of the HP bar, drawn only in battle."""
    (tmp_path / "a.tsv").write_text("key\ten_hash\ten\tzh\tnote\nk\t\t\t哔—— @\t\n", encoding="utf-8")
    assert font.collect(tmp_path) == set("哔—")
