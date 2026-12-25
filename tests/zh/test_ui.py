import pytest

import font
import ui
from conftest import ROOT


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "engine").mkdir()
    (tmp_path / "zh/text").mkdir(parents=True)
    (tmp_path / "engine/a.asm").write_text('\tdb "Yes@"\n\tdb "Yes @" ; "Yes@"\n.x: db "<PLAYER>@"\n', encoding="utf-8")
    return tmp_path


def test_list_entries_are_counted(tree):
    (tree / "engine/a.asm").write_text('\tli "Attack"\n', encoding="utf-8")
    table(tree, ("engine/a.asm", "Attack", "攻", ""))
    assert ui.replace(tree, {}, font.Table({"攻"})) == {"engine/a.asm": '\tdb $0a, $80, "@"\n\tredef list_index += 1\n'}


def table(tree, *rows):
    lines = ["\t".join(r) for r in (("file", "en", "zh", "note"), *rows)]
    (tree / "zh/text/ui.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_strings_are_replaced(tree):
    table(tree, ("engine/a.asm", "Yes@", "是 A<PLAYER>@", ""))
    glyphs = font.Table({"是"})
    source = (tree / "engine/a.asm").read_text(encoding="utf-8")
    assert ui.replace(tree, {}, glyphs) == {
        "engine/a.asm": source.replace('db "Yes@"', 'db $0a, $80, " A", "<PLAYER>", "@"', 1)}
    assert ui.replace(tree, {"engine/a.asm": 'x\n\tdb "Yes@"\n'}, glyphs) == {
        "engine/a.asm": 'x\n\tdb $0a, $80, " A", "<PLAYER>", "@"\n'}


@pytest.mark.parametrize("row, problem", [
    (("engine/a.asm", "Yes@", "是@", ""), None),
    (("engine/a.asm", "No@", "否@", ""), "ui: engine/a.asm: no string No@"),
    (("engine/b.asm", "No@", "否@", ""), "ui: engine/b.asm is gone"),
    (("engine/a.asm", "Yes@", "是", ""), "ui: engine/a.asm: Yes@: the end sign differs"),
    (("engine/a.asm", "Yes@", "", ""), "ui: engine/a.asm: Yes@: not translated"),
    (("engine/a.asm", "Yes@", "\U0002A6D6@", ""), "ui: engine/a.asm: Yes@: the font has no \U0002A6D6"),
])
def test_problems(tree, row, problem):
    table(tree, row)
    assert list(ui.problems(tree, font.glyph_test())) == ([problem] if problem else [])


def test_table():
    assert list(ui.problems(ROOT, font.glyph_test())) == []
