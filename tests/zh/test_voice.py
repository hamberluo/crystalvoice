import re

import pytest

import text
import voice
from conftest import ROOT

NAMES = {"小茜": "whitney", "奶奶": None}


@pytest.mark.parametrize("page, said", [
    ("{PLAYER}，加油！", "加油！"),
    ("我等着你，{PLAYER}。", "我等着你。"),
    ("哎呀，{PLAYER}！还在努力吗？", "哎呀！还在努力吗？"),
    ("{PLAYER}！", ""),
    ("…… ……", ""),
    ("有了飞翼徽章，{LV}20以下的宝可梦都会听你的话，", "有了飞翼徽章，20级以下的宝可梦都会听你的话，"),
    ("嗨！我是小茜！", "嗨！我是小倩！"),
    ("你觉得自己赢得了吗？", "你觉得自己赢得蓼吗？"),
    ("我还是赢不了。", "我还是赢不蓼。"),
    ("还有许多不了解的事。", "还有许多不了解的事。"),
    ("喂，{PLAYER}吗？", "喂，是你吗？"),
    ("你赢得了深红徽章！", "你赢得了深红徽章！"),
    ("只要¥35,000！", "只要35000元！"),
    ("升到{NUM:wX,1,3}级就会进化。", None),
    ("你在{RAM:wX}呀？", None),
])
def test_spoken(page, said):
    assert voice.spoken(page) == said


def test_a_name_in_front_says_who_speaks():
    assert list(voice.pages("好。{PARA}奶奶：哦哦。{PARA}嗯。{PARA}小茜：什么？{PARA}这是雷公：", "elm", NAMES)) == [
        (1, "elm", "好。"), (2, None, "哦哦。"), (3, None, "嗯。"), (4, "whitney", "什么？"), (5, "whitney", "这是雷公：")]


def test_people_take_turns_by_page():
    assert list(voice.pages("好。{PARA}嗯。{PARA}小茜：什么？{PARA}走吧。", None, NAMES, {"1": "aunt", "2": "nerd", "4": None})) == [
        (1, "aunt", "好。"), (2, "nerd", "嗯。"), (3, "whitney", "什么？"), (4, None, "走吧。")]


def test_every_text_has_a_speaker_or_a_reason_for_none():
    people = text.read_table(ROOT / "zh/voice/people.tsv")
    assert [r["key"] for r in people if (r["speaker"] == "-") != bool(r["why"])] == []
    cast = [(re.compile(r["file"]), re.compile(r["label"])) for r in text.read_table(ROOT / "zh/voice/cast.tsv")]
    known = {r["key"] for r in people}
    assert [r["key"] for path in voice.tables(ROOT) for r in text.read_table(path) if r["key"] not in known and not any(
        f.fullmatch(path.stem) and l.search(r["key"].split(":", 1)[-1]) for f, l in cast)] == []


def test_people_leave_out_nothing_unsaid():
    """A page with a value known only in the game is reworded or marked as silent."""
    people, turns = text.read_table(ROOT / "zh/voice/people.tsv"), {}
    for r in people:
        turns.setdefault(r["key"], {})[r["page"]] = None if r["speaker"] == "-" else r["speaker"]
    told = {(r["key"], r["page"]) for r in text.read_table(ROOT / "zh/voice/acting.tsv") if r["say"]}
    assert [(r["key"], n) for path in voice.tables(ROOT) for r in text.read_table(path) if r["key"] in turns
            for n, who, page in voice.pages(r["zh"], None, {}, turns[r["key"]])
            if who and voice.spoken(page) is None and (r["key"], str(n)) not in told] == []


def test_the_script_is_up_to_date():
    assert text.read_table(ROOT / voice.SCRIPT) == voice.script(ROOT), "run tools/zh/voice.py build"


def test_every_line_can_be_read_aloud():
    rows = voice.script(ROOT)
    assert len({(r["key"], r["page"]) for r in rows}) == len(rows)
    voices = {r["speaker"] for r in text.read_table(ROOT / "zh/voice/voices.tsv")}
    for r in rows:
        assert r["speaker"] in voices, r
        assert re.search(r"[\u4e00-\u9fff]", r["say"]) and not re.search(r"[{}¥\[\]]|^[，。？！]", r["say"]), r
        assert re.fullmatch(r"[A-Za-z ,'-]+", r["tag"]), r
