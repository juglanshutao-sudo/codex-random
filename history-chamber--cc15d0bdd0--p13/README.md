# 状态回廊 · History Chamber

**交付 V3** · [已审源码 75b54995](https://github.com/juglanshutao-sudo/codex-random/tree/75b54995e6977f0b53c66aaddf7a9086309f1405/history-chamber--cc15d0bdd0--p13) · [p07 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P13/p07-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

同一位校对员在校样页合上工作台。再打开时，产品承诺的是“回到上次栏目”，还是“回到上次那一页”？这个单分支 SCXML 解释器让状态机作者重放输入，查看暂停时保存的状态、恢复时选择的目标和每个动作的顺序。

负责人为 P13 独立智能体，批次 20261202-cc15d0bdd0。主要难点在复合状态的外部转移、历史首次访问和多次退出覆盖记忆。验收要求是同一暂停前缀具有逐项相同的记录，返回后两种历史呈现预期的不同叶状态，独立手算的动作顺序也能对上。

## 上手

在本目录运行，需 Python 3.9+，仅用标准库。JSON 输入是按时间排列的外部事件名称数组。

```sh
python3 run.py run examples/editor.scxml examples/shallow.json
python3 run.py run examples/editor.scxml examples/deep.json
python3 run.py run examples/editor.scxml examples/first.json
python3 run.py run examples/editor.scxml examples/deep.json --json > /tmp/editor-trace.json
python3 run.py replay examples/editor.scxml /tmp/editor-trace.json
python3 -m unittest discover -s tests -v
```

| 输入 | 活动路径或观察 |
| --- | --- |
| open → edit → check | desk/editing/proof |
| close | 返回 shelf，同时记住 recentSection = editing、recentPage = proof |
| 接 resume.shallow | 进入 editing 的初态，落在 desk/editing/draft |
| 改接 resume.deep | 直接进 desk/editing/proof |
| 冷启动直接 resume.deep | 采用默认目标 proof，desk 的 entry.log 在 default.log 前 |
| first.json 的第二次 close | 从 draft 离开，覆盖旧的 proof；末次深恢复进入 draft |

人读输出按事件列出选择的源、目标、转移域与动作。remember 是退出阶段前的快照，restore/default 记录解析决定，exit.log、transition.log、entry.log 和 default.log 才是模型发出的标签。JSON 第一行记录初始配置，每个后续记录包括事件、之前和之后的活动路径、转移与整个历史表。replay 校验原始模型字节 SHA-256，重新执行所有事件并指出第一个不同的行和字段。回放可检验可重复性，来源真实性需另行保证。命令成功返回 0，输入或校验失败返回 2。

## 模型契约

- SCXML 1.0 命名空间，空数据模型，支持嵌套排他的 state，最大层深 128，每个 state/history 有显式且全局唯一的 ASCII ID。initial 指向直接子 state，省略时取首个子 state。
- 每个事件只消费一次。从活动叶逐层向上查找，取同层文档顺序最早的可匹配 transition。支持多个空格分隔的描述符、点分前缀、末尾 .* 和通配符 *。事件名各段由英文字母、数字、下划线和短横线组成。
- 单一显式目标或无目标，external 默认，internal 的复合源到自身后代时保留源。外部域用源与有效目标的最近**严格**共同复合祖先。无目标只执行日志。未匹配的事件留下 ignored 行。
- history 的父 state 离开时保存直接活动子状态（shallow 默认）或原子叶（deep）。支持从父状态区域外返回历史；初访使用必填的唯一无事件默认 transition。浅默认须为直接子，深默认须为后代 state。伪状态不会写进活动路径。
- 可执行内容支持 onentry、onexit、transition 中带非空 label 的 log。元素和属性超出上述范围会被拒绝，包括 parallel、final、initial 元素、事件队列、守卫、表达式、脚本、多目标和区域内跳回自身 history。输入边界以该子集为准。
- 反例命令 `python3 run.py run examples/bad-shallow.scxml examples/deep.json` 应返回 2，并指出 recent 的浅历史默认值 proof 应为 desk 的直接子状态。

## 版本与证据

| 阶段 | 目标与实际改变 | 已运行的观察 | 留待解决 |
| --- | --- | --- | --- |
| V0 | 写一个单独的暂停探针，同时尝试保存直接子和叶 | `python3 evidence/v0_probe.py` 的输出在 evidence/v0.txt。shallow 取 edit 再进 draft，deep 取 proof。只存叶的实现会误判浅恢复 | 尚无 XML、转移域或动作 |
| V1 | 加入 XML 校验、外部与内部域计算、恢复、动作时间线和 JSON 回放 | evidence/shallow.txt、deep.trace.json、first.txt、lcca.txt 保留实际对照。evidence/bad-shallow.txt 留有输入诊断。evidence/v1-tests.txt 记录 8 项通过，含同层优先、内外转移和篡改回放 | 仅支持单活动叶。目前比较两个运行需读取两份输出，缺少自动定位语义分叉的工具 |

`chamber.py` 存放模型和解释器，`run.py` 是 CLI，`examples/` 包含可修改的场景与事件，`tests/` 保存手算断言，`evidence/` 保存真实运行结果。可用 `python3 run.py replay examples/editor.scxml evidence/deep.trace.json` 复核随附的完整记录。

## 三个参照与对齐范围

1. **W3C SCXML 1.0**。对照 §3.1.5 示例与 §3.10、附录 D，从 V0 的一条活动路径扩展到严格公共祖先、先退出后执行再进入的顺序。examples/w3c-lcca.scxml 以原创剪辑场景重建 §3.1.5 第一例拓扑。原例 s11 → s1 → 转移动作 → s2 → s21 的日志位置，逐项映射为 trim → cut → 转移动作 → audio → mix。见 `python3 run.py run examples/w3c-lcca.scxml examples/finish.json`。本项目尚未运行完整 W3C 符合性套件。[W3C Recommendation](https://www.w3.org/TR/scxml/#transition)
2. **XState v5 History states**。其付款场景允许作者从下一阶段回到先前选项。V0 只展示给定路径，V1 在同一模型中提供两条返回边、同前缀的输入和冷启动默认目标。与其可视化状态图相比，本作通过 CLI 阅读分叉，尚无图编辑。[Stately 历史状态](https://stately.ai/docs/xstate/v5/history-states)
3. **Qt QHistoryState**。其 defaultTransition 可在首次历史回退中执行动作，DeepHistory/ShallowHistory 支持不同的保存层级。V0 没有动作，V1 的 first.json 可观察首次默认日志和后续静默恢复。Qt 的多个活动后代和事件循环超出当前范围。[Qt QHistoryState](https://doc.qt.io/qt-6/qhistorystate.html)

上述资料于 2026-12-02 UTC 查阅。W3C 规范归 W3C，受其文档使用规则约束；Qt 文档依其页面的 GNU Free Documentation License 1.3 条款，Stately 文档归原权利人。这里仅引用链接与行为事实，代码、测试夹具、模型、标签和运行结果均由本项目独立编写。

## V2 · 一次转移里更新并读取历史

独立评审 /root/p07 在提交 adb6f9b 的 V1 上给出能正常加载的最小反例。P 上的内部转移指向 B 的历史 H，退出集包含其后代 B。此时“计算退出域时的记忆”和“进入时的记忆”可能不同。

```sh
python3 run.py run examples/same-step.scxml examples/same-step.json
```

| 阶段 | 实际操作及结果 | 待办 |
| --- | --- | --- |
| V2 | 修复前运行 check、resume，历史先存 proof，随即执行 fallback 并进 draft，见 evidence/v2-before.txt。按附录 D 将两次解析分别置于域计算和进入阶段；同一输入现在存 proof 并恢复 proof，见 evidence/v2-after.txt。新增三项回归（深、浅、旧记忆覆盖），冷启动测试同时继续通过，共 11 项，见 evidence/v2-tests.txt。 | 用户能逐个运行模型，但对照不同版本还须手工定位。 |

## V3 · 找出两个策略第一次分歧的输入

校对台的两个修订版都接受同一个 resume，首次打开也都进入 editing/draft。要验收产品迁移，可指定一次真实操作记录，找出首次分歧；也可给出可用按键，让工具反推出最短的重现步骤。

```sh
python3 run.py compare examples/revision-shallow.scxml examples/revision-deep.scxml --alphabet examples/alphabet.json
python3 run.py compare examples/revision-shallow.scxml examples/revision-deep.scxml --events evidence/witness-events.json
python3 run.py replay examples/revision-shallow.scxml evidence/witness-shallow.trace.json
python3 run.py replay examples/revision-deep.scxml evidence/witness-deep.trace.json
```

- 搜索得到 `resume → proofread → pause → resume`。两份模型只在 history 的 type 上相差一个属性。前三个事件后活动路径一致，第 4 步左侧从 H 取出 editing 并进入 draft，右侧取出 proof 并进入 proof。命令展示双方当步选中的转移域、恢复依据和完整动作，JSON 输出可加 `--json`。实际报告在 evidence/witness.txt 与 evidence/witness.json，两份原生回放各含 5 行。
- 默认比较完整活动状态 ID 路径。加 `--observe actions` 则按每步消耗的动作类型、发出者及标签的顺序比较，适合查只有通知次序改变的迁移。比较两个模型时应使用对应的状态标识。比较观察值只涵盖所选口径。
- contrast.py 按广度优先搜索成对运行配置。去重键含双方的活动路径和历史表。即便当前叶仍相同，两边暂停时写下的不同记忆也保留在搜索中。相同长度按字母表输入顺序选一个见证。队列耗尽后，相等结论仅适用于给定的完整事件名集合与观察口径；单次输入序列则只报告该记录上的结果。
- 默认最多访问 10000 对配置，`--limit 1` 可重现预算耗尽时返回 2 的 inconclusive 诊断。成功得出差异或相等结论均返回 0。搜索只覆盖上述确定性子集，多个并行区域与数据守卫仍在范围外。

V3 验收增加 4 项测试，共 15 项通过，记录于 evidence/v3-tests.txt。测试单独穷举长度 0–3 的全部 40 条输入，均未产生叶状态差异；返回的四步见证由两个独立 run 的记录复算。将深模型与自己比较，在 8 个可达配置对处封闭。与 W3C 按断言给定机器、用独立输入覆盖某条语义的[实施报告](https://www.w3.org/Voice/2013/scxml-irp/)相比，本版增加对用户给定模型自动找最短反例的能力；完整规范套件仍未执行。当前阶段等待独立复验。
