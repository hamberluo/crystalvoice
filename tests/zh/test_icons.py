import pytest
from PIL import Image

from conftest import ROOT

SHEETS = ["battle/types", "battle/status", "battle/status-enemy", "stats/status-party", "stats/status-summary"]


@pytest.mark.parametrize("sheet", SHEETS)
def test_words_keep_off_the_edges(sheet):
    """An icon's first and last row are its plate alone, so that no stroke runs into what is around it."""
    zh, en = (Image.open(ROOT / f"gfx/{sheet}{end}.png").convert("L") for end in ("_zh", ""))
    assert zh.size == en.size
    icons = 0
    for y in range(0, zh.height, 8):
        icon, was = (image.crop((0, y, image.width, y + 8)) for image in (zh, en))
        assert (icon.getextrema() == (255, 255)) == (was.getextrema() == (255, 255))
        if icon.getextrema() == (255, 255):
            continue
        icons += 1
        left, top, right, bottom = Image.eval(icon, lambda v: 255 - v).getbbox()
        assert (top, bottom) == (0, 8)
        for row in (0, 7):
            assert len(set(icon.crop((left + 1, row, right - 1, row + 1)).tobytes())) == 1, (y // 8, row)
    assert icons >= 6


def test_the_type_chart_is_put_together_as_drawn():
    """Its tile map is a file of its own: drawing the picture anew without it scrambles the chart."""
    chart = ROOT / "gfx/type_chart"
    tiles, attrs = ((chart / f"type_chart_zh.{kind}").read_bytes() for kind in ("tilemap", "attrmap"))
    image, seen = Image.open(chart / "bg_zh.png").convert("L"), {}
    flips = {0x20: Image.Transpose.FLIP_LEFT_RIGHT, 0x40: Image.Transpose.FLIP_TOP_BOTTOM}
    for i, (tile, attr) in enumerate(zip(tiles, attrs, strict=True)):
        x, y = i % 20 * 8, i // 20 * 8
        cell = image.crop((x, y, x + 8, y + 8))
        for bit, flip in flips.items():
            cell = cell.transpose(flip) if attr & bit else cell
        assert seen.setdefault((attr & 8, tile), cell.tobytes()) == cell.tobytes(), (x, y)
    assert len(set(seen.values())) == len(seen) == 279
