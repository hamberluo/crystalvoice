"""The recording script: zh/voice/script.tsv, one row for every page of text that is spoken.

voices.tsv  each speaker's name in the text and usual tone
cast.tsv    who speaks which texts, by file and label (regular expressions; the first match counts)
people.tsv  who speaks each text that cast.tsv leaves out, from a page on; "-" for nobody, and why
acting.tsv  the tone from a page on, and what is said where it differs from what is shown

usage: voice.py build | count
"""
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

import text

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = "zh/voice/script.tsv"
FIELDS = ["key", "page", "speaker", "tag", "say"]
# With a species, an item or a number in nearly every sentence there is nothing left to say
SILENT = re.compile(r":ElmPhoneEvoText_")
PREFIX = re.compile(r"^([^，。！？…：]{1,8})：")
WON = re.compile(r"(?<=赢得)了(?=[我深大对])")  # "le": has won; elsewhere "liao": is able to


# 得 that means must is dei, and the voices read de: the line has to say 要.
MUST = re.compile(r"(?:^|[就还也都总可又我你他她它们俺非准，。！？…\s]|一定|看来|只是|还是|所以|下次|要么)得(?!到(?!处)|意|奖|了|分)")


def spoken(page):
    """What to say for a page, "" if there is nothing, None if it holds something known only in the game."""
    s = re.sub(r"\{(BR|CONT|PAUSE)\}", "", page)
    s = re.sub(r"Lv(\d+)", r"\1级", s)
    s = re.sub(r"¥([\d,]+)", lambda m: m[1].replace(",", "") + "元", s)
    s = s.replace("喂，{PLAYER}吗", "喂，是你吗").replace("，{PLAYER}你", "，你")
    s = re.sub(r"^\{PLAYER\}[，！？。]?", "", s)
    s = re.sub(r"，\{PLAYER\}(?=[，！？。…])", "", s)
    s = re.sub(r"([！？。…])\{PLAYER\}[，！？。]", r"\1", s)
    if "{" in s:
        return None
    s = WON.sub("\0", s)
    s = re.sub(r"(?<=[得不])了(?!解)", "蓼", s).replace("\0", "了").replace("获得蓼", "获得了")
    s = s.replace("茜", "倩").replace("♥", "").replace(" ", "" if not re.search("[A-Za-z]", s) else " ")
    return s if re.search(r"[\u4e00-\u9fffA-Za-z]", s) else ""


def pages(zh, speaker, names, turns=None):
    """(number, speaker, text) of every page; a name in front of one changes the speaker from there, as turns do."""
    for n, page in enumerate(zh.split("{PARA}"), 1):
        speaker = (turns or {}).get(str(n), speaker)
        m = PREFIX.match(page)
        if m and m[1] in names:
            speaker, page = names[m[1]], page[m.end():]
        yield n, speaker, page


def tables(root):
    for path in sorted((root / "zh/text").rglob("*.tsv")):
        if path.name not in ("names.tsv", "ui.tsv", "dex.tsv", "descriptions.tsv", "keyboard.tsv"):
            yield path


def script(root):
    voices = text.read_table(root / "zh/voice/voices.tsv")
    names = {r["zh"]: r["speaker"] for r in voices} | {"{RIVAL}": "silver"}
    tone = {r["speaker"]: r["tag"] for r in voices}
    cast = [(r["speaker"], re.compile(r["file"]), re.compile(r["label"])) for r in text.read_table(root / "zh/voice/cast.tsv")]
    acting = {(r["key"], r["page"]): r for r in text.read_table(root / "zh/voice/acting.tsv")}
    people = {}
    for r in text.read_table(root / "zh/voice/people.tsv"):
        people.setdefault(r["key"], {})[r["page"]] = None if r["speaker"] == "-" else r["speaker"]
    left, used, rows = set(acting) | {(key, "1") for key in people}, set(), []
    for path in tables(root):
        for row in text.read_table(path):
            key = row["key"]
            label = key.split(":", 1)[-1]
            who = next((i for i, (_, f, l) in enumerate(cast) if f.fullmatch(path.stem) and l.search(label)), None)
            if SILENT.search(key) or who is None and key not in people:
                continue
            used.add(who)
            tag, last = "", None
            left.discard((key, "1"))
            for n, speaker, page in pages(row["zh"], None if who is None else cast[who][0], names, people.get(key)):
                act = acting.get((key, str(n)), {})
                left.discard((key, str(n)))
                if speaker != last:
                    tag, last = tone.get(speaker, ""), speaker
                tag = act.get("tag") or tag
                say = act.get("say") or spoken(page)
                if speaker and say and say != "-":
                    rows.append(dict(zip(FIELDS, (key, str(n), speaker, tag, say))))
    unused = [cast[i] for i in range(len(cast)) if i not in used]
    must = [r["key"] for r in rows if MUST.search(r["say"])]
    if must:
        raise SystemExit(f"write 要, 得 is read de: {must}")
    if left or unused:
        raise SystemExit(f"no such text: {sorted(left)} {unused}")
    return rows


def takes(rows):
    """Texts are read whole, with the tone wherever it changes: {(key, speaker): what is sent}."""
    out = OrderedDict()
    tone = {}
    for r in rows:
        k = r["key"], r["speaker"]
        out[k] = out.get(k, "") + (f"[{r['tag']}] " if tone.get(k) != r["tag"] else "") + r["say"] + "\n"
        tone[k] = r["tag"]
    return out


def main():
    rows = script(ROOT)
    if sys.argv[1:] == ["build"]:
        with open(ROOT / SCRIPT, "w", encoding="utf-8", newline="") as f:
            f.write("\n".join("\t".join(r) for r in [FIELDS] + [list(r.values()) for r in rows]) + "\n")
    elif sys.argv[1:] != ["count"]:
        raise SystemExit(__doc__)
    said, sent = Counter(), Counter()
    for r in rows:
        said[r["speaker"]] += len(r["say"])
    for (_, who), s in takes(rows).items():
        sent[who] += len(s)
    for who, n in said.most_common():
        print(f"{who:10}{n:6}{sent[who]:7}")
    print(f"{'all':10}{sum(said.values()):6}{sum(sent.values()):7}  {len(rows)} pages, {len(takes(rows))} takes")


if __name__ == "__main__":
    main()
