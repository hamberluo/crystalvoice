from array import array

import record


def test_pages_are_found_in_what_is_sent():
    rows = [{"tag": "warm", "say": "你好！"}, {"tag": "warm", "say": "来吧。"}, {"tag": "sad", "say": "唉……"}]
    sent, spans = record.compose(rows)
    assert sent == "[warm] 你好！\n来吧。\n[sad] 唉……"
    assert [sent[a:b] for a, b in spans] == ["你好！", "来吧。", "唉……"]


def test_the_cut_is_in_the_pause_even_if_the_times_are_late():
    loud, quiet, shut = [8000, -8000] * 6000, [0] * 4800, [0] * 480  # 0.5 s, 0.2 s, 0.02 s
    samples = array("h", loud + quiet + loud[:2400] + shut + loud)
    first, cut, last = record.cuts(samples, [0.2, 0.6, 0.75], [0.5, 0.75, 1.2], [(0, 2), (2, 3)], "好。来")
    assert (first, last) == (0, len(samples)) and 12000 < cut < 16800
