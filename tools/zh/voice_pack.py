"""Build the packs (.gxa, see ../gba-gxa/SPEC.md): the voices from the clips in build/voice, the title music from a file.

zh/voice/tracks.tsv gives every page its track number, by its words too: a number is never used again for other words.

Whether a music pack may be given to others depends on the rights to its recording.

Named for the game's version and the translation's own: build/voice/crystalvoice_3.3.0_zh_1.0.0_<voice|music>.gxa.

usage: voice_pack.py number | pack ROM [OLD] | title AUDIO ROM
OLD: a pack whose tracks are taken as they are, not encoded again; leave it out after recording a line anew.
"""
import array
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import wave
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import record
import text
import voice

FIRST = 1000  # below: music, by its number in the game
TITLE = (2, 187)  # MUSIC_TITLE, the opening's too, and, once in the Hall of Fame, MUSIC_TITLE_XY
LEVEL = -14  # dBFS, of the loud half of a take: 8 dB or so above the music, which ZhVoice turns down
PEAK = -1.5  # louder moments are held here
TRACKS = voice.ROOT / "zh/voice/tracks.tsv"
FIELDS = ("track", "key", "page", "line")
VERSION, ZH_VERSION = (re.search(rf"^{name} := (\S+)$", (voice.ROOT / "Makefile").read_text(), re.M)[1] for name in ("VERSION", "ZH_VERSION"))
GXA = voice.ROOT.parent / "gba-gxa/tools/gxa_pack.py"
PYTHON = voice.ROOT.parent / "langrisser/.venv/bin/python"  # has soundfile


def numbers(old, pages):
    out = dict(old)
    after = max(out.values(), default=FIRST - 1) + 1
    for page in pages:
        if page not in out:
            out[page] = after
            after += 1
    assert after <= 0x4000, "a page's cue has 14 bits for its track"
    return out


def known():
    return {(r["key"], r["page"], r["line"]): int(r["track"]) for r in text.read_table(TRACKS)} if TRACKS.exists() else {}


def check():
    have = known()
    missing = [r["key"] for r in voice.script(voice.ROOT) if text.spoken(r) not in have]
    assert not missing, f"run voice_pack.py number: {missing[:5]}"


def gain(samples):
    """dB that bring a take to LEVEL, and whether its peaks would then be too loud."""
    size = record.RATE // 20
    power = sorted(sum(x * x for x in samples[i:i + size:4]) / (size / 4) for i in range(0, len(samples) - size + 1, size))
    loud = power[len(power) // 2:]
    db = round(LEVEL - 10 * math.log10(max(sum(loud) / len(loud), 1) / 32768 ** 2), 1)
    return db, db + 20 * math.log10(max(map(abs, samples)) / 32768) > PEAK


def limit(clip, db, out):
    """The clip db louder, with its peaks held at PEAK."""
    held = f"volume={db}dB,alimiter=limit={10 ** (PEAK / 20)}:attack=5:release=50:level=disabled:latency=1"
    subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-af", held, "-ar", str(record.RATE), out], check=True)


def build(folder, title, rom, tracks, kind):
    data = Path(rom).read_bytes()
    match = [{"sha1": hashlib.sha1(data).hexdigest()},
             {"title": data[0x134:0x13F].rstrip(b"\0 ").decode(), "code": data[0x13F:0x143].decode(), "version": [data[0x14C]] * 2}]
    manifest = {"spec": 1, "title": title, "author": "Hamber", "version": ZH_VERSION, "match": match, "tracks": tracks}
    (Path(folder) / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False))
    subprocess.run([PYTHON, GXA, folder, voice.ROOT / f"build/voice/crystalvoice_{VERSION}_zh_{ZH_VERSION}_{kind}.gxa"], check=True)


def title(audio, rom):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-vn", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "44100", f"{tmp}/title.wav"], check=True)
        build(tmp, "水晶之声 开场音乐", rom, {str(n): {"file": "title.wav"} for n in TITLE}, "music")


def kept(old, folder):
    """The tracks of a pack, with their files put into the folder."""
    with zipfile.ZipFile(old) as z:
        tracks = json.loads(z.read("manifest.json"))["tracks"]
        for t in tracks.values():
            (Path(folder) / t["file"]).write_bytes(z.read(t["file"]))
    return tracks


def pack(rom, old=None):
    check()
    track, texts = known(), {}
    ids = json.loads((voice.ROOT / "build/voice-sample/voices.json").read_text())
    for r in voice.script(voice.ROOT):
        texts.setdefault((r["key"], r["speaker"]), []).append(r)
    tracks = {}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(6) as pool:
        jobs, have = [], kept(old, tmp) if old else {}
        for (key, who), rows in texts.items():
            numbered = {str(track[text.spoken(r)]) for r in rows}
            if numbered <= have.keys():
                tracks.update((n, have[n]) for n in numbered)
                continue
            take = record.name(record.compose(rows)[0], ids[who])
            clips = [record.OUT / "takes" / f"{take}_{n}.wav" for n in range(len(rows))]
            whole = array.array("h")
            for clip in clips:
                with wave.open(str(clip)) as w:
                    whole.frombytes(w.readframes(w.getnframes()))
            db, peaks = gain(whole)
            for r, clip in zip(rows, clips):
                n = track[text.spoken(r)]
                file = Path(tmp) / f"{n}.wav"
                if peaks:
                    jobs.append(pool.submit(limit, clip, db, file))
                    tracks[str(n)] = {"file": file.name}
                else:
                    file.symlink_to(clip)
                    tracks[str(n)] = {"file": file.name, "gain": db}
        for job in jobs:
            job.result()
        build(tmp, "水晶之声 中文语音", rom, dict(sorted(tracks.items(), key=lambda t: int(t[0]))), "voice")


if __name__ == "__main__":
    if sys.argv[1:] == ["number"]:
        table = numbers(known(), [text.spoken(r) for r in voice.script(voice.ROOT)])
        lines = [FIELDS] + [(str(n), *page) for page, n in sorted(table.items(), key=lambda t: t[1])]
        TRACKS.write_text("".join("\t".join(x) + "\n" for x in lines), encoding="utf-8")
    elif len(sys.argv) in (3, 4) and sys.argv[1] == "pack":
        pack(*sys.argv[2:])
    elif len(sys.argv) == 4 and sys.argv[1] == "title":
        title(*sys.argv[2:])
    else:
        sys.exit(__doc__)
