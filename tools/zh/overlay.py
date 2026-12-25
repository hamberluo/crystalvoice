#!/usr/bin/env python3
"""Mirrors the source tree into the Chinese build's own directory, so its objects never mix with the English ones.

usage: overlay.py --out DIR [--root SOURCE]
Unchanged files keep their mtime (make rebuilds only what moved); build products in DIR are left alone. It never
deletes: a file copied earlier that is gone from the source stops it, so a stale include cannot go unnoticed.
DIR/.overlay lists what was copied. The font is generated into DIR/zh from the characters the tables use.
"""
import argparse
import filecmp
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import font

ROOT = Path(__file__).resolve().parents[2]
SKIP = ("docs/", "tests/", "screenshots/", ".github/")


def sources(root):
    out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, check=True,
                         capture_output=True, text=True).stdout
    return {f for f in out.split("\0") if f and not f.startswith(SKIP) and (root / f).is_file()}


def mirror(src, dst):
    if dst.exists() and filecmp.cmp(src, dst, shallow=False):
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)  # a new mtime, whatever the source's is
    shutil.copymode(src, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    out, root = args.out, args.root
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / ".overlay"
    files = sources(root)
    old = set(manifest.read_text().splitlines()) if manifest.exists() else set()
    stale = sorted(name for name in old - files if (out / name).exists())
    if stale:
        sys.exit(f"gone from the source but still in {out}, take them out by hand:\n" + "\n".join(stale))
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda name: mirror(root / name, out / name), sorted(files)))
    manifest.write_text("".join(f"{name}\n" for name in sorted(files)))
    try:
        font.build(font.collect(root / "zh/text"), out / "zh")
    except font.MissingGlyph as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
