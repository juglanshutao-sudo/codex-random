# 两个人能否在同一拍切好一张馆藏卡？

画面操作员让开场卡留在 OBS 的 Program，下一幅题签卡预置在 Preview。校对员发出 `Proof` 表示题签已核，讲解员发出 `Go` 表示翻页。操作员执行 `Cut`，记录员在纸上划一道记号 `Beat`。他们只看到这一拍和此前收到的信号。四张约定使用这一套流程。[真实操作、离散假设与四份冻结输入](freeze.md)

| 彩排前可选的约定 | 现场怎么做 | 穷举给出的依据 |
|---|---|---|
| 切后记拍 | 校对已到，听到 Go 就切；过一拍记号，即使当拍没人说话。 | 四种走向均可分派，共一套在线动作表。 |
| 切前恰好一拍预告 | 如必须精确提前，请讲解员增加可观察的前置信号，再为新约定建模。 | 四种走向分别有解，共同历史在第 1 拍出现矛盾。 |
| 提前一至两拍提醒 | 第 1 拍就划记号。Go 在第 2 拍来则提前一拍，在第 3 拍来则提前两拍。两个信号同拍到齐可切。 | 预先知道走向时可拼成 16 张动作表，其中只有一张现场能执行。 |
| 校对也可能晚到第 3 拍 | 若仍要求同拍翻页，先调整校对交接或翻页口令，再检查新约定。 | 六种走向中，Go=2、Proof=3 本身就没有合规切换时刻；预先知道也无济于事。 |

### 看见什么才行动

精确预告的两个证人是 `(Proof=2, Go=2)` 和 `(Proof=2, Go=3)`。第 0、1 拍都没有信号。两人到第 1 拍掌握的信息完全一样。此时划记号，在第二个世界早了两拍；此时等待，在第一个世界就错过唯一时机。完整证书还覆盖了在这拍尝试切换等其他动作。[可独立核验的反制树](evidence/exact-lead.counter.json)

无信号也提供信息。采用切后记拍时，若第 1 拍收到 Proof，第 2 拍什么也没听到，按约定 Go 只能在第 3 拍来。第 2 拍等待，第 3 拍听到 Go 才切，第 4 拍安静时仍要记号。采用提前一至两拍时，即使第 1 拍无人发声也要记号；若第 2 拍同时收到 Proof 与 Go，这拍就切。[安静一拍的实走记录](evidence/post-quiet.jsonl) · [同拍双信号的实走记录](evidence/wide-joint.jsonl)

### 拿着策略走五拍

从 **P15 项目目录**运行，使用 Python 3.10 或以上版本。第一条命令打开本轮留存的可执行图。第二条让另一人扮演环境，逐拍输入当拍口令，空拍按回车，同拍输入 `Proof,Go`。每行 `act` 是当拍应做的动作。缺失最后期限内应到的信号、拍号错序或观测流提早结束，都应中止这轮排练。

```sh
python3 -B clock.py dispatch rehearsal/post.json rehearsal/evidence/post.graph.json --observations rehearsal/quiet.jsonl
python3 -B clock.py dispatch rehearsal/wide-lead.json rehearsal/evidence/wide-lead.graph.json --interactive
```

要交换策略文件，先合成一棵树，再导出图，对重新打开的文件回放所有隐藏走向。以下命令将新文件写入当前目录；也可换成自己的输出路径。

```sh
python3 -B clock.py check rehearsal/post.json --out card.policy.json
python3 -B clock.py compact rehearsal/post.json card.policy.json --out card.graph.json
python3 -B clock.py replay rehearsal/post.json card.graph.json --all --replay-budget 20
python3 -B clock.py verify-counter rehearsal/exact-lead.json rehearsal/evidence/exact-lead.counter.json --verify-budget 138
```

### 怎样读结果

`check` 的 `CONTROLLABLE` 给出覆盖全部走向的策略。`UNCONTROLLABLE` 的原因可能是同一历史上动作矛盾，也可能是一个走向根本无法排程。`verify-counter` 的 `VERIFIED` 确认所给**反证**有效。`replay` 的 `VERIFIED` 说明所选回放通过；要覆盖全部走向须用 `--all`。

`UNKNOWN` 表示这次计算或核验用尽预算。保留原约定，提高触顶的预算再查。排练者应先读报告里的 `status`，因为成功算出结果和预算不足都可以正常退出。例如，覆盖切后记录的四个走向需要 20 个世界拍，给 19 只会返回 `UNKNOWN`、已验证 0 条。精确预告的反证预算 137 返回 `UNKNOWN`，138 才核验通过。篡改原反证时，删除一个动作分支和换入不属于该观察历史的证人均被拒绝。[实际命令核对结果](evidence/delivery.json)

### 独立穷举与复现

穷举器只读四张约定，独立枚举每个世界的 25 种 `(Cut, Beat)` 时刻，再从各世界合法排程中各选一份。对每个相同的观察前缀，所选排程都必须给出同一个当拍动作。这样可以分开计算知晓未来的组合和现场可执行的组合。计数只覆盖能实际走到的历史。四案共检查 450 个“世界 × 排程”组合。把新信号改到当拍行动之后才揭晓，四案的在线动作表数均为零；即使切后才记拍，操作员也来不及满足“Go 当拍切”的约定。[逐世界穷举、冲突与空拍推论](evidence/oracle.json)

```sh
python3 -B rehearsal/oracle.py
python3 -B rehearsal/check_delivery.py
```

两种正案各有四个走向。核对程序通过管道每次只送一拍观测，收到行动后才送下一拍，分别重开树和图，并交换同拍两个口令的输入次序。结果还覆盖预算恰够和少一单位的两侧，以及反证篡改。以上是软件与排练约定的验证；人工反应时间、OBS 设备时延、丢失口令及实际录屏质量均未测量。

批次 `20261202-55ca865826` · P15《不确定时钟》· 续做单 `FDEEP-55CA86-P15-R1`。原 127 个小网络及 V3 校验仍见[项目说明](../README.md)。

[独立复验报告与原始运行记录](review/README.md) · [被审候选提交](https://github.com/juglanshutao-sudo/codex-random/commit/446443e29cd7426c993ef5b731f40455b41ff4c4)
