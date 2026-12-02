# State Lens · 两张状态表会给出同样的响应吗？

协议课程中的柜门控制器需要拍卡两次才能转动开锁。更新后，第一次拍卡的蜂鸣和第二次都正常。第三步才暴露故障。将两张 Mealy 表交给 State Lens，得到从初态开始的最短区分输入和逐步响应。另一条工作流从实现表删除不可达状态、合并行为相同的状态，导出可再次比较的最小实现。

## 在柜门样例上运行

在本目录使用 Python 3.10+，只需要标准库。以下命令均从真实 JSON 文件读取。

```sh
python3 state_lens.py compare examples/locker.json examples/jammed.json
python3 state_lens.py run examples/locker.json tap tap turn
python3 state_lens.py minimize examples/locker.json
python3 state_lens.py minimize examples/locker.json --table > /tmp/state-lens-locker.json
python3 state_lens.py compare examples/locker.json /tmp/state-lens-locker.json
```

首条命令预期退出 1。其余命令预期退出 0。第一条反例按以下顺序可在两张表里复核。[实跑双轨记录](evidence/divergence.json)

| 步 | 输入 | 进入状态 | 原输出 | 改动后输出 | 后继 |
|---|---|---|---|---|---|
| 1 | tap | idle | beep | beep | one |
| 2 | tap | one | beep | beep | two |
| 3 | turn | two | open | locked | idle |

最小化把 `idle` 和 `idle_alt` 合到 q0，保留 one 和 two 的区别，去掉从初态到不了的 retired。五个原始状态产生三个商状态。最后一次比较返回 `equivalent: true` 和四对可达状态；每个类的成员与不可达清单都能复查。[划分报告](evidence/partition.json) · [导出的最小模型](examples/locker-minimal.json) · [等价关系](evidence/closed-relation.json)

## 输入与输出约定

每个输入词是一列符号，一个符号可包含多个字符；每条边消费一个符号并产生一个字符串观测。空字符串可作观测。下面的单状态机对每次 push 输出 click。

```json
{"alphabet":["push"],"initial":"home","states":{"home":{"push":{"next":"home","out":"click"}}}}
```

模型以 UTF-8 JSON 输入，顶层恰有 alphabet、initial、states 三个字段。状态名和输入符号是非空字符串。每个状态须对每个符号恰有一条边，包含 next、out 两个字段；初态和所有目标都要存在。也检查不可达行。空字母表有效。两个模型须具有相同的输入符号集合，声明顺序可以不同。未声明的输出字母表不影响比较，直接比较输出字符串。比较符号和输出时区分大小写，按解码后的 Unicode 序列逐项比较。

| 命令 | 返回内容 |
|---|---|
| `compare LEFT RIGHT` | 等价时为初态可达的产品关系。分歧时为最短 word 和左右 trace，每步给出 from、input、out、to。若多个最短词同时成立，选按 Unicode 码点序最小者。 |
| `compare LEFT RIGHT --compact` | 等价时返回 certificate.left 和 certificate.right，为两侧可达状态分配共享类号。分歧时仍返回相同的最短词与原始双轨迹。 |
| `minimize MODEL` | machine 是商机，classes 列出每类原状态，mapping 给原状态到类的映射，不可达者为 null；unreachable 单独列出它们。 |
| `minimize MODEL --table` | 仅输出可复用的模型 JSON。 |
| `run MODEL [SYMBOL ...]` | 按给定输入重放，可传空词。各符号为单独的 shell 参数，含空格的符号要加引号，以连字符开头时可用 `--` 分隔。 |

文件参数 `-` 表示标准输入，同一命令最多一次。结果写标准输出。比较等价、最小化或重放成功返回 0；发现分歧返回 1；格式、未知输入、字母表不一致、文件或规模错误返回 2，诊断在标准错误。重复的 JSON 键也会被拒绝，避免后值覆盖前值。每个文件最多 4 MiB、1,024 个状态、64 个输入符号。默认比较最多发现 250,000 个状态对。命中上限时可用 `--compact` 在原始输入规模约束内完成判定。针对确定、有限、显式、全定义和无初始输出的 Mealy 机；部分转移、非确定模型、隐藏动作、概率输出均在当前范围之外。

## 答案如何核查

**双表。** 以两个初态为起点，对相同的输入联合前进。按词长分层检查，每个状态对保留首次抵达的前驱与符号。输入按固定顺序访问，因此第一条输出不同的边给出词长最短、同长字典序最小的反例。若全部队列耗尽，关系含初态对，且每个成员对的每个输入均输出相同、后继仍属关系；由输入长度归纳即知任意有限词的观测一致。发现 P 对、字母表大小 K 时主要搜索时间为 O(PK)，前驱表为 O(P)。

**紧凑证书。** 两张表的状态各有独立名字空间。按照与默认模式相同的词序搜索。用并查集连接每对新到达的左右状态，只把连通两个不同分量的边放入队列。一个被跳过的状态对已由更早的词所到达的边连成路径。如果某后缀能区分这对状态，其输出在这条路径上至少有一条边的两端不同。于是同一后缀接在那条边的词后，会得到更短或同长更早的反例。因此首个反例及原始轨迹仍可按默认规则重放。当没有分歧时，检查初态同类、可达状态都有标签、同类状态在每个符号下输出相同且后继同类，即可独立验证答案。两表合计 N 个可达状态，队列最多处理 N−1 条连接，K 个符号的并查集操作耗时 O(KN α(N))，附加空间 O(N)。

**单表。** 从初态遍历可达行，先按每个符号的即时输出向量分组，再根据转移的目标分组细化。用各符号的反向边找出可进入当前分割块的来源，受影响的已有块拆成两部分。原有待办继续处理较大部分，新增待办只放入较小部分。队列清空时同块对每个符号的输出和后继类均相同；每次拆分又都来自已有的可观测差异，故不同块可由某个有限词区分。R 个可达状态的反向边及工作存储为 O(RK + R)，细化阶段在常数时间的散列假设下为 O(RK log(R+1) + R)。类号按从初态首次可达的顺序给出。

**表文件边界。** 导出的表用紧凑 UTF-8 JSON，通常使用 q0、q1 等类名。如果这些名字使导出超过 4 MiB，各类改用本类编码字节数最少的原状态名。每个保留行的键、每个后继以及初态的名称长度均不大于相应原名，删除的行也不会占用空间，因此紧凑输出可以被同一读取器打开。恰好填满上限时省去最后一个换行符。常规报告与 `--table` 使用同一组类名。

**独立标尺。** `oracle.py` 用顺序重放枚举词，与实现的产品 BFS 和签名细化分别对照。对 n、m 个状态的两机，放在不交并集中，从一类开始最多严格拆分 n+m−1 次，所以长度到 n+m−1 足以判别；单机的相应上界为 n−1。枚举还检查词典序、所有轨迹步、关系逐边封闭，以及商机每一条边对应原机、所有合并对有同样观测。小规模上穷举，较大教学样本通过证书与状态边界约束。没有测量课堂学习效果。

## 参照与复验

| 来源 | 本项目采用的具体判断 |
|---|---|
| AutomataLib 的 Mealy 模型及序列化功能 | 输入用显式转移表，商机导出后能重新进入相同的模型检查流程。[README](https://github.com/LearnLib/automatalib) |
| AALpy 的主动模型学习流程 | 学习算法使用反例；本项目明确限定两张表已知，并让反例可逐步重放核查。[README](https://github.com/DES-Lab/AALpy) |
| NetworkX 无权最短路实现 | 用按距离分层的搜索产生最短路径，并以独立逐词枚举检查首个区分长度。[源码](https://github.com/networkx/networkx/blob/HEAD/networkx/algorithms/shortest_paths/unweighted.py) |

三个来源均为查阅文档或源码。实现与测试独立编写。完整机制登记和查阅文件的 blob 在[批次参照记录](../_lab/batches/20261201-7c41e938/discovery/state-lens-references.json)。

```sh
python3 -B evidence/v0_probe.py
python3 -B -m unittest -v
python3 -B oracle.py
python3 -B scale_probe.py
```

| 阶段 | 实际工作 | 实测结果 |
|---|---|---|
| V0 核心验证 | 在两张手写柜门模型上仅逐词重放，检验深层分歧是否能与普通响应分开 | 长度 0–2 全部一致，长度 3 的 8 个词中只有 tap tap turn 不同。[记录](evidence/v0.txt) |
| V1 可用实现 | 完成从输入校验、比较和商机导出到重放及二次比较，增加独立有限词标尺 | 9 项测试覆盖 120 步反例、重命名、空字母表、同长词与错误。穷举全部 256 个二态二输入二输出标号表的 65,536 组有序比较和 256 次最小化，另有固定种子 150 组较大表与 300 次最小化。[测试](evidence/v1-tests.txt) · [独立对照](evidence/oracle.txt) |
| V2 评审修复 | 复现 P14-R1，改用有字节预算的可重开商机编码 | 2,149,959 字节原表导出为 2,216,521 字节，命令行比较和重放均退出 0。另测 4,194,304 字节 Unicode 边界。[回归](evidence/v2-tests.txt) |
| V3 等价证书与最小化 | 支持按状态提供共享类证明，最小化按逆向边细化 | 长度为 509 和 503 的循环有 256,027 个可达对，用 1,012 个标签验明等价。标记循环得到 1,024 个最小状态。[规模复验](evidence/v3-scale.txt) · [双模式逐词标尺](evidence/v3-oracle.txt) · [全部测试](evidence/v3-tests.txt) |

[迭代与限制记录](iterations.md)

批次 `20261201-7c41e938`，登记 P14，负责人 `/root/p14`。命令入口 `state_lens.py`，示例在 `examples/`，复验脚本为 `test_state_lens.py`、`oracle.py`，运行记录保存在 `evidence/`。

[独立评审与复验](reviews/README.md)
