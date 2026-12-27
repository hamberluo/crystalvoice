"""What no test has shown yet: the menus, interface strings and texts whose bytes the game never read.

usage: unseen.py FOLDER...   the folders that GBRUN_READ named while the tests ran
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "polishedcrystal-zh-3.3.0.gbc"
sys.path[:0] = [str(ROOT / "tools/zh"), str(ROOT / "tools/zh/runner"), str(ROOT / "tests/zh")]


def read_bytes(folders):
    """A number with a bit for every byte that was read."""
    seen = 0
    for folder in folders:
        for f in Path(folder).iterdir():
            seen |= int.from_bytes(f.read_bytes(), "little")
    return seen.to_bytes(ROM.stat().st_size // 8 + 1, "little")


def symbols():
    from gbrun import load_symbols
    return {name: (bank * 0x4000 + (addr & 0x3FFF) if addr >= 0x4000 else addr)
            for name, (bank, addr) in load_symbols(ROM.with_suffix(".sym")).items() if addr < 0x8000}


def menus():
    """(file, label) of every menu_coords in the built sources."""
    for path in sorted(p for d in ("engine", "home", "maps", "zh") for p in (ROOT / "build/zh" / d).rglob("*.asm")):
        glob = label = None
        for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
            if m := re.match(r"(\.?\w+):", line):
                label = m[1]
                glob = glob if label.startswith(".") else label
            elif re.match(r"\s*menu_coords ", line):
                yield str(path.relative_to(ROOT / "build/zh")), glob + label if label.startswith(".") else label


def main():
    seen = read_bytes(sys.argv[1:])
    hit = lambda at: seen[at >> 3] >> (at & 7) & 1
    where = symbols()
    out = {"menus": [], "strings": [], "texts": []}
    total = dict.fromkeys(out, 0)
    for file, label in dict.fromkeys(menus()):
        total["menus"] += 1
        if label not in where:
            out["menus"].append(f"{file} {label} ?")
        elif not hit(where[label] + 1):
            out["menus"].append(f"{file} {label}")
    import text
    import ui
    from oracle import codes
    rom = ROM.read_bytes()
    for r in ui.read(ROOT):
        zh = r["zh"].rstrip("@")
        try:
            data = b"".join(codes()[c] for c in zh)
        except KeyError:
            data = b""
        spots = [m.start() for m in re.finditer(re.escape(data), rom)] if len(data) > 1 else []
        total["strings"] += 1
        if not any(hit(s) for s in spots):
            out["strings"].append(f"{r['file']} {r['en']} {r['zh']}" + ("" if spots else " ?"))
    maps = {n: at for n, at in where.items() if n.startswith("ZhText_")}
    for name, at in maps.items():
        if name.startswith("ZhText_maps_") or "_phone_text_" in name:
            continue
        total["texts"] += 1
        if not hit(at):
            out["texts"].append(name)
    for kind, left in out.items():
        print(f"== {kind}: {len(left)} of {total[kind]} never shown")
        print("\n".join(left))


if __name__ == "__main__":
    main()
