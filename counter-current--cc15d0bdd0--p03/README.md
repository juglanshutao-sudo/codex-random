# 重项逆流 · Counter Current

**交付 V3** · [已审源码 047f208f](https://github.com/juglanshutao-sudo/codex-random/tree/047f208f7512a6f8e12353e60b09d14645e847db/counter-current--cc15d0bdd0--p03) · [p06 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P03/p06-final.md) · [p07 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P03/p07-final.md) · [p08 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P03/p08-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

同一批 2,000 条事件，先送入热门键，SpaceSaving 的八个槽只留下四个真重项中的一个，另报七个假阳性。把整条流倒放，四个真重项都出现，另报三个假阳性。这个命令行实验保留排列、精确频数和每个键的摘要区间，让读者找出误差发生在哪里。

![左图展示相同多重集在两个相反块顺序上的误报，右图展示小样本全部排列的漏报分布](evidence/order-effects.png)

## 运行一次，再倒放

在本目录运行。实验与测试仅需 Python 3.10+ 标准库，本次实测 Python 3.12.14。

```sh
python counter_current.py run --order hot-first
python counter_current.py run --order hot-last
python counter_current.py run --bag examples/tiny.json --slots 2 --threshold 2 --order unit-shuffle --seed 18 --output /tmp/cc15-p03-replay.json
python counter_current.py replay /tmp/cc15-p03-replay.json
python -m unittest -v test_current
python counter_current.py study --out /tmp/cc15-p03-study
```

自备数据可用 `{"A":4,"B":3,"C":2,"D":1}` 形式的 JSON 频数表。若有实际顺序，直接把 `{"slots":2,"threshold":2,"events":["A","B","A","C"]}` 传给 `replay`。输出的 JSON 内含完整事件顺序、序列 SHA-256、精确频数、两种摘要的逐键区间和 TP、FP、FN 身份。无论数据来自频数表还是回放文件，都可用 `--output` 生成同样的档案。原始实验 CSV 以 order、seed、slots 标记每次设置，`run` 同名选项可复算该行。固定顺序的 seed 记为 0。

## 怎样读报告

- 真值由完整字典逐项计数。重项的真实次数须**严格大于**整数阈值 T。默认流中 A、B、C、D 达到要求，E 恰好 160 次，属于负例。
- 两种摘要都最多存 K 个键；完整字典保留全部 117 种键，承担真值基线。实验框架另存输入供配对、重放和评估。K 约束摘要的驻留键数。SpaceSaving 的额外误差字段、字典开销和对照程序的内存未做等字节校准。
- SpaceSaving 替换最小槽，计数相同就淘汰按 Python 字符串顺序最小的键。驻留区间为 [估计次数 − 插入时继承的误差，估计次数]。缺席键的上界取当前最小槽，尚有空槽时取零。
- Misra–Gries 满槽遇到新键时，各驻留键减一，同时消耗这次到达。每轮消去 K+1 个不同键各一次。D 轮后，驻留键的区间为 [剩余计数，剩余计数 + D]，缺席键为 [0,D]。
- **possible** 只列驻留且区间上端 > T 的键。缺席上界 ≤ T 时可以保证查全。**certified** 只列下端 > T 的驻留键，可以保证无误报。FP 与 FN 是键的个数。Precision 和 recall 的分母为零时 CSV 留空。
- 估计误差另按所有曾出现的不同键等权评估。取区间中点与真值的绝对差，报告平均值与最大值；CSV 的平均值保存为精确分数。中点是本实验统一的评估选项。缺席键也纳入统计，所以长尾键会显著影响平均值。

## 配对实验与有限穷举

[运行前假设及反驳条件](PLAN.md)以独立时间点保存，SHA-256 为 `986e7f59735969671a08c038c67925a0dabe8f1bc0fee0be345c1cfae3db6bba`。主样本固定 117 种键、2,000 次到达、T=160，四种预算为 4、8、16、32。每种预算复用 83 条排列，含两个块顺序、轮转、40 个整块随机排列和 40 个逐项随机排列，随机种子为整数 0 至 39。每条排列分别评估两种算法的两种查询口径。

| 八槽、possible 查询 | 热块先到 TP/FP/FN | 热块后到 TP/FP/FN | 中点平均绝对误差，先到 → 后到 |
|---|---:|---:|---:|
| SpaceSaving | 1 / 7 / 3 | 4 / 3 / 0 | 106.09 → 36.33 |
| Misra–Gries | 2 / 6 / 2 | 4 / 3 / 0 | 93.44 → 33.00 |

**在声明范围内获得支持。** H1 预期两个块序的 SpaceSaving 误报差至少为 2，实际为 4。H2 预期逐项随机打乱的误报中位数低于两个块序的最大值，40 条序列的中位数为 5，块序最大为 7。H3 是已有保证的实现对照。在 N/K ≤ T 的 332 次 possible 查询中，两种摘要确实都无漏报。[判定记录](evidence/results.json) · [1,328 行配对原始数据](evidence/paired.csv)

小样本固定 A×4、B×3、C×2、D×1，K=2，T=2。全部 10!/(4!3!2!1!)=12,600 个不同排列等权。SpaceSaving 的 possible 查询有 4,941 次找全，有 483 次两个真重项都未留下；Misra–Gries 有 3,840 次找全，从未同时漏掉两个。这两个计数说明“最坏漏报”和“找全次数”可以支持不同的选择。每一种观测到的 TP、FP、FN 身份组合均有独立计数与第一条字典序见证。[精确分布及见证](evidence/exhaustive.json) · [可直接回放的例子](evidence/tiny-replay.json)

研究限定于两份人工构造的频数表、单位正更新、固定平局规则及终点查询。大样本的 83 条排列无法界定全排列最坏情形。这些数据衡量次数估计和筛选结果；生产吞吐量、真实日志顺序仍需单独实验。键名与平局的配对结果见下文 V3。

## 复现与来源

| 文件 | 用途 |
|---|---|
| `counters.py`、`orders.py` | 两种单遍摘要、重排和无重复穷举 |
| `study.py`、`counter_current.py` | 配对评估及命令行回放 |
| `examples/` | 两份原始多重集 |
| `figure.py` | 从在盘原始数据绘图，可选 Matplotlib 3.10.8，运行 `python figure.py /tmp/cc15-p03-study` |
| `evidence/` | 原始实验、穷举见证、图、测试记录 |
| `v0.py`、`test_current.py` | 手算顺序反例、归纳不变量的有限全检与命令行 round trip |

| 实际阅读的参照 | 本项目所对照的能力及尚存差距 |
|---|---|
| [Metwally、Agrawal、El Abbadi，第 3.2 节](https://www.cs.emory.edu/~cheung/Courses/584/Syllabus/papers/Frequency-count/2005-Metwally-Top-k-elements.pdf) | 阅读最小槽反例、引理和定理。V0 重现给定两序的最小值变化，V1 从两条见证扩到完整小样本分布。实现线性查找最低槽，未复现论文面向吞吐的槽分组结构。 |
| [Misra、Gries，第 3 节算法 (3)](https://www.cs.utexas.edu/~misra/scannedPdf.dir/FindRepeatedElements.pdf) | 阅读 reduced bag 删除证明与例子，依据每轮消去 K+1 个不同值建立公平的 K 驻留槽竞争者。本文记录实际消去轮数，没有测量论文 AVL 结构的复杂度常数。 |
| [Cormode、Hadjieleftheriou，第 4.1–4.2 节](https://people.csail.mit.edu/rrw/cs154-2015/p97-cormode.pdf) | 阅读 precision、recall、误差和分块测量方法。这里保存每条排列的指标与两种报告方式，完整大样本真值固定。论文对真实流及字节开销的评价具有更广适用范围。 |

参照均于 2026-12-02 阅读。算法依据公开论文独立实现，图由实验数据生成，未嵌入外部论文、素材或第三方实现。Matplotlib 使用其 [项目许可证](https://matplotlib.org/stable/project/license.html)，仅用于可选的制图步骤。研究、实现工具为原始论文检索、Python 标准库、unittest 及 Matplotlib。

## 立项与迭代

P03，负责人 `/root/p03`，目录 `counter-current--cc15d0bdd0--p03`。面向流算法学习者，承诺输入多重集、改变顺序和预算、对照真值、输出逐键误差/误报/漏报并重放。难点在于区分缺席与阈值判断，以及避免把参数定义造成的差异归因于算法。验收要求每个生成流保持原频数，区间覆盖精确频数，穷举总数正确，导出文件重新读入后给出逐字节相同的报告。

| 阶段 | 目标与实际改变 | 结果与后续 |
|---|---|---|
| V0 | 实现最小槽及继承误差，对 XZYY 与 XYYZ 的 K=2、T=1 手算风险实验 | 最小槽从 1 变成 2，误报从 0 变成 1。实际输入、真值及区间见 [V0 记录](evidence/v0.json)。随后加入同预算竞争者与全排列检验。 |
| V1 | 增加 Misra–Gries、双查询口径、可重放 JSON、固定大样本与小样本穷举 | [5 组测试通过](evidence/tests.txt)，覆盖 0 至 5 长度、四键字母表、三种预算的所有短流及非法输入；命令行导入导出经逐字节核对。等待独立方法、文献及复现审查。后续可深化平局规则导致的误差与排列导致的误差之区分。 |
| V2 | 按三份 V1 评审修复归档读取；H3 依据实际 N ≤ K×T 选择样本，真重项从输入计数导出 | 将见证倒序、保留旧摘要，旧版退出 0 并改写结论，新版退出 2 并保留原输出。完整归档、无摘要手写流通过。[6 项测试](evidence/tests-v2.txt)。原 CSV、小样本分布及 H1–H3 结果逐字节复算相同。 |
| V3 | 隔离时序、键名字典序与平局裁决，检查 24 种重命名、两个负对照、等频尾项和逐步反例 | 逐项核对映射后有 1,080 条小流因命名而改变指标。完成 7 项作者测试，交独立终验。[原始评审](../_lab/batches/20261202-cc15d0bdd0/reviews/P03/) · [测试日志](evidence/tests-v3.txt) |

### 回放摘要涵盖的内容

`stream_sha256` 计算自紧凑 JSON 编码的原始 UTF-8 事件数组，涵盖键的内容及顺序。带该字段的归档在输出前核对摘要；手写的简明输入允许省略它。预算、阈值和所存指标不在摘要覆盖范围，命令会按提供的参数重新计算指标。摘要可检查意外损坏，不提供归档来源认证。主动改序实验可从 `run` 选择生成方式或提供自己的事件序列。

### 评审后的探索：固定事件身份，只交换名字

运行 `python -B counter_current.py names --out /tmp/cc15-p03-names`。小样本中的每条序列都配对四个标签的 24 个双射，包含恒等变换。两侧执行完全相同的到达顺序，报告的键经逆映射还原后再比较。所有数字均采用 possible 查询。身份变化指报告键集合变化，指标变化指 TP/FP/FN 的个数变化。本组是预注册实验之外的探索。

| 控制条件 | 字典序打破平局的 SpaceSaving | 最早入驻者打破平局的 SpaceSaving | Misra–Gries |
|---|---:|---:|---:|
| 小样本，至少一种命名改变指标的序列数 / 12,600 | 1,080 | 0 | 0 |
| 小样本，逆序命名改变 ID 集合 / 改变指标的对数 | 1,327 / 1,080 | 0 / 0 | 0 / 0 |
| 大样本，逆转 110 个等频尾键的名次，改变 ID 集合 / 改变指标的对数，共 332 对 | 34 / 0 | 0 / 0 | 0 / 0 |

五步见证 `AABCB` 中，第五次到达时 A 与 C 的槽同为 2，字典序规则淘汰 A，留下一个真重项。把 A、B、C 映射为 Z、Y、X，同一步淘汰 X，两个真重项都留下。大样本使用原实验的 83 种顺序和四种预算；交换频数同为 6 的尾项后，精确的逐键频数表完全相同。报告身份仍能变化 34 次。结论限于既定查询、映射与样本，尚未测量其他真实流的命名分布、各策略吞吐和内存开销。[逐映射小样本](evidence/names-tiny.csv) · [大样本逐对原始数据](evidence/names-shoulder.csv) · [两例平局轨迹](evidence/names-witnesses.json) · [汇总](evidence/names-results.json)
