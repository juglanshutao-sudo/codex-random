# 半词客厅 · Prefix Parlor

在同一个片段后轮流排一个英文字母。谁先拼出四个字母以上（含四个）的馆藏词，谁输掉这轮。你也可以打出无路可走的字母，赌对方不敢质疑。对手 Ada 只记得本馆的一部分词，她的每次选择都能在回放中查看。也可以让两位真人共用终端。

![终端中 Ada 接 N，拼出 CLAN，玩家得分](evidence/table.png)

## 入座

在本目录用 Python 3.10 或更高版本运行，无需下载词库或安装依赖。游戏用英文记谱，文内命令可直接输入。Python 3.12.14 已实测。

```sh
python3 parlor.py                      # 单人，随机种子
python3 parlor.py --seed 426            # 同一副记忆卡
python3 parlor.py --duo --save game.json # 同机双人，每手自动保存
python3 parlor.py --load game.json --save game.json
python3 parlor.py --replay examples/evening.json
python3 parlor.py --study cla
```

**两手开局。** 用种子 426 入座，输入 `c`，Ada 回 `L`。输入 `a`，Ada 误接 `N`，拼出馆藏词 CLAN，你得一分。输入 `replay` 看看为什么她觉得这一步能赢，再用 `next` 进入第二轮。第一个获得三分的人赢得整场，两座轮换先手。

| 时机 | 输入 | 结果 |
|---|---|---|
| 排字时 | 单个 A–Z | 接在右边。词片段可以无效，裁判不会提前揭穿 |
| 上一手已落 | `challenge` | 上一手必须用 `prove WORD` 交出一个更长、以整段开头且已收录的四字母以上词 |
| 被质疑时 | `fold` | 放弃举证，对方得分。格式不合可重输，但提交错误词会输掉该轮 |
| 封盘后 | `replay`、`replay 1`、`study cla` | 查看本轮、指定轮或全词库的续字分析。完赛后输入 `replay all` 可通读整场 |
| 换轮或重开 | `next`、`rematch`、`restart yes` | 下一轮、完赛后换种子、用同一种子从头开始。重开会重置当前桌和自动存档 |
| 任意时刻 | `save my game.json`、`quit` | 原子写下本桌动作或退出；未指定自动保存时请先保存 |
| 查表 | `rules`、`help`、`table` | 规则、命令或重绘牌桌 |

## 谁错估了 CLA？

在任意封盘或终局输入 `compare`，可以看到某一步实际选择和可替代的字母。默认优先选双方判断不同、且公开词库存在更佳走法的一步。输入 `compare 1 4` 可精确选择第一轮回放里的第四条事件。步号包括落字、质疑、举证和结算；只有落字可比较。单人模式展示 Ada 与全库裁判各自的判断；双人模式只使用公开词树。

在示例中，Ada 接 N 后以为玩家必须接 K 完成 CLANK，忽略了更短的 CLAN。接 S 会将 CLAS 留给玩家，此时 H、P、S 都立即成词，然而 Ada 的笔记本根本没有 CLAS 分支。示例线路是双方在相同词表内诚实续字的一种最优走法。质疑及虚张声势仍由玩家自行权衡。

![重载收据后比较 N 和 S 两种选择](evidence/lesson-narrow.png)

## 可核查的裁判

[馆藏词表](lexicon.txt) 由本项目自行选择、排列常见英文词，包含 2,537 个词条，其中 2,418 个达到门槛。它是公开有限词库，未收录的英语词无法举证。ASH 等三字母词可以经过。若当前片段已经成词，哪怕还可继续延长也立即判负。最长连续虚张声势为 32 手，随后必须质疑。局中可以自行翻看公开词表，双方可先约定是否采用开卷玩法。

Ada 按种子给词打分，约 42% 进入她的笔记本。她只在自己的树上逆推，选不到必胜招时有机会虚张声势。只有裁判持有完整馆藏。回放会同时给出她当时的理由和裁判的结果。重载只接受当前词库版本，按原始命令重建比分。收据没有防篡改签名，适合本地保存和分享。

## 验证与来源

```sh
python3 test_parlor.py
python3 verify_lesson.py
python3 probe.py
python3 parlor.py --replay examples/evening.json
```

- [V0 的全部可达分叉](evidence/v0-tree.json) 与 [立项、参照及差距](docs/design.md)。
- [四轮实际对局记录](evidence/evening-replay.txt)、[可携收据](examples/evening.json)、[37 列实机终端截图](evidence/pocket.png)、[规则校验](evidence/checks.txt) 、[两本词树逐边验证与重载记录](evidence/v3-validation.txt) 与 [迭代记录](docs/iterations.md)。
- 游戏代码、词库选择编排、文稿和本项目截图采用 [MIT 许可](LICENSE)。玩法参考 WordWrangle、Peter Theobald 和 Byrdseed 的公开说明，链接及实际查阅范围见立项文档。标准库外的工具仅用于截图，没有随成品分发。

## 独立验收

复验源码为 `56b6dd6cc448`，项目树为 `c366b2e7b7da`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P10/)。
