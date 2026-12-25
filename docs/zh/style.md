# 译文语气

官方中文版宝可梦的口吻：短句、口语、积极，不带网络流行语。梗换成中文读者能懂的说法，不硬译。

## 规则

- 每页最多两行，每行 12 个汉字。只写句子和翻页，换行由工具排。
- 主角用“你”，不用“您”。旁白和说明不写“你”，能省就省。
- “的”“得”“地”分清：定语用“的”，补语用“得”，状语用“地”。
- 预设主角名沿用英文版：前两种形象用《水晶》的 8 个，后两种用本作默认名，再加《金／银》的男生名（第三种是男孩）和《火红／叶绿》的女生名（第四种是女孩）。中文名要看得出性别。
- 专名用术语表和 `names.tsv` 里的译法，不临时另译。HP、PP、Lv. 保留英文。
- 省略号用“……”，一次最多两组。感叹号一次一个。
- 英文说话人前缀（`Elm:`）保留为“空木博士：”，同一段对话只在开头出现一次。

## 名称出处

`names.tsv` 和 `glossary.tsv` 的 `source` 列，按这个顺序取：

- `PokéAPI`：官方简体中文名，https://github.com/PokeAPI/pokeapi （`acf7a9d`）
- `PKHeX`：简体中文地名、道具和人物文本，https://github.com/kwsch/PKHeX （`3937423`）。《金／银／水晶》和《心金／魂银》没有官方中文版，这部分是社区通行译名
- `52poke`、`萌娘百科`：搜索结果里显示的条目内容，没有逐页打开核对
- `自译`：以上都没查到，或是本作原创

## 角色

| 角色 | 口吻 |
|---|---|
| 空木博士 | 温和、热心，一激动就话多，用“我们”拉近距离 |
| 妈妈 | 亲切、爱叮嘱，用“哦”“呀”，但不啰唆 |
| 琴音 | 青梅竹马，活泼直接 |
| 劲敌 | 冷、短、带刺，不用语气词，不说脏话 |
| 阿速 | 骄傲、讲究，谈到鸟宝可梦和父亲时才动感情 |
| 带路爷爷 | 爱教人的热心老人，慢悠悠，自称“我” |
| 宝可梦爷爷 | 爽朗、好奇，见到新东西就高兴 |
| 大木博士 | 长辈口气，简练有威望 |
| 光圣长老（喇叭芽之塔） | 平静，略带文气，不用文言 |

## 样例

`/` 表示翻页。

**劲敌**
> You got a #mon at the Lab. What a waste. A wimp like you.
> 你在研究所拿到了宝可梦吧。/真是浪费。给了你这种没用的家伙。

> I'm going to be the world's greatest #mon trainer.
> 我会成为世界上最强的宝可梦训练家。

**阿速**
> People say you can clip Flying-type #mon's wings with a jolt of electricity… I won't allow such insults to bird #mon!
> 听说有人觉得，只要放电，就能击落飞行属性宝可梦的翅膀……/我可不允许别人这样小看鸟宝可梦！

> The Zephyr Badge enables you to command #mon, even traded ones, up to Lv.20. Here--take this too.
> 有了飞翼徽章，Lv.20以下的宝可梦都会听你的话，交换来的也一样。/来，这个也拿去吧。

**带路爷爷**
> You're a rookie trainer, aren't you? I can tell! That's OK! Everyone is a rookie at some point!
> 你是新手训练家吧？我一眼就看出来了！/没关系，谁都是从新手过来的嘛！

> This is the sea, as you can see.
> 这里就是大海啦，看也看得出来吧。

**宝可梦爷爷**
> Hello, hello! You must be Chris. Prof.Elm said that you would visit.
> 你好，你好！你就是克丽丝吧。/空木博士说过你会来。

> Life is delightful! Always, new discoveries to be made!
> 人生真是愉快啊！总有新的发现在等着我们！

**大木博士**
> Oak: Aha! So you're Chris!
> 大木博士：哦哦！原来你就是克丽丝啊！

> Go meet many kinds of #mon and complete that #dex!
> 去认识各种各样的宝可梦，把那本图鉴填满吧！
