# 填字交叉审计 · Cross Slot

给英文填字编辑的离线校样工具。若同一格中横词需要 A、竖词只剩 O，可以定位到格坐标、邻槽词位和当时被删的词。若每个槽都有候选但三个槽只有两个可用词，工具会列出这三个槽和全部两个词。可以尝试锁词、撤销、另存题面，再生成同事可逐步复核的 JSON 报告。

## 跑一次校样

在本目录使用 Python 3.10+，验证环境为 Python 3.12.14。仅需标准库。安装、网络和词典账号均可省略。

```sh
python3 cross_slot.py examples/harbor.json --solve 200 --slot 1A
python3 cross_slot.py examples/three-berths.json --style fully-checked --slot 2A
python3 cross_slot.py examples/matching-trap.json --solve 1000
python3 cross_slot.py examples/tidal-locks.json --session
```

最后一个命令加载两处互相冲突的锁。依次输入下面的指令。第一次检查应显示 1A 的 CAT 在 r1c2 被删除，因为 2D 的首字母只有 O。解锁 2D 后可填出 CAT / ORE / DEN；原始题面仍可再次打开复查。

```text
show 1A
unlock 2D
undo
unlock 2D
solve 200
save repaired.json
export repaired-audit.json
quit
```

`slots` 列出槽号、起点和当前词数；`lock 1A COD` 试排一个词；`show 1A` 展示每个交点、未交叉坐标和删除证据。非法指令或无效锁会给出原因并保留当前题面。批量模式用 `--json report.json` 写完整报告。输出以临时文件写入后原子替换同名文件，拒绝覆盖输入路径。有效的矛盾属于校样结果，命令退出码为 0，输入或文件错误为 2；自动化应读报告状态字段。

## 题面、词表与版面

示例题面的 `grid` 是等宽字符串行，黑格为 `#`，空格为 `.`，字母表示给定字。所有最大连续横竖白格段，长度至少二，成为一个槽；从上至下、从左至右给有起槽的白格编号，同一起点的横竖槽共用号码，如 1A 和 1D。行、列、词位从 1 开始。输入限定 31×31，便于对坐标和证据做人工复查。

`words` 接收最多 30,000 个 2–31 字母的词，统一为 ASCII 大写后去重。`locks` 按槽号指定词，锁词必须在输入词表内并符合题面。可用 `--words my-words.txt` 替换内嵌词表，每行一词，忽略空白行及行首尾空白。每个输入文件上限 4 MB，初始槽词边总数上限 150,000。表中没有的词会直接影响结论。普通题面与输出报告的格式不同；会话的 `save` 生成可再次载入的题面。

默认 `open` 模式允许未交叉字，`fully-checked` 模式逐槽列出全部未交叉坐标。未参与任何槽的白格单列为 `orphan-cell`，会阻止全盘完成声明。两个模式均允许双字母词，未实现完整的报刊约稿样式或语言质量评分。

## 如何读证据

1. `slots` 给出原坐标、初始与最终词域、固定字和未交叉格。`propagation` 按实际发生顺序列出每次删除，包含坐标、邻词位和当时可用的字母。将邻域字母集合与被删词对照，就可以重播每一步。队列会在受影响的邻槽上反向复查，直到不再删词。
2. `matching.assignment` 给出最终词域中的最大无重复分配。若 `matching.hall` 存在，取其中全部槽的最终词域并集，应恰好得到见证词集。槽数减词数为 `shortage`。见证可含多个相互独立的不足集合，未承诺最小。
3. `local_status=checks-pass` 表示交点已达到局部不动点且槽词图有覆盖匹配。不同交点可能依赖彼此不能共存的候选。对示例 `matching-trap.json`，六槽各得一个词，精确搜索仍穷尽全部分支并给出 `inconsistent`。其中二元串是演示约束的合成词。
4. `--solve N` 最多访问 N 个搜索节点，分支采用最小剩余候选数，分支内再传播并检查匹配。只有完全构造、无重复且交点逐格相等的题面标为 `completed`；`budget-exhausted` 表示要增加预算才能继续判断。N 的范围为 0–100,000；0 跳过精确搜索。局部证据已证矛盾时可在搜索零节点下判定。每次调用从头算起。版面提示独立于词表约束结论。

## 验收和复现

```sh
python3 checks/v0_matching.py
python3 checks/oracle.py
python3 checks/test_workflow.py
python3 checks/demo.py
```

- 4,096 个四槽三词二分图与直接枚举的最大可分配数完全一致。每个不足见证已按原边集合重新计算。[V0 输出](evidence/v0-matching.json)
- 枚举 512 个二元 3×3 完整格，再针对全部 256 个词库子集构造真值。15 个子集存在有效填法，22 个子集在局部检查通过后仍然无解；精确搜索与全部真值一致。[穷举结果](evidence/v1-oracle.json)
- 原创四个输入覆盖可解盘、每域非空的三槽两词、相撞锁和通过局部检查的反例。集成检查涵盖逐步回放、坐标、非法题面、预算、锁定撤销、拒写输入和导出回读。[测试输出](evidence/v1-tests.txt) · [端到端会话](evidence/session.txt) · [修复后报告](evidence/session-report.json)
- 编号、匹配和搜索的排序固定。每节点成本取决于词域大小，定额只限制节点数。局部结果支持编辑定位；小型二元穷举覆盖的形状和字母表有限。大词表或大格的搜索仍可能耗时。

## 三个参照与实际需求

| 参照 | 可核对的能力或要求 | 本项目的取舍 |
|---|---|---|
| [Crossword Compiler · Style Checking](https://crossword-compiler.com/en/help/html/stylechecking.htm) | 编辑器按样式标记未交叉格、二字词以及部分样式下的不连通区域。 | 支持全交叉坐标检查，额外解释词库冲突。V1 缺少不连通区检测及自定义样式模板。 |
| [WSJ Cryptic Crossword Specifications，第 1 页](https://mikeshenk.com/wsj/WSJCrypticSpecs.pdf) | 编辑说明针对条格密题按答案长度规定未交叉字上限，说明校对员有逐条查交叉率的现实任务。 | 报告列出各槽未交叉坐标供编辑复查。这里使用黑格格盘，未实现隔条与特殊变形题型。 |
| [Régin，AAAI 1994](https://cdn.aaai.org/AAAI/1994/AAAI94-055.pdf) | 通过匹配理论把全异约束过滤到广义弧一致。 | V1 提供覆盖匹配或不足邻集。完整的全异候选过滤能解释局部合法但无法进入任一覆盖匹配的候选，是可衡量的后续差距。 |

需求依据为公开编辑流程与投稿规则；尚无真实制题人可用性访谈。CLI 适合本地词库的批量校样、审阅和留档。这里用键盘选择槽位，输出保留体例、坐标和完整约束证据。

## 目录与授权

`cross_slot.py` 为命令行及会话，`audit.py` 为抽槽、传播与搜索，`matching.py` 为匹配内核，`examples/` 为四个原创演示，`checks/` 可重跑全部验证，`evidence/` 保留运行结果。[阶段记录](STAGES.md) · [项目元数据](project.json)

负责人为本批 P15 的独立项目负责人。源码、原创词表选择、题面及测试按 [MIT](LICENSE) 发布。引用材料只作比较，未随项目分发第三方词库、软件或报刊题目。

### 哪些词能出现在某个全异分配里

```sh
python cross_slot.py examples/two-bays.json --slot 2A
python checks/edge_oracle.py
```

在局部交点检查后，2A 仍有 AT、GO 两个候选；另一槽必须用 AT，所以任何全异分配都只能把 GO 留给 2A。报告中的 `distinct_support` 单列这组可用词。当全异覆盖本身不存在时，该项为 null，可查看 Hall 不足见证。全异分配只证明用词互异，判断整盘可填仍需独立满足交点字母。[样例检查结果](evidence/two-bays.txt)

[最终独立复验与首轮问题记录](reviews/README.md)
