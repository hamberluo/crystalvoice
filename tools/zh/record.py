"""Record zh/voice/script.tsv with ElevenLabs into build/voice: one clip for every page.

A text is read whole, for the flow, and cut between its pages. What was paid for is kept: a text is only sent
again if its words, tone or voice changed, or to replace a take listed in build/voice/redo.txt.

usage: record.py LIMIT [REGEX]   LIMIT: characters that may ever be sent, all runs together
"""
import array
import base64
import concurrent.futures as cf
import hashlib
import json
import re
import sys
import threading
import urllib.error
import urllib.request
import wave
from pathlib import Path

import voice

OUT = voice.ROOT / "build/voice"
API = "https://api.elevenlabs.io/v1/text-to-speech/"
RATE = 24000
SETTINGS = {"stability": 0.4, "similarity_boost": 0.8}
lock = threading.Lock()


def compose(rows):
    """(what is sent, [(start, end) of each page in it])"""
    sent, spans, tag = "", [], None
    for r in rows:
        sent += "\n" if sent else ""
        if r["tag"] != tag:
            tag = r["tag"]
            sent += f"[{tag}] "
        spans.append((len(sent), len(sent) + len(r["say"])))
        sent += r["say"]
    return sent, spans


def name(sent, voice_id):
    return hashlib.sha1(f"{voice_id}\n{sent}".encode()).hexdigest()[:16]


def pause(samples, a, b):
    """The middle of the longest pause between two times, in samples; without one, of the quietest 40 ms."""
    step = RATE // 100
    a, b = max(0, int(a * RATE)), min(len(samples), int(b * RATE))
    loud = [sum(abs(x) for x in samples[i:i + step:3]) / (step / 3) for i in range(a, b - step, step)]
    if len(loud) < 5:
        return (a + b) // 2
    best, run, floor = (0, 0), 0, max(120, min(loud) * 2)
    for i, v in enumerate(loud + [1e9]):
        if v < floor:
            run += 1
        else:
            best, run = max(best, (run, i - run)), 0
    if best[0] >= 4:
        return a + (best[1] * 2 + best[0]) * step // 2
    i = min(range(len(loud) - 3), key=lambda i: sum(loud[i:i + 4]))
    return a + (i + 2) * step


def cuts(samples, starts, ends, spans, sent):
    """Where each page ends: in the pause between its last word and the next page's first."""
    word = re.compile(r"[\w]")
    out = [0]
    for (s0, e0), (s1, e1) in zip(spans, spans[1:]):
        last = max((i for i in range(s0, e0) if word.match(sent[i])), default=e0 - 1)
        first = min((i for i in range(s1, e1) if word.match(sent[i])), default=s1)
        out.append(max(out[-1], pause(samples, (starts[last] + ends[last]) / 2, (starts[first] + ends[first]) / 2)))
    return out + [len(samples)]


def write(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE), w.writeframes(samples.tobytes())


def ask(voice_id, sent, key):
    body = {"text": sent, "model_id": "eleven_v4", "language_code": "zh", "voice_settings": SETTINGS}
    request = urllib.request.Request(f"{API}{voice_id}/with-timestamps?output_format=pcm_{RATE}", json.dumps(body).encode(),
                                     {"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as r:
        return json.load(r)


def answer(file, ask):
    """What was paid for goes to disk before anything can reject it, and is not asked for again."""
    if not file.exists():
        got = json.dumps(ask())
        file.with_suffix(".part").write_text(got)
        file.with_suffix(".part").rename(file)
    return json.loads(file.read_text())


def main():
    limit, only = int(sys.argv[1]), re.compile(sys.argv[2] if len(sys.argv) > 2 else "")
    key = (Path.home() / ".config/elevenlabs/key").read_text().strip()
    ids = json.loads((voice.ROOT / "build/voice-sample/voices.json").read_text())
    (OUT / "takes").mkdir(parents=True, exist_ok=True)
    spent_file, redo_file = OUT / "spent.txt", OUT / "redo.txt"
    spent = [int(spent_file.read_text()) if spent_file.exists() else 0]
    redo = set(redo_file.read_text().split()) if redo_file.exists() else set()
    texts = {}
    for r in voice.script(voice.ROOT):
        texts.setdefault((r["key"], r["speaker"]), []).append(r)
    jobs = {}
    for (k, who), rows in texts.items():
        if only.search(f"{who} {k}"):
            sent, spans = compose(rows)
            jobs[name(sent, ids[who])] = (ids[who], sent, spans)

    def one(job):
        take, (voice_id, sent, spans) = job
        done = OUT / "takes" / f"{take}.json"
        if done.exists() and take not in redo:
            return "kept"
        raw = OUT / "takes" / f"{take}.raw.json"
        price = 0 if raw.exists() else len(sent)
        with lock:
            if spent[0] + price > limit:
                return "over the limit"
            spent[0] += price
            spent_file.write_text(str(spent[0]))
        try:
            r = answer(raw, lambda: ask(voice_id, sent, key))
        except urllib.error.HTTPError as e:
            with lock:
                spent[0] -= price
                spent_file.write_text(str(spent[0]))
            return f"HTTP {e.code} {e.read()[:200]}"
        except OSError as e:
            return f"lost: {e}"
        samples = array.array("h", base64.b64decode(r["audio_base64"]))
        times = r["alignment"]
        if "".join(times["characters"]) != sent:
            return f"times of other words, delete {raw} to record it again"
        ends = cuts(samples, times["character_start_times_seconds"], times["character_end_times_seconds"], spans, sent)
        for n, (a, b) in enumerate(zip(ends, ends[1:])):
            write(OUT / "takes" / f"{take}_{n}.wav", samples[a:b])
        done.write_text(json.dumps({"sent": sent, "pages": [sent[a:b] for a, b in spans],
                                    "starts": times["character_start_times_seconds"],
                                    "ends": times["character_end_times_seconds"]}, ensure_ascii=False))
        raw.unlink()
        with lock:
            if take in redo:
                redo.discard(take)
                redo_file.write_text("\n".join(sorted(redo)))
        return "recorded"

    count = {}
    with cf.ThreadPoolExecutor(4) as pool:
        for result in pool.map(one, jobs.items()):
            count[result] = count.get(result, 0) + 1
    print(count, "sent so far:", spent[0])
    if set(count) - {"kept", "recorded"}:
        sys.exit(1)


if __name__ == "__main__":
    main()
