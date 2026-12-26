"""Build the voice pack (a .gxa, see ../gba-gxa/SPEC.md) from the clips in build/voice.

zh/voice/tracks.tsv gives every page its track number. A number is never used again for another page.

usage: voice_pack.py number | pack ROM OUT
"""
import array
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import record
import text
import voice

FIRST = 1000  # below: music
LEVEL = -20  # dBFS, of the loud half of a take
PEAK = -1.5
TRACKS = voice.ROOT / "zh/voice/tracks.tsv"
FIELDS = ("track", "key", "page")
GXA = voice.ROOT.parent / "gba-gxa/tools/gxa_pack.py"
PYTHON = voice.ROOT.parent / "langrisser/.venv/bin/python"  # has soundfile


def numbers(old, pages):
    out = dict(old)
    after = max(out.values(), default=FIRST - 1) + 1
    for page in pages:
        if page not in out:
            out[page] = after
            after += 1
    return out


def known():
    return {(r["key"], r["page"]): int(r["track"]) for r in text.read_table(TRACKS)} if TRACKS.exists() else {}


def check():
    have = known()
    missing = [r["key"] for r in voice.script(voice.ROOT) if (r["key"], r["page"]) not in have]
    assert not missing, f"run voice_pack.py number: {missing[:5]}"


def gain(samples):
    """dB that bring a take to LEVEL, less if it would clip."""
    size = record.RATE // 20
    power = sorted(sum(x * x for x in samples[i:i + size:4]) / (size / 4) for i in range(0, len(samples) - size + 1, size))
    loud = power[len(power) // 2:]
    level = 10 * math.log10(max(sum(loud) / len(loud), 1) / 32768 ** 2)
    peak = 20 * math.log10(max(map(abs, samples)) / 32768)
    return round(min(LEVEL - level, PEAK - peak), 1)


def pack(rom, out):
    check()
    track, texts = known(), {}
    ids = json.loads((voice.ROOT / "build/voice-sample/voices.json").read_text())
    for r in voice.script(voice.ROOT):
        texts.setdefault((r["key"], r["speaker"]), []).append(r)
    tracks = {}
    with tempfile.TemporaryDirectory() as tmp:
        for (key, who), rows in texts.items():
            take = record.name(record.compose(rows)[0], ids[who])
            clips = [record.OUT / "takes" / f"{take}_{n}.wav" for n in range(len(rows))]
            whole = array.array("h")
            for clip in clips:
                with wave.open(str(clip)) as w:
                    whole.frombytes(w.readframes(w.getnframes()))
            db = gain(whole)
            for r, clip in zip(rows, clips):
                n = track[key, r["page"]]
                (Path(tmp) / f"{n}.wav").symlink_to(clip)
                tracks[str(n)] = {"file": f"{n}.wav", "gain": db}
        manifest = {"spec": 1, "title": "Polished Crystal 中文语音", "version": "1.0",
                    "match": [{"sha1": hashlib.sha1(Path(rom).read_bytes()).hexdigest()}],
                    "tracks": dict(sorted(tracks.items(), key=lambda t: int(t[0])))}
        (Path(tmp) / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False))
        subprocess.run([PYTHON, GXA, tmp, out], check=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["number"]:
        table = numbers(known(), [(r["key"], r["page"]) for r in voice.script(voice.ROOT)])
        lines = [FIELDS] + [(str(n), *page) for page, n in sorted(table.items(), key=lambda t: t[1])]
        TRACKS.write_text("".join("\t".join(x) + "\n" for x in lines), encoding="utf-8")
    elif len(sys.argv) == 4 and sys.argv[1] == "pack":
        pack(*sys.argv[2:])
    else:
        sys.exit(__doc__)
