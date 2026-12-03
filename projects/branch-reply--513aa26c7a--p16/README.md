# 分支应答 · 强互模拟检查器

两个协议模型在一次动作之后，各自保留了哪些选择？本工具比较两个带初态的有限标号迁移系统（LTS）。如果双方能在每一步相互匹配，它给出包含初态对的最大闭合关系。如果某一方可以迫使对手失败，它保存一条攻击迁移以及对手的每种应答。使用 Python 3.9+ 标准库，从本目录运行以下命令。实测 Python 3.12.14。

## 核心演示：相同的迹，不同的选择时机

晚选择模型先发出 `a`，到达可做 `b`、也可做 `c` 的状态。早选择模型也先发出 `a`，但必须在两条同名边中选一条，分别通向只可做 `b` 和只可做 `c` 的状态。两张图的所有有限迹都是空串、`a`、`ab` 和 `ac`。

```sh
python3 -B branch_reply.py compare examples/late.json examples/early.json -o /tmp/p16-fork.json
python3 -B branch_reply.py check examples/late.json examples/early.json /tmp/p16-fork.json
python3 -B branch_reply.py walk examples/late.json examples/early.json /tmp/p16-fork.json --choose 1
python3 -B branch_reply.py walk examples/late.json examples/early.json /tmp/p16-fork.json --choose 2
```

攻击方从左图选 `a → both`。第一次运行走向右图的 `b-only`，左图再做 `c` 即可获胜。第二次走向 `c-only`，左图再做 `b`。根结点第 2 轮剔除，两个应答都落入第 1 轮剔除的状态对。省略 `--choose` 可先查看根的全部选项，更深的证书可用 `--choose 2 1` 连走两步。每层选项从 1 起。

## 核心演示：含循环的成功证书

```sh
python3 -B branch_reply.py compare examples/loop-split.json examples/loop-single.json -o /tmp/p16-loop.json
python3 -B branch_reply.py check examples/loop-split.json examples/loop-single.json /tmp/p16-loop.json
python3 -B branch_reply.py walk examples/loop-split.json examples/loop-single.json /tmp/p16-loop.json
python3 -B branch_reply.py walk examples/loop-split.json examples/loop-single.json /tmp/p16-loop.json --pair 2 1
```

在初态对处，右图只有一个 `open` 后继，左图有两个。两处左后继均与右图的 `running` 组成闭合状态对，能持续匹配 `tick`。关系共三对。两份演示的导出文件和原输入放在 [examples](examples)，重开时 `check` 和 `walk` 都会核验原文件与证书。

## 协议维护案例：修复发送后的提前承诺

规格要求发送请求后，调用方仍可选择重试（回到可发送状态）或取消（关闭请求）。旧实现根据计时器路径和取消路径分流。两种动作序列均能执行，但请求一经发送，当前路径已经丢失一个选择。

```sh
cd examples/protocol
python3 -B ../../branch_reply.py walk spec.json before.json before-proof.json --choose 1
python3 -B ../../branch_reply.py walk spec.json before.json before-proof.json --choose 2
python3 -B ../../branch_reply.py check spec.json before.json before-proof.json
python3 -B ../../branch_reply.py check spec.json after.json after-proof.json
python3 -B ../../branch_reply.py walk spec.json after.json after-proof.json --pair 1 2
cd ../..
python3 -B test_protocol.py
```

第一种 `send` 应答进入 `timer-armed`，接下来无 `cancel` 出边；第二种进入 `cancel-armed`，接下来无 `retry` 出边。修订仅在旧实现末尾增加两条边，分别允许这两个应答。改后 `pending` 能与两个实现状态各自闭合，总关系为四对。独立的子集乘积遍历在修改前后均只到达四种子集对，左右集合的空性始终相同，故任意长度的有限迹均相同。参见[修订模型及前后证书](examples/protocol)和[实际命令输出](evidence/v2/workflow.txt)。

## 数据约定

每个 UTF-8 JSON 输入包含且仅包含三个字段。以下是只有一条自环的完整输入。

```json
{"states":["idle"],"initial":"idle","transitions":[["idle","tick","idle"]]}
```

状态标识、初态及动作可以是任意 JSON 值。状态数组非空，标识须唯一，边的两个端点须已经声明。字符串按 Unicode 码点比较，大小写、空白、组合字符、`τ` 等均保留。数值按精确十进制比较，例如 `1` 与 `1.0` 相等，`true` 与 `1` 区分。对象按字段和值比较，数组计入顺序。拒绝重复对象字段和非 JSON 数值。完全相同的边只产生一种语义应答，证书引用首次出现的行。初态不可达的结点仍参与全图关系计算。

省略 `-o` 时，`compare` 把完整 JSON 写入 stdout。指定文件时采用同目录临时文件并原子替换。求解或核验成功退出 0，结论由 JSON 的 `equivalent` 表示。输入、证书、路径或分支选择出错退出 2。证书格式为 `branch-reply/1`，以两份原始文件字节的 SHA-256 绑定输入，改过空白或改名的图须重新导出。状态号、原始迁移行号和 DAG 结点号从 0 起。

## 计算与独立复验

1. 求解器从左右状态对的笛卡尔积开始。每一轮检查两个方向的所有攻击迁移，只要有一条攻击的所有同标号应答都落在前一轮关系之外，就同期剔除该状态对。不存在应答时，这项条件立即成立。
2. 剩余关系达到不动点时，其每条攻击都有一个关系内匹配。任何强互模拟关系由归纳可知包含于每轮保留集，故最后得到最大关系。失败时从初态对沿所记录的攻击展开，保存每种应答。相同状态对共享一个结点，沿边轮次严格递减，必在有限步内到达无应答结点。
3. 独立检查器直接从两图枚举迁移。成功时逐项验证双向闭合，用合并图的签名分割核对完整性。失败时检查根、结点可达性、边的起终点、标号、同标号防守的全集与严格降轮，并用分割第一次拆开该状态对的深度复核报告的轮次。检查器无需调用求解器。

适用于有限、离散、非概率的逐动作强互模拟。动作 `τ` 也必须原样匹配。设两图有 n、m 个状态，最大出度 d、e。求解器显式保存 nm 个候选状态对，每轮最坏约需 O(nm(d+e+de)) 时间，至多 nm 次有效剔除轮。已剔除状态的策略记录最坏额外占用 O(nm(1+max(d,e))) 空间。大规模工业图、弱互模拟以及真实设备协议均未实测。

## 验证与原始证据

```sh
python3 -B -m unittest -v
python3 -B evidence/v0/probe.py
python3 -B test_branch_reply.py --samples > /tmp/p16-repeated.jsonl
cmp evidence/v1-random.jsonl /tmp/p16-repeated.jsonl
sha256sum -c evidence/v2/sha256.txt
```

固定种子 934922，共 120 对 1～6 状态图，44 对成立、76 对失败。每次保存两图、求解结论、签名基线和证书大小。另穷举全部 256 对二状态单标号图，直接枚举所有候选关系验证基线。回归覆盖左右交换、复制等价后继、重复边、重命名、不可达结点、循环、DAG 汇合、精确标签、删错分支、改轮次、残缺的正证书、导出重开和输入异常。阶段命令、变更及边界见 [阶段记录](STAGES.md)，实际原始结果见 [evidence](evidence)。

## 需求、已有工作与参照条件

协议规格与实现可能产生相同动作序列，却在某一步作出了不同承诺。模型维护者需要定位差异发生在哪一方、哪些防守选择均会失败。该假设对应 mCRL2 的双输入比较和 CADP 的失败诊断流程。

- mCRL2 的 LTS 说明用同迹异分支过程解释强互模拟。上面的 `a`、`b`、`c` 合成例子用于逐条落实双向匹配的定义。[LTS 基础](https://www.mcrl2.org/mcrl2/web/user_manual/fundamentals/labelled_transition_systems.html)
- mCRL2 的 `ltscompare` 支持选择强互模拟，并能为失败比较生成区分公式。这提供了“两份模型、指定关系、读回反例”的现实需求。[ltscompare 手册](https://www.mcrl2.org/mcrl2/web/user_manual/tools/release/ltscompare.html)
- CADP 的 BISIMULATOR 可交付用于查看的诊断图；这里采用状态对 DAG，并在每一步允许选择防守应答。上述工具还支持各自的工业工作流和输入格式。[BISIMULATOR 手册](https://cadp.inria.fr/man/bisimulator.html)

已有实验 `finiteglass--fe49a5ab--p16`、`state-lens--7c41--p14` 面向确定性识别器或转导机的最短差异词。本项目显式处理同标号多个后继，并输出双方的匹配义务或完整防守分支。实现、测试、示例及运行数据均在本项目编写。三份资料仅作公开文档参照，文档及工具许可归各自权利人。运行无需安装或分发 mCRL2、CADP，未做与其二进制工具的交叉实测。
