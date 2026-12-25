# 4 MB 中文版在各模拟器上的结果

2026-12-25，`polishedcrystal-zh-3.3.0.gbc`（文本仍为英文，4 MB，MBC3 + RTC），macOS 上的 libretro 核心。
重测：libretro-mgba 用 `.venv/bin/pytest tests/zh`，其他核心用 `.venv/bin/python tools/zh/runner/other_cores.py <核心> <ROM> <输出目录>`。

| 核心 | commit | 读 bank `$80` 以上 | 开机 → 房间 → 存档 → 重启 → 继续 | 时钟 |
|---|---|---|---|---|
| libretro-mgba（GoGBA 用） | `ac1c9f21c` | 正确 | 通过 | 通过：走秒；把存档时间改成 3 小时前，继续后小时数正确 |
| SameBoy | `ea667ad` | 正确 | 通过 | 未单独测 |
| Gambatte（libretro） | `05fe2b6` | **错误**：`$80`、`$c8`、`$ff` 都读错，如 `$80` 读成 `$01` | 通过，仅因为现在还没有内容放在高位 bank | 未单独测 |

结论：4 MB 版不支持 libretro 版 Gambatte，放入字库和译文后一定会出错。能回到 2 MB 就没有这个问题（见设计文档“ROM 大小”）。

实机、烧录卡、其他独立模拟器没有测。

GoGBA 真机：2026-12-25 由 Hamber 确认，启动、存档后重进、时钟都正常。
