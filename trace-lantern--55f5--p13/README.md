# Trace Lantern

<!-- batch-55f5-release -->
**V3 已验收。** 170,272 个判断与 4,896 次证明重放吻合；交错日志按会话分开后能指出缺少确认的一方。[已复验源码 d09256a](https://github.com/juglanshutao-sudo/codex-random/tree/d09256a8e25e74fcc7b1a4f44d4123454ff70ec6/trace-lantern--55f5--p13) · [systemsqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P13-systemsqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

一次重试在位置 2 开始，位置 4 收到确认。测试通过了吗？如果协议只要求最终确认，这次通过。如果还要求请求在确认前始终保持 pending，位置 3 丢弃队列就是反例。Trace Lantern 从已经结束的布尔事件记录中找出这样的差别，给出违例位置、涉事子式以及每一步用到的观测。

## 复现这个失败

需要 Python 3.8 或以上版本，只用标准库。在本目录运行以下命令。

```sh
python3 -B lantern.py 'G (request -> F ack)' examples/retry.json
python3 -B lantern.py 'G (request -> (pending U ack))' examples/retry.json --table --proof
```

第一条返回 0。第二条按预期返回 1。报告将全局条件的第一个违例定位到 2，将强直到的阻断定位到 3，列出 2 至 3 的 ack 均为假、3 的 pending 为假。位置 4 的确认无法修复此前的阻断。查看 [实际输出](evidence/retry.txt)。

默认从位置 0 评价根公式，输出一层推理。报告给每个不同子式分配一个从 0 开始的 ID。使用同一公式和报告中的 ID 可以单独查询一个子式。以下命令重放位置 0 的首次请求，该请求在位置 1 及时得到确认。

```sh
python3 -B lantern.py 'G (request -> (pending U ack))' examples/retry.json --node 3 --at 0 --proof
printf '%s\n' '[{"label":"shutdown","holds":[]}]' | python3 -B lantern.py 'X true' - --json
```

最后一条返回 1，理由是 `no-successor`。退出码 0 / 1 / 2 分别表示选中子式为真、为假、输入或参数错误。JSON 的 `explanation[].children` 包含子式 ID、两端都包含的区间以及区间内必需的真值。使用 `--proof` 展开到观测或常量，每个子式和位置的组合只输出一次。`--table` 给出每一行、每个子式的真值，列的次序对应 `subformulas` 数组。

## 输入、语法与端点

输入是按发生顺序排列的非空 JSON 数组。每项的 `holds` 是该位置为真的原子命题名数组，可附加字符串 `label`，缺省标签取位置编号。一个事件中缺失的命题取假，真值不会沿记录自动延续。标签可重复，身份以位置编号为准。名称满足 `[A-Za-z_][A-Za-z_0-9]*`，区分大小写。运算符、`true`、`false` 为保留字。`Greq` 是单个原子，`G req` 才是运算。时间单位为事件顺序。

| 从强到弱 | 语义 |
| --- | --- |
| 前缀 `!`、`X`、`F`、`G` | 否定、强下一步、有某个位置为真、所有位置为真。F 和 G 都包含当前位置与末位。 |
| `p U q` | 存在 j ≥ i 使 q[j] 真，且 [i,j) 的 p 均真。允许 j=i。U 右结合。 |
| `&` | 合取，左结合。 |
| `\|` | 析取，左结合。 |
| `->` | 蕴含，右结合。 |

括号可覆盖优先级。最后位置上 `X p` 总为假，`F p` 与 `G p` 都等于 p，`p U q` 等于 q。弱下一步可写成 `! X ! p`。空数组无可查询的位置，返回输入错误。一次运行支持至多 512 个语法 token。所有位置都是已经结束的记录上的两值判断，追加事件后应重新计算。

## 谁需要它

2010 年 11 月发表的 LogScope 案例记录了 JPL 测试工程师使用已有运行日志，检验火星科学实验室飞行软件的事件关系。作者将仪器开销、既要有表达力又要方便工程师使用的规范语言列为困难。2012 年 8 月 NASA 技术简报确认了测试结束后的离线日志后处理流程。[案例研究](https://research.manchester.ac.uk/en/publications/formal-analysis-of-log-files/) · [NASA 技术简报](https://ntrs.nasa.gov/citations/20120013237)

本项目据此推断，已经能将测试记录投影成布尔事件的协议测试工程师，在回归失败时有理由同时查询触发事件和首次阻断的位置。上面的合成重试示例提供可观察的结果。单查最终确认得到 PASS，加入等待期约束后一次命令得到触发、阻断和每个依赖的原子事实。该结果来自随仓样例。没有对工程师耗时或实际部署效果进行测量。

## 参考与实现取舍

| 作品 | 观察与本项目采用的部分 | 实质差距 |
| --- | --- | --- |
| [De Giacomo 与 Vardi，IJCAI 2013](https://ijcai.org/proceedings/2013/132) | 基于有限词的 LTLf 定义给出了强 next、until 与末位语义。直接量词定义用于独立测试预言机。 | 论文同时研究 LDLf 和可满足性。本工具只在给定记录上评价未来时 LTLf 子集。 |
| [Spot，有限语义教程](https://spot.lre.epita.fr/tut12.html) | 教程演示将有限行为嵌入带 alive 的无限词，再作自动机转换；文中有限语义的强 next 写作 X[!]。本项目的 X 固定取强语义。 | 本项目不能输出通用识别自动机，也不直接读取 Spot 全部语法。它保存具体记录中各子式的真值以便解释。 |
| [LogScope，NASA Tech Brief，2012](https://ntrs.nasa.gov/citations/20120013237) | 从测试结束后的日志检查要求。示例和退出码围绕这一操作设计。 | LogScope 可处理数据参数；本工具输入为布尔命题。V3 可按请求 ID 把交错日志分开核查；更一般的数据谓词仍需在输入端构造。 |

## 设计与验证

`logic.py` 的运算符栈将重复子式合并成共享节点。按子式后序计算单列真值，时间算子从最后一行向前计算，记录每个后缀的最早见证、首次失败或末端。设 s 是不同子式数、n 是事件数，求值列耗用 O(sn) 时间和空间（原子集合查询按摊销常数计）。解释先向子节点发出必要位置区间，再合并重叠覆盖，避免重复展开相同子式和位置。`--proof` 与 `--table` 的输出规模可达 O(sn)，区间排序另有开销。CLI 在内存中读取整份 JSON，更适合单次测试记录。

```sh
python3 -B experiment.py
python3 -B -m unittest -v
python3 -B verify.py
```

V0 先固定了[端点实验](evidence/protocol.md)。V1 的 `verify.py` 由独立表示的公式直接枚举区间，比较 136 个公式、340 条短轨迹上的 170,272 个起点判断。它还重放 4,896 份证明，将全部未被原子叶子约束的 p/q 观测取反后重新按定义求值。全部一致。有限穷举范围是 1 至 4 个事件，重放范围是 1 至 2 个事件。[V0 数据](evidence/v0.json) · [V1 数据](evidence/v1.json) · [阶段记录](STAGES.md)

设计与实现归属本批次 P13 的 Trace Lantern 项目负责人。解析器、求值器、实验脚本与示例均为本项目原创。参考作品仅作语义和工作流程依据。项目代码、文档与合成样例采用 [MIT 许可证](LICENSE)。

## 交错会话的复核

运行 `python3 partition.py "G (request -> F ack)" examples/interleaved.json --proof --json`。若混在一起看，b 的确认会让 a 看似也收到了确认。按 key 分别检查，a 失败、b 通过。每个局部事件保留原日志的索引，证明中的 source_focus 可以直接定位原行；局部区间请通过 source_indices 映射。每组起止都按完整有限会话处理，输入仅凭给出的 key 归并，日志截断会影响结论。此示例含一个失败组，正常退出码为 1。

[双会话的实际证明](evidence/v3-interleaved.json)
