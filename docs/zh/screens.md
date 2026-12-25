# 画面清单（任务 8）

开场设置、主菜单、背包、商店、电脑。字串在 `zh/text/ui.tsv`；要重排的画面在源码里写 `if DEF(ZH)`。
“第二组”指 `ZhEnterBank1`：满屏文字改用显存 bank 1 的图块，字数不受主池（83 块，约 28 字）限制。

| 画面 | 源码 | 字的来源 | 与英文版不同之处 |
|---|---|---|---|
| 主菜单、存档信息 | `main_menu.asm`、`intro_menu.asm` | 主池 | 星期与时间同一行 |
| 版本不符 | `intro_menu.asm` | 第二组 | 按 A 或 B 回标题画面 |
| 设置、开场规则 | `options_menu*.asm`、`initial_options_menu.asm` | 第二组 | 项目名与取值同一行 |
| 时钟、是／否、开始菜单 | `timeset.asm`、`menu.asm`、`start_menu.asm` | 主池 | 是／否框高一行 |
| 背包 | `pack.asm`、`tmhm2.asm` | 第二组 | 数量与名称同一行 |
| 商店 | `mart.asm` | 第二组 | 价格与名称同一行，“包包”框高一行 |
| 金钱、代币、捕虫大赛框 | `menu_2.asm` | 主池 | 框高一行 |
| 电脑主菜单 | `pokecenter_pc.asm` | 主池 | 选定后先清空菜单和问句，返回时重画 |
| 家里的电脑 | `pokecenter_pc.asm` | 主池 | 有六项，不显示“要做什么？”（会被菜单盖住半行） |
| 取出、扔掉道具 | `pokecenter_pc.asm` | 第二组 | 数量与名称同一行 |
| 布置房间 | `decorations.asm` | 主池 | 打开下一层前清空上一层 |
| 宝可梦盒子 | `bills_pc_ui.asm` | 主池（图标占用 bank 1） | 右上只有两行：昵称（没起就是种族名）和携带道具；拿着道具时，第一行是手上的道具 |
| 起名 | `naming_screen.asm` | 第二组 | 键盘仍是字母 |
| 妈妈的存款 | `mom.asm` | 主池 | 无 |

## 仍是英文

- 背包口袋标签、盒子里的 Party 和 SEL MENU 是图片：任务 11。
- 盒子默认名 `Box 1`：标题栏只有一行 8px 高，放不下 12px 汉字；存档里也存的是字母。
- 起名键盘下方的 Shift、Del、End：同样只有一行高。
- 邮件的书写画面未核对：任务 10。
