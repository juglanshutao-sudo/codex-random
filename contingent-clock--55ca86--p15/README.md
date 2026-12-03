# 不确定时钟

投影机在启动后第 2 至第 6 分钟之间就绪。如果规定就绪后一刻拉幕，操作员可以等信号。若规定提前一刻拉幕，每个已知工期都有排程，但操作者在第 1 分钟既不能放心拉幕，也不能放心等待。这个命令行研究工具允许流程设计者写下自己的时间窗，检查这两个问题并拿着同一份导出策略按信号逐刻执行。

当前版本 V3 支持保存可执行策略图、重新打开正策略做全情景回放，以及独立核验负证书。

## 三分钟演示

在本目录下使用 Python 3.10 或更新版本。只需标准库。所有命令都可离线运行。

```sh
python3 -B clock.py check examples/after.json --out /tmp/after.policy.json
python3 -B clock.py dispatch examples/after.json /tmp/after.policy.json --observations demo/ready4.jsonl
python3 -B clock.py replay examples/after.json /tmp/after.policy.json --all
python3 -B clock.py check examples/before.json --out /tmp/before.counter.json
python3 -B clock.py core examples/before.json
```

第一次检查打印 `CONTROLLABLE`。第二条命令在第 4 刻收到信号，第 5 刻分派拉幕，最后记录 `{"Z": 0, "Ready": 4, "Curtain": 5}`。第三条遍历五种工期。第四条产生 `UNCONTROLLABLE`。打开 [反制树](demo/before.counter.json)，沿第 0 刻的空动作走到第 1 刻。若等待，工期 2 将错过；若拉幕，工期 3 又提前了。每一种可能行动都有环境的回答。最后一条检查删去 `cue` 后能否恢复可控。

要自己扮演环境，运行下列命令，在第 0 到 7 刻逐行输入事件名。没有信号就回车，第 2 到第 6 刻任选其一输入一次 `Ready`。每次输入立刻返回一行动作。分派器不接收未来时长。管道模式用每行一个含 `tick` 与 `observe` 的 JSON 对象。文件回放会核对流是否恰好在 H 结束。

```sh
python3 -B clock.py dispatch examples/after.json demo/after.policy.json --interactive
python3 -B clock.py replay examples/after.json demo/after.policy.json --durations '{"Ready":4}'
```

## 如何写网络

[揭晓后拉幕](examples/after.json) 是完整输入。下表各边界均包含端点。

| 字段 | 含义 |
|---|---|
| `name, horizon` | 名称与最后一刻 H。唯一时钟为整数 0…H，0 ≤ H ≤ 32。 |
| `controls` | 可控事件，最多 7 个，各执行恰好一次，允许同时执行。Z 是固定在 0 的原点。 |
| `links` | 最多 8 条偶发边，每条用 `start,event,min,max` 指定唯一激活点、可观测终点与正整数工期区间。含固定工期。激活点可为 Z、受控事件或另一条边的终点，激活链必须无环。 |
| `rules` | 最多 64 条要求，`min ≤ time[to] − time[from] ≤ max`，允许负界。每条有唯一标识 id。 |
| 名称 | 事件与规则标识符从英文字母起始，其后可含字母、数字、下划线，最多 40 个字符。未知字段和重复 JSON 键均拒绝。 |

所有偶发工期的笛卡尔积构成情景集。对于每个情景，所有事件都必须在 H 以内完成；超出 H 的晚到情景仍参与全称检验。每刻先接收这一刻的**完整**揭晓集合（包括空集），再一次性提交尚未执行的可控事件子集。正工期保证当前动作不会再次触发同刻信号。历史保留之前的每次观测、行动和当前时钟。可利用“至今没有信号”。同刻反应耗时为 0。模型没有连续时间、概率、漏报或观测延迟语义，结论限定在输入声明的整数时间域和时限。

## 怎样阅读判定

先逐情景枚举每个可控事件在 0…H 的取值，按激活拓扑补全终点，检验所有差分与时限。报告列出每个情景的可行排程数、一份见证、整表遍历中各要求的违规计数。该计数可重叠。存在不可行情景时直接给出它。

每个搜索节点保存与公开历史相容的情景及其剩余排程。先按本刻可见的信号集分组。正工期和已固定的过去行动使每个情景的本刻观测唯一。每组都要有一个所有成员共同支持的动作子集，过滤动作后递归到下一刻。拒绝一个动作时必须保留至少一个反制情景或更深的反制树。终局的每个保留排程均满足全部约束。对剩余刻数归纳即可得到判定的可靠性与完备性：策略指定的动作作为存在选择；每种可出现的观测作为全称分支。导出的一棵树只选择其中一套制胜动作，空集表示本刻等待。树与输入内容指纹绑定。

设情景数 S，可控点数 C，枚举排程总数为 S(H+1)^C。默认最多查 100000 份排程和 60000 个博弈工作单位（访问节点和尝试动作各记一个）。预算耗尽输出 `UNKNOWN`，保留已完成的逐情景结果。预算按次调用生效。该计数没有给出墙钟时间或内存上限；候选排程与证书仍可能指数增长。可用 `--schedule-budget`、`--game-budget` 调整。成功运算和 UNKNOWN 的退出码均为 0，须读 JSON 状态，输入或回放错误的退出码为 2。

`core` 固定输入的整数域、时限、全部活动及观测顺序，通过逐条删除要求再次合成，返回一组足以失败的要求。当每次子检查都有确定结论时，这是按包含关系极小的一组。若全部删除仍失败，空集表示固定背景已足够。求解器没有生成连续 STNU 的可分派图，也没有最少边数保证。

## 实验、验收与复现

V0 的先验预期、两项难点、主要误判风险、独立小实验和版本指纹保存在 [启动记录](iterations/v0/plan.md) 与 [原始输出](evidence/v0/probe.json)。V1 加入通用有界网络、带激活链的博弈、反制证书、手动交互和全情景回放。验收使用相同网络、相同时间域和同刻顺序。

| 样例/变量 | 预知工期逐情景可行 | 有统一在线策略 | 原因 |
|---|---|---|---|
| after, before, same_tick | 三者皆是 | 是、否、是 | 唯一变化是拉幕相对 Ready 的间隔 +1、−1、0 |
| horizon | 否 | 否 | H=3 且 Ready=3 时，后移一刻越界 |
| simultaneous | 是 | 是 | L、R 可一同揭晓，A、B 可同时提交 |
| two_stage | 是 | 是 | 可控 Start 激活 Ready；Ready 激活 Sound，另有独立 Badge |
| origin | 是 | 是 | H=0，只有固定原点 |

独立真值程序逐个情景列出完整排程，然后尝试为每个情景选一个排程，要求任意两份在首次不同观测前发出一致动作。该程序直接按输入算时刻与要求，不调用求解器或模型的排程、约束检查逻辑。对每个正例，另一段检查逐行重建导出策略的所有情景回放，并核对所有工期和时间窗。固定种子 331107 的 120 个小网络，加上上述 7 个边界实例，共 127 例：46 个可控、6 个仅逐情景可行、75 个含不可行情景，真值比对零差异。正例共逐一审计 127 条回放。随机例仅覆盖 1–2 个可控事件和 1–2 条偶发边，样本比例不估计真实流程的可控率。

```sh
python3 -B iterations/v0/probe.py > /tmp/clock-v0.json
cmp /tmp/clock-v0.json evidence/v0/probe.json
python3 -B experiments/verify.py > /tmp/clock-trials.json
cmp /tmp/clock-trials.json evidence/v1/trials.json
python3 -B experiments/boundaries.py > /tmp/clock-bounds.jsonl
cmp /tmp/clock-bounds.jsonl evidence/v1/boundaries.jsonl
sha256sum -c evidence/v3/SHA256SUMS
```

[逐例原始网络与指标](evidence/v1/trials.json) · [18 项接口与边界实测](evidence/v1/boundaries.jsonl) · [五种工期的完整动作轨迹](evidence/v1/after.replays.json) · [人手可改的观测输入](demo/ready4.jsonl)。V1 留下的两项问题是负证书能否独立核验，以及规模与预算如何约束使用。V2、V3 的测量见下文。

## 需求与参照

- Morris 在论文第 1 节说明，流程时长受外界控制时，普通可行排程无法保证执行；第 2 节以具体时刻的观测历史定义动态策略，并明确包含当前时刻。这直接决定了本工具同刻观测先于行动的顺序。文中的带标签距离图算法面向更广时间域，此处的基线是完整有限枚举。[Morris 2014，全文](https://ntrs.nasa.gov/api/citations/20140008604/downloads/20140008604.pdf)
- Hunsberger 与 Posenato 从可分派图的边数分析实时执行成本，将特定最小化步骤改进至三次复杂度。本项目选择导出操作员可走过的显式策略树，分支直接对应信号，因而承担显式树大小的代价。[TIME 2024 论文](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.TIME.2024.11)
- CSTNU Tool 的 Introduction 与 Benchmarks 区分一致性、可分派性与动态可控性，说明流程执行器只能实时观察工序结束，并按网络类别维护不同基准。本工具采用其需求背景，以自建离散真值和同形反例作对照；实验未运行该 Java 工具。舞台案例和随机数据均为本项目自制，未使用现场演出数据。[CSTNU Tool](https://profs.scienze.univr.it/~posenato/software/cstnu/)

源码、脚本和自制样例按 [MIT 许可证](LICENSE) 提供。实验记录使用 Python 3.12.14 和 GNU sha256sum；运行时无外部包、服务与下载。作者工具包括 Python、shell 与官方论文网页。

## V2 保存与检验反制证书

```sh
python3 -B clock.py verify-counter examples/before.json demo/before.counter.json
python3 -B experiments/counter_checks.py
python3 -B experiments/replay_budget.py
```

`verify-counter` 从原始网络重新列举每个世界的合法排程，核对情景表、时刻和输入指纹，再用已执行动作及外界工期重建这一刻真实可见的信号。每个反制节点必须覆盖全部尚可选动作，每个失败叶的证人必须属于该观察组并确实无法完成相应动作。工具接受弱不可行与仅动态不可控两种证书；错误返回退出码 2，超过 `--verify-budget` 返回 UNKNOWN。示例结果为 5 个世界、2 个决策节点、3 个失败叶。判定逻辑位于独立模块 certificate.py，与游戏搜索共享输入解析和类型校验。

全情景回放现以 `情景数 × (H+1)` 世界刻计费，单情景只需 H+1 刻。可用 `--replay-budget` 调整默认的 100000 世界刻；不足时输出 UNKNOWN，未执行任何回放。真实单情景 16 刻回归和预算临界点，以及 81 份原始证书和 8 种篡改的运行结果，见 [V2 迭代记录](iterations/v2.md)。V1 的 SHA 清单对应其冻结快照；迭代后请对当前版本使用同版本清单。

## V3 · 将策略装入分派器

```sh
python3 -B clock.py compact examples/after.json demo/after.policy.json --out /tmp/show.graph.json
python3 -B clock.py dispatch examples/after.json /tmp/show.graph.json --observations demo/ready4.jsonl
python3 -B clock.py replay examples/after.json /tmp/show.graph.json --all
python3 -B clock.py verify-counter examples/before.json demo/before.counter.json
python3 -B experiments/scale.py > /tmp/clock-scale.json
cmp /tmp/clock-scale.json evidence/v3/scale.json
```

`compact` 将同一时刻的相同策略后缀合并，保存节点数组与整数目标编号。节点相同要求其全部可观测分支、执行动作以及后继逐项相同。分派时保留真实历史的时间表，图节点只指定下一步行动。加载阶段校验节点编号、可达性、逐刻前进及唯一终点；执行时仍检查时间窗与完整性。压缩只保留原树已有的分派选择。负证书继续使用完整动作的反制树。

规模实验固定 H=7，将各自取 1 或 2 刻的独立偶发边从 0 增到 8；有信号时 Cue 固定在 S0 后一刻，其余信号构成可观测扰动。可证伪预期是后缀相同的正策略经合并后，在任何世界的每个动作仍与原树一致。比较双方时只计策略主体的紧凑 JSON UTF-8 字节，均去除报告元数据与离线情景表。节点数包括终点。

| 独立边 | 情景 | 树节点 → 图节点 | 树字节 → 图字节 | 回放世界刻 |
|---|---:|---:|---:|---:|
| 0 | 1 | 9 → 9 | 458 → 495 | 8 |
| 2 | 4 | 30 → 13 | 1632 → 869 | 32 |
| 4 | 16 | 114 → 25 | 6448 → 2247 | 128 |
| 8 | 256 | 1794 → 265 | 107088 → 34292 | 2048 |

九个规模点共 511 个世界逐刻相同；原有 46 个正网络的 127 条回放也全部一致。零偶发边的图比树多 37 字节，展示索引开销。每个规模点实测合成排程预算和游戏预算恰好足够、各少一单位的边界。最大点分别需 2048 次候选排程检查与 3843 个游戏工作单位。这个系列不测墙钟速度，不证明一般网络有同比压缩，也不构造连续 STNU 的最少边数可分派图。

额外攻击样例把失败叶换成另一个满足工期区间、却与已经看到的 Badge 历史不符的世界，核验器拒绝。另一例用真正可控网络的正确指纹与真实情景表伪造负报告，因所声称的失败动作存在合法续排而被拒绝。图上引入环或删除观测分支也被拒绝。完整输入、逐例指标、轨迹摘要及原始错误见 [规模实验](evidence/v3/scale.json)。[可执行图](demo/after.graph.json) · [重新打开后的五条轨迹](demo/v3/after-graph-runs.json) · [迭代记录](iterations/v3.md)。
