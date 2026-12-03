# 摘句留印

两份文档若各自只保存约四分之一的局部指纹，一段相同的引文要多长，才一定能在两侧定位？本项目提供一台可逐窗回放的文本索引实验仪。默认演示将七个词元插到两篇异文的不同位置，实际获得同一个三词锚点 `warmed the last`。改变窗口、插入位置、散列位数和采样规则，查看这项保证的边界。

![常用词比例与索引密度、已核实位置对数量](evidence/repetition.png)

[打开引文与并列选窗演示](DEMO.md)。展示三种可区分的命中条件、交叉位宽对照和相同词频下的排序效应。

## 体验与复算

Python 3.10+，核心和研究脚本只用标准库。以下命令在本目录运行，环境实测为 Python 3.12.14。可把自己的 UTF-8 文本存成任意两个文件。

```sh
python ledger.py examples/left.txt examples/right.txt --passage examples/passage.txt --at 3 6 --take 7
python ledger.py examples/left.txt examples/right.txt --k 2 --w 3 --bits 1
python probe.py
python checks.py
```

添加 `--json my-ledger.json` 可导出完整词元、每个 k-gram 的散列、逐窗胜出位置及去重锚点。已有同名文件会得到错误。打开 [七词注入账本](evidence/replay-v3.json) 可直接回放实例。左、右插入起点为 3 和 6，两侧内部相对位置均为 3，对应文档坐标 6 和 9。省略 `--passage` 可比较任意两篇现成文本。可选 `--method robust|threshold|periodic|all` 切换变体和基线，默认 `winnow`。用 `--select-bits`（和 `--bits` 同义）设置选窗位数，`--join-bits` 独立指定连接位数，省略时二者相同。不指定插入起点时在两份文末接入。终端最多展示十组正确位置和十个碰撞示例，数量字段始终计全。

要从零重跑 896 条观测并重绘图，请指定新的目录及图名。绘图额外使用 Matplotlib，开发环境版本为 3.10.8。

```sh
python study.py --out recreated-study
python controls.py --out recreated-controls
python plot_controls.py recreated-controls reproduced-controls.png
python plot_study.py recreated-study/means.csv reproduced.png
```

## 如何读一扇窗

1. UTF-8 解码后作 NFC、Unicode casefold、再次 NFC。CJK U+3400–9FFF 与 U+20000–323AF 范围内的字符逐字，其他字母、数字、组合标记和下划线合成连续词元。空白忽略，其余字符各自成一词元。这里的“相同”指这套分词后的序列。中文分词和 emoji 字素簇识别不在实现范围。位置全部从零开始，不能用作原文的字节下标。
2. 对每组 k 个连续词元，将各词 UTF-8 编码加四字节大端长度前缀，送入 BLAKE2b-64，个性化串为 `text-anchor-v1`。取低 `bits` 位确定次序。一个大小为 w 的窗含有 w 个 k-gram。
3. 完整窗选最小散列中最靠右的位置，窗口右移一个 k-gram。新胜出位置若和上一窗相同，仅记一次。未满一窗时不产生 winnow 锚点。单调双端队列每个位置最多进出各一次，选窗耗时 O(n)，临时队列 O(w)。本实验为回放保存全部词元、切片和窗口，n 个长度 k 的切片总空间最多 O(nk)。
4. 在两份文档的选中位置中按散列连接。每个散列桶再按完整词元元组分组。用左右出现次数的乘积计算所有位置对数，因此重复词引起的百万个位置对也能计全。相同散列且词元不同的组合计入 `false_collisions`。实际核验通过的位置对可以出现在插入段以外；`relative_anchors` 专数两侧片段内同偏移且词元相同的锚点。

### 长度保证与反例

t=k+w−1 个连续相同词元恰好含有一个完整的相同散列窗。固定次序、相同最右平局规则让两侧选中同一相对位置。较长片段含有这样的子窗。散列碰撞也不会破坏这个论证。连接键碰撞会增加逻辑候选位置对；程序按词组分桶计数，分组连接时实际进行的查找数另列于 group_work。

取 k=2，w=3，t=4。两侧分别为 `ash ash [ash ink ash] ash` 和 `ash ink [ash ink ash] ink`。括号前后立即出现不同词。长度为三的相同段在两文都始于 2，内部可用起点是 2、3；左侧选中 1、4，右侧选中 2、4，故这段引文没有任何对齐锚点。有关末端的 k-gram 跨出了片段。[逐窗证据与碰撞实例](evidence/probe.json)

### 公平基线

* **threshold** 选择低 b 位余数 h 满足 h(w+1)<2·2ᵇ 的位置。在均匀散列下，目标比例为 2/(w+1)，取整误差小于 2⁻ᵇ。固定文本的实际保留率可偏离。
* **periodic** 按全篇起点设零相位，位置 i 满足 (2i mod (w+1))<2 则选中。不同文档偏移会错相，尽管相同文长的存储量稳定。
* **all** 保留所有 k-gram，为候选数与存储量的满索引对照。四种策略使用同一分词、同一散列和同一组文档。目标采样比例匹配不代表每个具体文本等量存储。

## 固定协议与结果

[运行前的协议](protocol.md)列出可被否证的条件。对 6 个词元的 64 篇二元短文，遍历有序文档对、片段起点及保证长度以上的可行长度。五组 k,w 合计 138,304 个应命中实例全部通过。三值散列流的独立朴素逐窗预言机与队列共比较 16,400 次，包含所有平局。单比特试件出现 10 个同散列位置对，经原词核对全部排除。

密度实验每个条件取 16 对独立生成的 1,024 词元文档，每个词元以给定概率变成同一个常用词。余下词从 10,000 种编号词汇中抽取。所有概率复用同一底层抽样，全部策略在相同样本上运行。16 条无平局均匀随机排序校准流，w=7 时平均密度为 .248535，有限长理论期望约 .2493。含重复 k-gram 的文本无需服从这项期望。

| 常用词概率 | winnow 每千词锚点，64 位 | 核实的位置对，64 位 | 8 位选窗与 8 位连接的误候选 |
| --- | ---: | ---: | ---: |
| 0 | 251.6 | 0 | 684.0 |
| .50 | 263.4 | 4,285.3 | 809.8 |
| .90 | 629.6 | 348,996.9 | 1,069.9 |
| .99 | 946.0 | 927,081.8 | 429.3 |
| 1 | 992.2 | 1,032,256 | 0 |

表内是每组平均值。8 位列同时截短了选窗与连接，单独改变一者的实测见[四种位宽组合](DEMO.md)。全相同词时共有 1,022 个三词组，1,016 个完整窗的最右位置逐个变化，于是保留 99.41% 的可选位置。大量候选来自确实相同的短语，增加散列位数不能消除它们。64 位、上述样本中未观察到异词碰撞。这个比较给出具体词分布下的结果，不将其外推为真实文集的误报概率、抄袭判定或墙钟吞吐。[原始重复表](evidence/study/replicates.csv) · [全部基线](evidence/study/means.csv) · [校准流](evidence/study/iid.json)

## 参照与边界

2026-12-02 UTC 检索阅读三份原文。本项目复现已有的局部查重机制；贡献是将长度保证、短引文失效样例和存储/核验代价放在同一份可回查的普通文本账本中。

* Schleimer、Wilkerson 与 Aiken 在 SIGMOD 2003 的 §3–4 定义局部保证、最右平局与随机散列近似。这里保留其最右规则，并额外导出两侧相对坐标、跨边界排除及真实词元核验。[Winnowing](https://theory.stanford.edu/~aiken/publications/papers/sigmod03.pdf)
* Marçais 等比较自然次序与随机次序，给出有序/重复串上的高密度案例，并分析随机次序密度的适用条件。这里固定一种散列次序，分别注入重复词及短散列碰撞，观察两者造成的候选增长。[Improving the performance of minimizers and winnowing schemes](https://pmc.ncbi.nlm.nih.gov/articles/PMC5870760/)
* Zheng 等研究局部最小值方案的密度界并提出 Miniception。这里按文章区分窗口、长度和次序，测量经典 winnowing；专门优化词组次序的方案属于后续比较范围。[Improved design and analysis of practical minimizers](https://pmc.ncbi.nlm.nih.gov/articles/PMC8248892/)

示例文本与合成数据由本项目编写或生成，示例和数据以 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。论文只作方法参照，未分发论文或第三方语料。原始协议及 BLAKE2 个性化串为 text-anchor-v1，现有账本文件格式为 text-anchor-ledger-v3。[V1 冻结演示](evidence/injection.json)保留最初的输出。阶段记录见 [研发记录](STAGES.md)。

[V3 独立复验 · 三份初审与三份终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
