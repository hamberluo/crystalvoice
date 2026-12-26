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
    ("升到{NUM:wX,1,3}级就会进化。", None),
    ("你在{RAM:wX}呀？", None),
])
def test_spoken(page, said):
    assert voice.spoken(page) == said


def test_a_name_in_front_says_who_speaks():
    assert list(voice.pages("好。{PARA}奶奶：哦哦。{PARA}嗯。{PARA}小茜：什么？{PARA}这是雷公：", "elm", NAMES)) == [
        (1, "elm", "好。"), (2, None, "哦哦。"), (3, None, "嗯。"), (4, "whitney", "什么？"), (5, "whitney", "这是雷公：")]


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
