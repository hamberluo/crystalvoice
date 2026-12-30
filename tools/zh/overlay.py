#!/usr/bin/env python3
"""Mirrors the source tree into the Chinese build's own directory, so its objects never mix with the English ones.

usage: overlay.py --out DIR [--root SOURCE]
Unchanged files keep their mtime (make rebuilds only what moved); build products in DIR are left alone. It never
deletes: a file copied earlier that is gone from the source stops it, so a stale include cannot go unnoticed.
DIR/.overlay lists what was copied. Texts that are translated are replaced in the copies,
and the font and the translations are generated into DIR/zh.
"""
import argparse
import filecmp
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import dex
import font
import keyboard
import names
import text
import ui

ROOT = Path(__file__).resolve().parents[2]
SKIP = ("docs/", "tests/", "screenshots/", ".github/")


def sources(root):
    out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root, check=True,
                         capture_output=True, text=True).stdout
    return {f for f in out.split("\0") if f and not f.startswith(SKIP) and (root / f).is_file()}


def mirror(src, dst, changed=None):
    """Copies src, or writes what `changed` says it should contain."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if changed is not None:
        font.write(dst, changed.encode())
        return
    if dst.exists() and filecmp.cmp(src, dst, shallow=False):
        return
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
    try:
        glyphs = font.build(font.collect(root / "zh/text"), out / "zh")
    except font.MissingGlyph as error:
        sys.exit(str(error))
    changed, translations = text.inject(root, glyphs)
    changed.update(names.tables(root, glyphs))
    changed.update(dex.inject(root, glyphs))
    changed.update(ui.replace(root, changed, glyphs))
    font.write(out / "zh/zh_text.asm", translations.encode())
    font.write(out / "zh/zh_names.asm", names.drawn(root, glyphs).encode())
    font.write(out / "zh/zh_keyboard.asm", keyboard.asm(root, glyphs).encode())
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda name: mirror(root / name, out / name, changed.get(name)), sorted(files)))
    manifest.write_text("".join(f"{name}\n" for name in sorted(files)))


if __name__ == "__main__":
    main()
