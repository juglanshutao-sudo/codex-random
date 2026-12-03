# 双机循环词见证 · Büchi Crossing

给两台非确定性 Büchi 自动机同一串输入符号，能否让两条运行都无穷多次到达接受状态？本工具在可达状态对上寻找答案，并输出能在两台原机上逐字核对的证书。只需要 Python 3.8+ 标准库。

## 上手实验

在本目录运行以下命令。第一个例子重建 CMU 讲义中的 Inf(a) ∩ Inf(b)：两台机器分别记录最近一次读到的符号是否为 a、b。

```sh
python3 crossing.py solve examples/infinitely-often.json --text
python3 crossing.py solve examples/infinitely-often.json > result.json
python3 crossing.py replay examples/infinitely-often.json result.json --cycles 2
python3 crossing.py solve examples/empty.json --text
python3 crossing.py solve examples/empty.json > empty-result.json
python3 crossing.py replay examples/empty.json empty-result.json
python3 -B -m unittest -v
```

第一个结果是 `"a" · ("b" "a")^ω`。第一步读 a 后，左侧到达 `hit-a`；周期读 b 时右侧到达 `hit-b`，再读 a 两侧一起返回周期入口。每次重复均能看到两次接受访问。星号标出接受态，阶段开始行的点表示还没消费符号。把输入复制一份并移除右侧的接受态，再运行求解可观察空交集与排除原因。另一个例子 `alternating.json` 强制合法的转移顺序，验证非空前缀和周期衔接。

空交集样例让两个分支分别困在只满足一侧的自环。另有一个双侧均接受的 `dead` 状态对没有出边。文本报告列出四个可达分量的所有排除原因。文本还会列出一条可核对的入口、内部边或出口，标明相应输入符号。比如从 (B,B) 读 a 可以进入 (dead,dead)，这里两侧都没有 a 出边；留在 (B,B) 反复读 b 则永远无法访问左侧的 A 或 dead。JSON 报告列出每个分量的状态对、左右接受标记和循环性。

## 输入和输出

模型用 UTF-8 JSON 表示。顶层包含共享的 `alphabet` 符号列表、`left`、`right`。每侧包含 `states`、`initial`、`accepting` 三个状态名列表，转移表 `transitions` 每行依序为源状态、符号、目标状态。多字符符号是一个整体。相同源和符号的多条边提供非确定性选择，缺边阻断这条运行。多个初态产生所有初始状态对。空初态或空字母表允许表示空语言。边不消费空字，没有 ε 转移。

`solve` 默认输出 JSON。非空结果的 `witness.prefix` 和 `witness.loop` 各自包含一个 `symbols` 数组和两个投影 `left`、`right`。投影从该段的起点开始，因此长度比符号数组多一。周期含至少一个符号，首尾状态对相同。`replay` 根据原始转移表检查合法性、初态、接合点、闭合及两侧接受访问，再按指定次数展示周期（1–100）。在正例上，replay 的核验范围是这份见证。在负例上，replay 独立生成原机的可达闭包和边数，验证分量完整、块内双向连通、块间收缩图无环，并重新核对左右标记和每项排除理由。篡改报告将返回错误。

文件参数支持 `-` 从标准输入读取。成功判定（包括空交集）退出 0；输入、证书或用法错误退出 2，详情写入标准错误。

## 判定依据与工作量

从初态对广度优先生成同符号乘积，保存前驱。迭代版 Kosaraju 划分强连通分量。无限接受运行中被无限访问的状态位于同一可达、含环的分量，且在那里分别命中两侧接受集。反过来，在满足条件的分量内连接左右接受标记，再连回起点，得到可重复的闭合游走。如果两标记重合，则先取一条分量内边，再找回程。取初态至入口的前驱路径作为前缀。若前缀尾部已逐步沿同一有标号的状态对周期运行，旋转周期并将入口向前移动，保留同一无限词与两条投影运行。

可达状态对数 N 至多为两台机器状态数的乘积。给定可达边 E 和字母数 A，生成乘积需扫描每个可达节点的 A 个标签及其同步出边；图遍历为 O(N+E)，另有状态排序和转移表索引开销。图和前驱占用 O(N+E) 空间。适用于小型显式模型。搜索返回一份可验证的见证，周期可能多次经过同一节点。

## 教学参照与差距

- CMU 15-414 第 19 讲第 7–8 页构造带阶段的交集并用 Inf(a) 与 Inf(b) 演示。本项目重建该样例，测试中用等价的两阶段普通 Büchi 乘积及正长度传递闭包做对照。讲义涵盖从 LTL 和迁移结构到自动机的转换，本项目的入口是两台已给出的自动机。[CMU 讲义](https://www.cs.cmu.edu/~15414/lectures/19-buchi.pdf)
- Spot 用分别无限访问的两个接受集解释广义 Büchi 接受。输出将左右标记分开，逐字展示两个命中发生的时刻。Spot 还支持转移接受、布尔标号和一般接受条件，本模型采用显式符号及状态接受。[Spot Concepts](https://spot.lre.epita.fr/concepts.html)
- NuSMV 的信号量例子在反例中标出循环入口。本项目把入口放在每轮的第 0 行，左右状态并排显示，能检查首尾状态对是否相同。NuSMV 还能检查时序性质并展示变量轨迹，这里的证书只刻画公共无限词。[NuSMV 教程](https://nusmv.fbk.eu/userman/v21/nusmv_2.html)

## 核验与复现

```sh
python3 -B -m unittest -v
python3 -B evidence/v3/compare.py
python3 -B crossing.py solve examples/round-robin.json --text
python3 -B crossing.py replay examples/empty.json evidence/v2/omitted.json
```

最后一条命令用于故意提交遗漏分量的报告，预期退出码为 2。compare.py 在固定的 756 对模型上，同时检查冻结的 V1、当前实现和独立阶段位判定。它逐边检查 83 份正例证书，对 673 份负例执行分量证明核验。13 份证书缩短了前缀，总共减少 15 步。轮转样例中，周期三步经过双方的接受态并返回 start；前缀从一步减到零。原始对照输出在 evidence/v3/before.txt 与 after.txt。

独立评审原文见 reviews/independent.md。阶段与修复结果见 STAGES.md。

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](evidence/v3/explained.txt) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P10.json)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
