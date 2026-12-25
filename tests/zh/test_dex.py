import pytest

import dex
import font
from conftest import ROOT

SOURCE = '''SECTION "ShellPokedexEntry", ROMX
ShellPokedexEntry::
if DEF(FAITHFUL)
	db "Shellfish@"
else
	db "Shell@"
endc
	text "It hides"
	next "in it."
	page "It is"
	next "hard.@"

SECTION "OtherPokedexEntry", ROMX
OtherPokedexEntry::
	db "Seed@"
	text "One."
	page "Two.@"
'''
EN = "It hides in it.{PARA}It is hard."


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "data/pokemon").mkdir(parents=True)
    (tmp_path / "zh/text").mkdir(parents=True)
    (tmp_path / dex.SOURCE).write_text(SOURCE)
    write(tmp_path)
    return tmp_path


def write(tree, **changes):
    shell, other = dex.entries(SOURCE)
    rows = [{"key": "Shell", "en_hash": shell.hash, "en": EN, "zh": "躲在里面。{PARA}非常硬。", "category_en": "Shell",
             "category": "甲壳", **changes},
            {"key": "Other", "en_hash": other.hash, "category_en": "Seed"}]
    lines = ["\t".join(dex.FIELDS)] + ["\t".join(r.get(f, "") for f in dex.FIELDS) for r in rows]
    (tree / "zh/text/dex.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def glyphs(tree):
    return font.Table(font.collect(tree / "zh/text"))


def test_entries():
    shell, other = dex.entries(SOURCE)
    assert (shell.key, shell.category, shell.en) == ("Shell", "Shell", EN)
    assert (other.category, other.en) == ("Seed", "One.{PARA}Two.")


def test_inject_replaces_only_what_is_translated(tree):
    table = glyphs(tree)
    changed = dex.inject(tree, table)[dex.SOURCE]
    first, second = SOURCE.split('\nSECTION "Other')
    new_first, new_second = changed.split('\nSECTION "Other')
    assert new_second == second
    assert '"Shellfish@"' in new_first and '"Shell@"' not in new_first and "text" not in new_first
    codes = lambda s: ", ".join(f"${b:02x}" for c in s for b in table.encode(c))
    assert f"\tdb {codes('甲壳')}, $53" in new_first
    assert f"\tdb {codes('躲在里面。')}, $53\n\tdb {codes('非常硬。')}, $53" in new_first


def test_changed_english_is_not_used(tree):
    write(tree, en_hash="0")
    assert 'text "It hides"' in dex.inject(tree, glyphs(tree))[dex.SOURCE]


@pytest.mark.parametrize("changes, problem", [
    ({}, None),
    ({"en_hash": "0"}, "stale"),
    ({"zh": "只有一页。"}, "1 pages"),
    ({"zh": "这一页实在是太长太长了，长得两行都放不下，还要再多写上几个字。{PARA}好。"}, "more than two lines"),
    ({"category": "非常非常长的分类"}, "too long"),
    ({"category_en": "Rock"}, "the category is now Shell"),
])
def test_problems(tree, changes, problem):
    write(tree, **changes)
    found = list(dex.problems(tree, lambda c: True))
    assert not found if problem is None else any(problem in f for f in found), found


def test_table():
    assert not list(dex.problems(ROOT, font.glyph_test()))
