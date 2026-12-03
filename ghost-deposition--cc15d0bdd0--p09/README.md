# Ghost Deposition · 词尾质询

**交付 V3** · [已审源码 ce7fba87](https://github.com/juglanshutao-sudo/codex-random/tree/ce7fba87ea1e39b12755e9655beef7d60109a73b/ghost-deposition--cc15d0bdd0--p09) · [p04 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P09/p04-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

两人共用一段英文字母。出字时你可以私下封存打算拼出的单词，也可以空着。对手必须决定是接着拼，还是要求公开你刚才留下的证词。比如同样面对 **GH**，前一手若封存了 **GHOST**，质询者受罚；若没有封存，出字者受罚。玩到有人集齐五个罚字 **G H O S T** 为止。

批次 `20261202-cc15d0bdd0`，P09，类别 B，负责人 `/root/p09`。网页版和终端版使用同一套 Python 规则。英文界面配英文字库。仅需 Python 3.9 或更高版本，无第三方运行依赖。

## 从本目录运行

```sh
python3 -B play.py
```

在浏览器打开 `http://127.0.0.1:8769`。默认与 The Ghost 对局，**Change mode → Two players** 可在同一台设备交接。可用 `--port 8770` 指定端口。服务保存在当前 Python 进程的内存中，同一浏览器刷新可继续。停止进程会结束未导出的对局。

```sh
python3 -B play.py --terminal solo
python3 -B play.py --terminal duo
python3 -B play.py --demo
python3 -B check.py
```

终端每次先输入一个字母，再输入不回显的拟词，空行表示虚张声势。输入 `?` 质询，输入 `/words GHO` 查词。交接时让出设备，避免看到对方按键。用重定向可以输入公开的演示赛。

## 玩一局

1. 在 **Letter** 输入 A–Z 的单个字母。同一手在 **Sealed witness** 输入以新前缀开头的较长拟词，或留空，然后 **Play letter**。字母可以随意加，即使词库没有该前缀也能继续。
2. 形成词库内的完整单词时立刻罚最后一人。例如 **GAME** 一旦成词，不能再靠更长的拟词脱身。
3. **Challenge** 打开上一手的密封输入。符合前缀、比前缀长且在词库中的证词使质询者受罚；空证、前缀不符或未收录则罚出字者。事后无法补写。每轮一罚，败者先开下一轮。
4. **Word index** 可随时按前缀查询全部词条。点 **Open match record**，用 **Round** 定位轮次、**Previous action / Next action** 逐手查看、**Jump to a ruling** 跳到指定质询或终词裁决。已完赛记录会公开全部密封证词，点击 **Download record** 取得 JSON。之后在任何新赛桌的笔录中点 **Open a saved match**，即可读回已完赛文件。

**两人体验示例**：Player One 出 G、封存 GHOST，Player Two 出 H、封存 GHOST；交接给 Player One 后点 Challenge，查看 GHOST 正确举证、Player One 获得 G。下一轮 Player One 出 X 并留空，Player Two 质询，即可看到同为质询、责任相反的裁决。

## 词库与来源

`words.txt` 是本项目逐字母起草、去重、人工选词并排序的 2,854 个常见英语词形，全部为 A–Z 大写，每词 4–9 字母。也收录部分屈折形式，判断只依据文件中的实际词形，不做复数推导或拼写纠正。游戏、电脑及双方共用这一版本，其他词典中的有效词也可能未收录，查阅 Word index 即可预判。该列表没有从 Ubuntu、Scrabble、网上单词表、参考文章或其他第三方词典复制。就本项目自编词表的选择及编排，按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。源码、版式和截图均在本项目内生成，界面只用本地系统字体，运行不取网络素材。

## 交付与验收

| 承诺与难点 | 可复验证据 |
|---|---|
| 公开前缀和私下拟词独立，死前缀可虚张声势，质询不能改证 | `evidence/v0.py` 的四个判例；规则检查比较同一前缀的真证、空证、伪证。活动对局的 JSON 视图不返回落字的私证。 |
| 可完成双人和人机整场，逐轮累积输赢 | 终端双人实际输入及输出为 `evidence/terminal-input.txt`、`terminal-run.txt`。25 个固定种子的人机对局全部结束；60 对相同种子、不同私证的电脑决策一致。 |
| 已封证、无证、成词有不同判决，整场记录可复查 | `evidence/match.json` 例赛八轮、罚字 5∶3。测试从每一个落字、证词与质询重新推演该比赛，核对每轮比分及最终公开记录。 |
| 从真实浏览器打完、导出并重新读取文件 | `evidence/browser_check.py` 分别使用 1280×820、390×844 视口，查词、检查输入错误、热座交接、刷新、完成五回合并读回导出 JSON。结果见 `evidence/browser-run.txt`；实操截图为 [桌面](evidence/desktop.png) 和 [小屏](evidence/phone.png)。 |

```sh
python3 -B evidence/v0.py
python3 -B play.py --demo > /tmp/ghost-demo.json
diff evidence/match.json /tmp/ghost-demo.json
python3 -B play.py --terminal duo < evidence/terminal-input.txt
python3 -B check.py
```

浏览器自动复验额外需要 Python Playwright 和 Chromium。保持 `python3 -B play.py` 运行，在另一个终端执行下列命令。脚本实际打开浏览器，并在 evidence 下重拍图片。可用 `GHOST_TEST_URL` 指向不同本地端口，`CHROMIUM` 指定浏览器可执行文件。

```sh
CHROMIUM=/usr/bin/chromium python3 -B evidence/browser_check.py
```

## 版本记录

**V0 — 同一前缀的责任。** 在只有两词的词库上先实验：GH 封 GHOST 与空证产生相反输家，GX 无质询继续，完整 GHOST 立即结算。保留了 [四组实际输出](evidence/v0.txt) 和 [四种界面方向的取舍](evidence/design.md)。此时还没有多回合、电脑或交接。

**V1 — 完整赛桌。** 单步实验扩展为带历史状态的五罚制；由服务端持有拟词，电脑只读公开前缀，标准合法续接子树采用胜负递推，并穿插试探质询或走虚构分支。单手、整场、终端及两个浏览器尺寸分别实跑。作者打开实拍图核对：桌面可同时看到 GH、可输入动作和轮笔录；窄屏先见字串和按钮，再下滚看罚字与笔录。现阶段的未解问题包括新手怎样权衡质询、如何在复盘中快速定位导致一罚的那一手，以及浏览器停服后的续局。等待独立评审。

## 三项实际参照

2026-12-02 打开原文阅读以下具体部分，仅借鉴规则、方法与交互观察。

| 参照与实际观察 | 起点 → V1 的具体差距 |
|---|---|
| [Ghost 规则汇总，Rules 段](https://en.wikipedia.org/wiki/Ghost_%28game%29)。逐字延长、质询能举词、集齐 GHOST 淘汰。 | V0 只有一次判定；V1 增加五罚赛制与败者先开。这里是预先密封拟词的明示变体，终词自动判罚、固定词表也消除了口头争词环节。 |
| [Randall Munroe 的 Ghost 求解实录](https://blog.xkcd.com/2007/12/31/ghost/)。开局的强制胜负随词库变化，作者从可取胜子树裁出少量必胜拼法。 | V0 无对手；V1 对自编词库逐前缀递推，并让电脑主动诈唬。递推只覆盖双方诚实续字的子游戏，整场质询决策尚未建模对手习惯或证明最优。 |
| [Chess.com 的 Chess Notation，What Is Chess Notation?](https://www.chess.com/terms/chess-notation)。双方落子时同步记谱，玩家可顺着带回合的记录还原局势。 | V0 只输出裁决；V1 即时记每个前缀、选手，赛后开放证词、罚字与 JSON。仍以按轮展开为主，缺少逐手导航与挑战关键帧。 |

## 目录

- `game.py` 为状态机、电脑策略与按时点脱敏的公开视图，`words.txt` 为裁决词表。
- `play.py` 为本地 HTTP 服务、终端版、确定性演示入口。浏览器视图位于 `web/`。
- `check.py` 检查规则边界、隐藏信息、电脑决策与整场复盘，`evidence/` 保存实验脚本、输入、输出、截图和真实操作复验脚本。

## 评审后的版本

**V2 — 质询判罚回到桌面。** 批次的 P04 实跑评审与两份盲看均指出，GH 的按钮没有说明质询谁、谁承担代价；笔录少计一次质询；链接图标在两端显示成方框。现在只在已有上手时显示质询对象、前缀、举证成立与失败的双方责任。每次质询单列为一个公开动作，之后列出获得哪个罚字、举证是否成立。已移除多余的链接图标。输入 G 封 GADGET、H 封 GHOST；在 GH 交接和第一轮质询完毕时，公开接口都没有 GADGET，终局记录才可见。变动前截图存放于 evidence 根目录，新截图与浏览器复验日志见 `evidence/v2/`。


**V3 — 从落字回到决定胜负的一手。** 针对 P04 发现的记谱缺口与 Chess.com 实时记谱参照，V3 可按轮、逐个动作或直接跳到某个裁决。选中的动作显示当事双方、当时字串、裁决理由以及动作之后的双方累计罚字。成词轮的最后一个字母就是关键动作，质询轮则在最后一个字母后另记质询。原有 V1 导出可重新打开；故意改写质询人、输家或比分等导致无法按规则重现时，查看器给出错误，允许重新选文件。导入只在本机服务重演，允许读取至多 8 MiB 的完整对局。验证的是规则与记录的一致性，文件没有签名。活动对局仍只在服务进程内存中：浏览器刷新可继续，停服只能重开已导出的完赛笔录。

| 真实双人轮次 | 关键行为 | 罚字累计（Player One / Player Two） |
|---|---|---|
| 1 | One 质询 Two 的 GH，GHOST 成立，One 得 G | 1 / 0 |
| 2 | Two 质询 One 的 X，无证，One 得 H | 2 / 0 |
| 3 | Two 补 E 形成 GAME，Two 得 G | 2 / 1 |
| 4 | One 质询 Two 的 Q，QUEEN 成立，One 得 O | 3 / 1 |
| 5 | One 质询 Two 的 AB，APPLE 前缀不符，Two 得 H | 3 / 2 |
| 6 | One 质询 Two 的 Z，ZEBRA 成立，One 得 S | 4 / 2 |
| 7 | Two 质询 One 的 B，BZZZ 未收录，One 得 T，Two 获胜 | 5 / 2 |

桌面与小屏 Chromium 各实际完成上表七轮。均在全新的浏览器会话中打开导出文件，定位 GH、X、GAME 三次裁决，检查首末动作的按钮边界，并检查重开前后原赛桌状态一致。原始逐轮输出见 [V3 浏览器运行记录](evidence/v3/browser-run.txt)，实拍见[桌面逐手回放](evidence/v3/desktop-replay.png)、[小屏逐手回放](evidence/v3/phone-replay.png)，两端赛桌截图及实际下载 JSON 同在该目录。两人是同设备的两个席位，本轮测试由浏览器脚本依次操作两个席位。交接时只返回公开前缀；完赛前任何落字帧均不显示私证，已触发的质询有单独的举证裁决帧。

本目录内执行下列命令复核。浏览器脚本需要正在运行的本地服务；可设置 `GHOST_TEST_OUT` 将新截图放在指定目录。

```sh
python3 -B check.py
python3 -B play.py --verify evidence/match.json
python3 -B play.py --verify evidence/v3/desktop-match.json
CHROMIUM=/usr/bin/chromium python3 -B evidence/browser_v3.py
```

V3 的 9 个规则检验同时覆盖旧文件与篡改后的关键字段。源码中 `replay.py` 独立重演归档动作，`web/reader.js` 负责只读导航与文件错误恢复。仍待独立复验；对熟悉英语词表程度不同的玩家，电脑试探频率的体验差异尚未做用户研究。
