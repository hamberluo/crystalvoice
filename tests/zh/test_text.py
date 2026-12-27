import subprocess
import sys

import pytest

import font
import text
from conftest import ROOT

SOURCE = '''Intro_MapScriptHeader:
	db 1
Greeting:
	text "Hello, <PLAYER>!"
	line "I'm Falkner."

	para "You have" ; a comment
	line "¥"
	text_decimal wMoney, 3, 7
	text "!"
	prompt

.Local:
	text "Got "
	stop_compressing_text ; fallthrough
Item:
	text_ram wStringBuffer1
	text "."
	text_asm
	ld hl, .Local
	ret

	text "The end."
	done
'''
KEYS = ["maps/A.asm:Greeting#1", "maps/A.asm:Greeting.Local#1", "maps/A.asm:Item#1", "maps/A.asm:Item#2"]
GOOD = ["你好，{PLAYER}！我是阿速。{PARA}你有¥{NUM:wMoney,3,7}！", "得到了", "{RAM:wStringBuffer1}。", "完了。"]


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "maps").mkdir()
    (tmp_path / "zh/text").mkdir(parents=True)
    (tmp_path / "constants").mkdir()
    (tmp_path / "constants/charmap.asm").write_text((ROOT / "constants/charmap.asm").read_text(encoding="utf-8"),
                                                    encoding="utf-8")
    (tmp_path / "maps/A.asm").write_text(SOURCE, encoding="utf-8")
    (tmp_path / "zh/text/scope.txt").write_text("# comment\nmaps/A.asm\n")
    (tmp_path / "zh/glossary.tsv").write_text("en\tzh\tsource\tnote\nFalkner\t阿速\t\t\n", encoding="utf-8")
    assert run(tmp_path, "extract").returncode == 0
    return tmp_path


def run(tree, command, *args):
    return subprocess.run([sys.executable, ROOT / "tools/zh/text.py", command, "--root", tree, "--scope",
                           tree / "zh/text/scope.txt", *args], capture_output=True, text=True)


def table(tree):
    return tree / "zh/text/maps/A.tsv"


def translate(tree, *zh):
    rows = text.read_table(table(tree))
    for row, value in zip(rows, zh):
        row["zh"] = value
    text.write_table(table(tree), rows)


def test_extract(tree):
    rows = text.read_table(table(tree))
    assert [r["key"] for r in rows] == KEYS
    assert [r["en"] for r in rows] == [
        "Hello, {PLAYER}!{BR}I'm Falkner.{PARA}You have{BR}¥{NUM:wMoney,3,7}!", "Got ", "{RAM:wStringBuffer1}.", "The end."]
    before = table(tree).read_bytes()
    assert run(tree, "extract").returncode == 0
    assert table(tree).read_bytes() == before


def test_all_good(tree):
    translate(tree, *GOOD)
    result = run(tree, "check")
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


@pytest.mark.parametrize("row, zh, problem", [
    (3, "", "not translated"),
    (3, "ABCDEFGHIJKLMNOPQRS", "wide"),
    (3, "完{BR}了{BR}吧", "lines"),
    (3, "完{CONT}了", "lines"),
    (3, "完\U0002A6D6", "font"),
    (0, "你好！我是阿速。{PARA}你有¥{NUM:wMoney,3,7}！", "markers"),
    (0, "你好，{PLAYER}！我是阿素。{PARA}你有¥{NUM:wMoney,3,7}！", "Falkner"),
    (3, "完{BROKEN}", "markers"),
])
def test_each_mistake_is_found(tree, row, zh, problem):
    values = list(GOOD)
    values[row] = zh
    translate(tree, *values)
    result = run(tree, "check")
    assert result.returncode != 0
    lines = result.stdout.splitlines()
    assert lines and all(line.startswith(KEYS[row] + ":") for line in lines)
    assert any(problem in line for line in lines)


@pytest.mark.parametrize("zh, lines", [
    ("听说有人觉得，只要放电，就能击落飞行属性宝可梦的翅膀……",
     "听说有人觉得，只要放电，{BR}就能击落飞行属性宝可梦的{CONT}翅膀……"),
    ("一二三四五六七八九十甲，乙", None),  # the comma may not start a line
    ("你应该去那些地方试试自己的身手。", "你应该去那些地方试试{BR}自己的身手。"),  # nor may a particle
    ("性格会让一项能力提高10%。", "性格会让一项能力提高{BR}10%。"),  # nor a percent sign
    ("你好。{PARA}你好。", "你好。{PARA}你好。"),
    ("你好。{BR}你好。", "你好。{BR}你好。"),
    ("{PLAYER}得到了{RAM:wStringBuffer1}！", "{PLAYER}得到了{BR}{RAM:wStringBuffer1}！"),
])
def test_layout(zh, lines):
    got = text.layout(zh, ["宝可梦", "飞行属性"])
    if lines:
        assert got == lines
    parts = got.replace("{CONT}", "{BR}").replace("{PARA}", "{BR}").split("{BR}")
    assert all(text.width(part) <= text.ROW and part[0] not in "，。！？…" for part in parts)
    assert "".join(parts) == zh.replace("{BR}", "").replace("{PARA}", "")


def test_break_with_room_left_is_found(tree):
    translate(tree, *GOOD[:3], "好了，{BR}完了。")
    result = run(tree, "check")
    assert result.returncode != 0 and f"{KEYS[3]}: breaks early" in result.stdout
    rows = text.read_table(table(tree))
    rows[3]["note"] = "break: a sign"
    text.write_table(table(tree), rows)
    assert run(tree, "check").returncode == 0


def test_names_are_terms_too(tree):
    (tree / "maps/A.asm").write_text('Sign:\n\ttext "To Violet"\n\tline "City"\n\tdone\n', encoding="utf-8")
    (tree / "zh/text/names.tsv").write_text("kind\ten\tzh\tsource\tnote\nplace\tViolet City\t桔梗市\tx\t\n",
                                            encoding="utf-8")
    assert run(tree, "extract").returncode == 0
    rows = text.read_table(table(tree))
    row = next(r for r in rows if "Sign" in r["key"])
    for zh, found in ("去紫色市", True), ("去桔梗市", False):
        row["zh"] = zh
        text.write_table(table(tree), rows)
        assert ("Violet City is 桔梗市" in run(tree, "check").stdout) == found


def test_changed_source_is_stale(tree, capsys):
    translate(tree, *GOOD)
    source = tree / "maps/A.asm"
    source.write_text(source.read_text(encoding="utf-8").replace("The end.", "The very end."), encoding="utf-8")
    assert "stale" in run(tree, "check").stdout  # even before the next extract
    assert run(tree, "extract").returncode == 0
    row = text.read_table(table(tree))[3]
    assert (row["en"], row["zh"], row["en_hash"], row["note"]) == ("The very end.", "完了。", "", "stale")
    result = run(tree, "check")
    assert result.returncode != 0 and f"{KEYS[3]}: stale" in result.stdout
    changed, _ = text.inject(tree, font.Table("你好我是阿速，！。有得到了"))
    assert 'text "The very end."' in changed["maps/A.asm"]
    assert f"source changed: {KEYS[3]}" in capsys.readouterr().err  # the build says so
    assert 'text "Got "' not in changed["maps/A.asm"]


def test_inject(tree):
    translate(tree, *GOOD[:3])
    glyphs = font.Table(set("".join(GOOD)) - font.game_chars().keys())
    changed, asm = text.inject(tree, glyphs)
    lines = [line.strip() for line in changed["maps/A.asm"].splitlines() if line.strip()]
    assert lines == [
        "Intro_MapScriptHeader:", "db 1", "Greeting:", "text_farend ZhText_maps_A_Greeting_1",
        "DEF _stopped_compressing_text = 0", ".Local:", "text_far ZhText_maps_A_Greeting_Local_1", "Item:",
        "text_far ZhText_maps_A_Item_1", "text_asm", "ld hl, .Local", "ret", 'text "The end."', "done"]
    assert "ZhText_maps_A_Greeting_1::" in asm and "dw wMoney" in asm
    a, b = glyphs.encode("得")
    assert f"ZhText_maps_A_Greeting_Local_1::\n\tdb ${a:02x}, ${b:02x}," in asm


def test_a_constant_of_the_map_goes_along(tree):
    """The translations are assembled apart from the map."""
    path = tree / "maps/A.asm"
    path.write_text('DEF CAP EQU 30\nDEF UNUSED EQU 5\n' + SOURCE.replace('"The end."', '"{d:CAP} points"'), encoding="utf-8")
    assert run(tree, "extract").returncode == 0
    rows = text.read_table(table(tree))
    rows[-1]["zh"] = "{CALC:CAP}分"
    text.write_table(table(tree), rows)
    _, asm = text.inject(tree, font.Table({"分"}))
    assert asm.count("DEF CAP EQU 30") == 1 and asm.index("DEF CAP") < asm.index('"%d", CAP') and "UNUSED" not in asm


def test_game_shows_the_translation(rom_zh):
    """VioletGym's first three texts are translated, the rest is still English."""
    from gbrun import load_symbols
    symbols, data = load_symbols(rom_zh.with_suffix(".sym")), rom_zh.read_bytes()
    from oracle import encode

    def at(label, n):
        bank, addr = symbols[label]
        return data[bank * 0x4000 + addr - 0x4000:][:n]

    rows = {r["key"].split(":")[1]: r for r in text.read_table(ROOT / "zh/text/maps/VioletGym.tsv")}
    zh = rows["FalknerIntroText#1"]["zh"]
    first = text.layout(zh, text.glossary_words(ROOT)).split("{")[0]
    track = text.tracks(ROOT)[rows["FalknerIntroText#1"]["key"]][1]
    far = at("FalknerIntroText", 4)
    assert far[0] == 8 and far[1] & 0x80
    bank, addr = far[3], (far[1] & 0x7F) << 8 | far[2]
    assert bank >= 0x90
    assert data[bank * 0x4000 + addr - 0x4000:].startswith(
        bytes([text.VOICE, 0x80 | track >> 7, 0x80 | track & 0x7F]) + encode(first))


def texts(source):
    return [(t.key.split(":")[1], t.en, source.split("\n")[t.first:t.last]) for t in text.parse("A.asm", source)]


def test_reads_the_branch_that_is_built():
    source = ('A:\n\ttext "Learn"\nif DEF(FAITHFUL)\n\tline "Rock Smash!"\nelse\n\tline "Brick Break!"\nendc\n\tdone\n'
              'B:\n\ttext "One"\nif !DEF(FAITHFUL)\n\tline "two"\nendc\n\tdone\n'
              'C:\n\ttext "One"\nif DEF(FAITHFUL)\n\tline "two"\nendc\n\tdone\n')
    found = texts(source)
    assert [(k, en) for k, en, _ in found] == [
        ("A#1", "Learn{BR}Brick Break!"), ("B#1", "One{BR}two"), ("C#1", "One")]
    assert found[0][2][0] == '\ttext "Learn"' and found[0][2][-1] == "\tdone"


def test_a_text_may_start_with_a_condition():
    found = texts('A:\nif DEF(FAITHFUL)\n\ttext "Brass"\nelse\n\ttext "Gong"\nendc\n\tline "Tower"\n\tdone\n'
                  'B:\nif DEF(FAITHFUL)\n\ttext "One"\n\tdone\nelse\n\ttext "Two"\n\tdone\nendc\n')
    assert [(k, en) for k, en, _ in found] == [("A#1", "Gong{BR}Tower"), ("B#1", "One"), ("B#2", "Two")]
    assert found[0][2][0] == "if DEF(FAITHFUL)" and found[0][2][-1] == "\tdone"


def test_a_text_may_start_with_a_line():
    assert [en for _, en, _ in texts('A:\n\tline "a boosted"\n\tcont "one"\n\tprompt\n')] == ["{BR}a boosted{CONT}one"]


def test_computed_number_is_a_marker():
    source = 'A:\n\ttext "Now"\n\n\tassert 24 % X == 0\n\tpara "last"\n\tcont STRFMT("%d hours.", 24 / X) ; four\n\tprompt\n'
    assert [en for _, en, _ in texts(source)] == ["Now{PARA}last{CONT}{CALC:24 / X} hours."]
    lines, _ = text.assemble("{CALC:24 / X}", "prompt", None)
    assert lines == ['\tdb STRFMT("%d", 24 / X)', "\tdb $54"]


def test_scope_can_leave_labels_out(tree):
    scope = tree / "part.txt"
    scope.write_text("maps/A.asm:!*\n", encoding="utf-8")
    assert text.in_scope(tree, scope)[0][1] == []


def test_scope_can_name_a_folder(tree):
    scope = tree / "part.txt"
    scope.write_text("maps/**/*.asm\nmaps/A.asm:!*\n", encoding="utf-8")
    (tree / "maps/B.asm").write_text('B:\n\ttext "One"\n\tdone\n', encoding="utf-8")
    (tree / "maps/C.asm").write_text("C:\n\tret\n", encoding="utf-8")
    assert [(path, len(found)) for path, found in text.in_scope(tree, scope)] == [("maps/A.asm", 0), ("maps/B.asm", 1)]


def test_longest_name_counts(tmp_path):
    (tmp_path / "zh").mkdir()
    (tmp_path / "zh/glossary.tsv").write_text(
        "en\tzh\nSilver\t小银\nSilver Leaf\t银色叶子\nDon\t树泰\n?\t？\nRoute 2\t2号道路\n", encoding="utf-8")
    terms = text.glossary(tmp_path)
    for en, zh, bad in (("A Silver Leaf!", "银色叶子！", []), ("Silver!", "你！", ["Silver"]), ("Don't? Route 29", "别？", []),
                        ("Don's", "你的", ["Don"])):
        t = text.Text("k", 0)
        t.en = en
        found = [p.split(" is ")[0] for p in text.problems(t, {"zh": zh, "en_hash": t.hash, "note": ""}, terms, (), lambda c: True)]
        assert found == bad


def test_a_page_within_a_sentence_is_marked():
    """Only one with a voice, and with a page to go on to."""
    glyphs = font.Table("，。…")
    flow = f"${text.VOICE:02x}, $80, $80"
    for zh, voices, marks in (("A，{PARA}A。{PARA}A，", {1: 1000, 2: 1001, 3: 1002}, 1), ("A，{BR}{PARA}A", {1: 1000}, 1),
                              ("A，{PARA}A", {2: 1000}, 0), ("A……{PARA}A", {1: 1000}, 0)):
        lines, size = text.assemble(zh, "done", glyphs, voices)
        assert " ".join(lines).count(flow) == marks
        assert size == sum(line.count("$") for line in lines)


def test_text_that_runs_on():
    """The string's end and the text's end: with one, the game reads on into the next translation."""
    lines, size = text.assemble("A", None, None)
    assert lines == ["\tdb $80, $53, $53"] and size == 3
