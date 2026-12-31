# 水晶之声 · Crystal Voice

**《宝可梦 水晶版》改版 [Polished Crystal](https://github.com/Rangi42/polishedcrystal) 3.3.0 的非官方中文配音版。**

> **English:** Crystal Voice is an unofficial Chinese translation and voice-over of [Polished Crystal](https://github.com/Rangi42/polishedcrystal) v3.3.0 by Rangi42 and its contributors. It is a fork, not the original and not a new game; it has its own name because the original project asks forks not to use the word "Polished". The credit stays with them: the story, maps, Pokémon and rules are theirs. It is not made, reviewed or supported by the Polished Crystal developers. Please report its problems [here](https://github.com/hamberluo/crystalvoice/issues), not to them.

**为什么改了名字？** Polished Crystal 的作者希望改版不要用“Polished”这个词，以免和原版混淆。所以这个版本另取了名字，并注明来源；名字之外，游戏还是那个游戏。

游戏的剧情、地图、宝可梦、玩法和美术都来自 Polished Crystal，想玩英文原版或了解它的全部内容，请去[原项目](https://github.com/Rangi42/polishedcrystal)。

## 这个版本改了什么

- **中文**：剧情、菜单、图鉴、招式和道具说明。宝可梦、招式等名称优先用官方简体译名，来源记在 [docs/zh/style.md](docs/zh/style.md)。HP、PP、Lv 和图片里的文字保留英文。
- **中文配音**：剧情里说话的人都有声音，由 AI 合成。语音是单独的文件，不装也能玩。
- **没改玩法**：数值、地图和剧情与 Polished Crystal 3.3.0 相同。

版本号有两个：`3.3.0` 是所基于的 Polished Crystal 版本，`1.0.14` 是中文版自己的版本。

## 怎么玩

- 游戏是 4 MB 的 GBC ROM，各模拟器的测试结果见 [docs/zh/emulators.md](docs/zh/emulators.md)。
- 听语音需要支持 GXA 语音包的模拟器：GoGBA 7.18.0 以上。
- 存档格式与 Polished Crystal 3.3.0 相同。换版本前请先备份存档。

## 自己编译

先按 [INSTALL.md](INSTALL.md) 装好 rgbds 等工具，把 [Fusion Pixel](https://github.com/TakWolf/fusion-pixel-font) 字体放在 `tools/zh/font.py` 写的位置，然后：

```
python3 -m venv .venv && .venv/bin/pip install -r tools/zh/requirements.txt
make zh
```

得到 `crystalvoice-3.3.0.gbc`。直接运行 `make` 编出来的是未改动的英文原版 `polishedcrystal-3.3.0.gbc`。

## 有问题找谁

中文版的错字、误译、读音、花屏和死机，请提到[本仓库的 Issues](https://github.com/hamberluo/crystalvoice/issues)。**请不要去找 Polished Crystal 的作者**，除非英文原版也有同样的问题。

## 制作与致谢

中文配音版制作：Hamber（[hamberluo](https://github.com/hamberluo)）。

感谢 Rangi42、vulcandth 和所有 Polished Crystal 的贡献者，以及 [pret/pokecrystal](https://github.com/pret/pokecrystal)。完整名单和中文版用到的字体、工具、资料见 [CREDITS.md](CREDITS.md)。

`FEATURES.md`、`FAQ.md`、`CHANGELOG.md` 和 `CONTRIBUTING.md` 是 Polished Crystal 的文档，原样保留。

爱好者作品，非官方，不得用于商业用途。宝可梦的名称、角色和原游戏归任天堂、Creatures、GAME FREAK 所有。
